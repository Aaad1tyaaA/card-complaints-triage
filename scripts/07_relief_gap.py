"""Measure relief by rules-tagged cause and compare companies on a common issue mix."""

import argparse
from pathlib import Path

import pandas as pd

from common import DB, ROOT, connect, write

TAGS = ROOT / "data" / "tags" / "rules_tags.parquet"
TOP_FIRMS = 5
MIN_CELL = 20
VARIANTS = {"all": "true", "exclude_flagged": "not is_template"}


def load_complaints(database, tags):
    with connect(database) as con:
        checks = con.execute("""
            select count(*), count(distinct t.complaint_id),
                   count(*) filter (where s.has_narrative and t.root_cause_rules is not null),
                   count(*) filter (where t.is_template is null)
            from read_parquet(?) t left join scope s using (complaint_id)
        """, [str(tags)]).fetchone()
        narratives = con.execute("select count(*) from scope where has_narrative").fetchone()[0]
        if checks != (narratives, narratives, narratives, 0):
            raise ValueError(f"Rules tags do not match the {narratives:,} narratives: {checks}")

        return con.execute("""
            select s.complaint_id, s.month, s.segment, s.company, coalesce(s.issue, '(missing)') as issue,
                   s.relief, coalesce(not s.in_progress and s.relief is not null, false) as resolved,
                   coalesce(s.timely, false) as timely, s.timely is not null as has_timely_status,
                   coalesce(s.explanation_only, false) as explanation_only,
                   t.root_cause_rules as root_cause, coalesce(t.is_template, false) as is_template
            from scope s left join read_parquet(?) t using (complaint_id)
        """, [str(tags)]).df()


def cause_rates(complaints):
    results = []
    for variant, condition in VARIANTS.items():
        tagged = complaints.query(condition) if condition != "true" else complaints
        tagged = tagged.dropna(subset=["root_cause"])
        tagged = tagged.assign(relieved=tagged.resolved & tagged.relief.fillna(False))
        summary = tagged.groupby(["segment", "root_cause"], as_index=False).agg(
            complaints=("complaint_id", "size"), resolved=("resolved", "sum"), relief=("relieved", "sum")
        )
        overall = summary.groupby("root_cause", as_index=False)[["complaints", "resolved", "relief"]].sum()
        overall["segment"] = "All"
        summary = pd.concat([overall, summary], ignore_index=True)
        summary.insert(0, "variant", variant)
        summary["relief_rate"] = summary.relief / summary.resolved
        results.append(summary)
    return pd.concat(results, ignore_index=True)


def company_rates(complaints, top_firms=TOP_FIRMS, min_cell=MIN_CELL):
    summaries = []
    weights = []
    for segment, rows in complaints.loc[complaints.resolved].groupby("segment", sort=True):
        standard = rows.groupby("issue").size().rename("standard_count")
        firm_counts = rows.dropna(subset=["company"]).groupby("company", sort=True).size()
        firms = firm_counts.nlargest(top_firms).index
        clean = rows.loc[~rows.is_template]
        # Keep the same firms, issue cells, and weights in both runs so the change
        # measures exclusion of flagged complaints within strata.
        clean_counts = (clean[clean.company.isin(firms)].groupby(["issue", "company"]).size()
                        .unstack(fill_value=0).reindex(index=standard.index, columns=firms, fill_value=0))
        eligible = clean_counts.ge(min_cell).all(axis=1) & bool(len(firms) >= 2)
        retained = standard[eligible].sum()
        weight = standard.where(eligible, 0) / retained if retained else standard * 0.0
        detail = pd.concat([standard, eligible.rename("common_support"), weight.rename("weight")], axis=1)
        weights.append(detail.reset_index().assign(segment=segment))

        for variant, population in [("all", rows), ("exclude_flagged", clean)]:
            for company in firms:
                firm = population.loc[population.company.eq(company)]
                restricted = firm.loc[firm.issue.isin(standard[eligible].index)]
                rates = restricted.groupby("issue").relief.mean()
                adjusted = (rates * weight[eligible]).sum() if retained else None
                summaries.append({
                    "variant": variant, "segment": segment, "company": company,
                    "resolved": len(firm), "supported_resolved": len(restricted),
                    "raw_rate": firm.relief.mean(), "raw_supported_rate": restricted.relief.mean(),
                    "adjusted_rate": adjusted, "standard_coverage": retained / standard.sum(),
                    "company_coverage": len(restricted) / len(firm) if len(firm) else None,
                    "supported_issues": int(eligible.sum()), "standard_resolved": int(standard.sum()),
                    "min_cell": min_cell,
                })
    return pd.DataFrame(summaries), pd.concat(weights, ignore_index=True)


def dashboard_monthly(complaints):
    rows = complaints.assign(relieved=complaints.resolved & complaints.relief.fillna(False),
                             explained=complaints.resolved & complaints.explanation_only,
                             has_narrative=complaints.root_cause.notna())
    monthly = rows.groupby(["month", "segment", "issue"], as_index=False).agg(
        complaints=("complaint_id", "size"), resolved=("resolved", "sum"), relief=("relieved", "sum"),
        explanation_only=("explained", "sum"), timely=("timely", "sum"),
        timely_known=("has_timely_status", "sum"), narratives=("has_narrative", "sum"),
        template_flags=("is_template", "sum"),
    )
    return monthly


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DB)
    parser.add_argument("--tags", type=Path, default=TAGS)
    args = parser.parse_args()
    complaints = load_complaints(args.database, args.tags)
    causes = write(cause_rates(complaints), "relief_by_root_cause")
    companies, weights = company_rates(complaints)
    write(companies, "relief_company_adjusted")
    write(weights, "relief_standard_weights")
    write(dashboard_monthly(complaints), "dashboard_monthly")
    print(f"In scope: {len(complaints):,} | Tagged: {complaints.root_cause.notna().sum():,} | "
          f"Flagged: {complaints.is_template.sum():,}")
    print(causes.query("variant == 'all' and segment == 'All'").to_string(index=False))
    print(companies.query("variant == 'all'")[["segment", "company", "raw_rate", "adjusted_rate",
                                                "standard_coverage", "supported_issues"]].to_string(index=False))


if __name__ == "__main__":
    main()
