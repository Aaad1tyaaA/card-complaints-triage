"""Prioritize servicing fixes with RICE.

Reach      = complaints tagged with the cause.
Impact     = share of those complaints closed without relief (room to help each customer).
Confidence = precision of the rules tag for that cause in the 200-case blinded review.
Effort     = person-month assumptions across operations, product and engineering.
The relief gap against other causes in the same segment mix is kept as context.
"""

import pandas as pd

from common import OUT, write

# Effort represents person-months across operations, product and engineering.
FIXES = {
    "fraud_unauthorized": ("Route unauthorized activity to a fraud specialist", 3.0),
    "scam_authorized": ("Create a scam intake and recovery queue", 4.0),
    "merchant_dispute": ("Guide customers through dispute evidence collection", 3.0),
    "payment_posting": ("Route payment posting issues to reconciliation", 2.0),
    "account_closed_frozen": ("Provide restriction status and review requests", 4.0),
    "transfer_problem": ("Track pending transfers and trigger trace requests", 3.0),
}
REVIEW = OUT / "assistant_review_categories.csv"
REVIEW_SCOPE = {"all": "All cases", "exclude_flagged": "Excluding flagged"}


def tag_precision():
    review = pd.read_csv(REVIEW)
    return {(variant, row.category): row.precision_vs_assistant
            for variant, scope in REVIEW_SCOPE.items()
            for row in review.loc[review.scope.eq(scope)].itertuples()}


def prioritize(rates, precision=None):
    precision = precision or tag_precision()
    rows = []
    for variant, all_rates in rates[rates.segment.ne("All")].groupby("variant", sort=False):
        for cause, (fix, effort) in FIXES.items():
            target = all_rates.loc[all_rates.root_cause.eq(cause)]
            peers = (all_rates.loc[all_rates.root_cause.ne(cause)].groupby("segment")[["relief", "resolved"]]
                     .sum().rename(columns={"relief": "peer_relief", "resolved": "peer_resolved"}))
            target = target.join(peers, on="segment")
            resolved = target.resolved.sum()
            if not resolved or target.peer_resolved.le(0).any() or target.peer_resolved.isna().any():
                raise ValueError(f"No usable same-segment relief benchmark for {variant}/{cause}")
            reach = int(target.complaints.sum())
            rate = target.relief.sum() / resolved
            benchmark = (target.resolved * target.peer_relief / target.peer_resolved).sum() / resolved
            gap = benchmark - rate
            impact = 1 - rate
            confidence = precision[(variant, cause)]
            rows.append({"variant": variant, "fix": fix, "root_cause": cause, "reach": reach,
                         "resolved": int(resolved), "relief_rate": rate, "benchmark_rate": benchmark,
                         "relief_gap": gap, "impact": impact, "confidence": confidence,
                         "confidence_basis": "Rules precision in blinded 200-case review",
                         "effort_person_months": effort,
                         "rice": reach * impact * confidence / effort})
    result = pd.DataFrame(rows).sort_values(["variant", "rice", "reach"], ascending=[True, False, False])
    result.insert(1, "rank", result.groupby("variant").cumcount() + 1)
    return result


def main():
    rates = pd.read_csv(OUT / "relief_by_root_cause.csv")
    result = write(prioritize(rates), "rice_priorities")
    print(result[["variant", "rank", "root_cause", "reach", "impact", "confidence", "effort_person_months",
                  "rice"]].to_string(index=False))


if __name__ == "__main__":
    main()
