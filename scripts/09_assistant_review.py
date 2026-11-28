"""Compare the frozen rules with a separate assistant-annotated review set."""

import argparse
from pathlib import Path

import duckdb
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from common import ROOT, TAXONOMY, write


def read_cases(reference_path, gold_path, tags_path):
    id_type = {"complaint_id": "string"}
    reference = pd.read_csv(reference_path, dtype=id_type, usecols=["complaint_id", "label"])
    gold = pd.read_csv(gold_path, dtype=id_type, usecols=["complaint_id", "segment"])
    if len(gold) != 200 or gold["segment"].value_counts().to_dict() != {
        "Credit card": 100, "Wallet / transfer": 100,
    }:
        raise ValueError("Expected a 200-case sample balanced across both segments.")
    for name, frame in (("Local sample", gold), ("Assistant labels", reference)):
        ids = frame["complaint_id"]
        if not ids.str.fullmatch(r"[0-9]+", na=False).all() or ids.duplicated().any():
            raise ValueError(f"{name} must have one valid row per complaint ID.")
    if set(reference["complaint_id"]) != set(gold["complaint_id"]):
        raise ValueError("The assistant review IDs must match the 200 sampled IDs exactly.")
    if not reference["label"].isin(TAXONOMY).all():
        raise ValueError("The assistant labels must use the project's taxonomy.")

    with duckdb.connect() as connection:
        connection.register("review_ids", gold)
        rules = connection.execute(
            """
            select r.complaint_id::varchar as complaint_id, r.root_cause_rules, r.is_template
            from read_parquet(?) r
            join review_ids g on r.complaint_id::varchar = g.complaint_id
            """,
            [tags_path.as_posix()],
        ).df()
    cases = gold.merge(reference, on="complaint_id", validate="one_to_one")
    cases = cases.merge(rules, on="complaint_id", validate="one_to_one")
    if len(cases) != len(gold) or cases["is_template"].isna().any():
        raise ValueError("Rules tags or template flags are missing for sampled complaints.")
    if not cases["root_cause_rules"].isin(TAXONOMY).all():
        raise ValueError("The rules predictions must use the project's taxonomy.")
    return cases


def evaluate(cases):
    scopes = {
        "All cases": cases,
        "Excluding flagged": cases.loc[~cases["is_template"]],
        "Flagged only": cases.loc[cases["is_template"]],
    }
    summary, class_counts, disagreements = [], [], []
    categories = list(TAXONOMY)
    for scope, population in scopes.items():
        segments = [("All", population), *population.groupby("segment", sort=True)]
        for segment, rows in segments:
            if rows.empty:
                continue
            matched = rows["label"].eq(rows["root_cause_rules"])
            defined_kappa = len(set(rows["label"]) | set(rows["root_cause_rules"])) > 1
            summary.append({
                "reference_source": "Blinded assistant annotation",
                "scope": scope, "segment": segment, "cases": len(rows),
                "matches": matched.sum(), "observed_agreement": matched.mean(),
                "cohen_kappa": cohen_kappa_score(rows["label"], rows["root_cause_rules"])
                if defined_kappa else None,
            })
        for category in categories:
            reference = population["label"].eq(category)
            predicted = population["root_cause_rules"].eq(category)
            correct = (reference & predicted).sum()
            class_counts.append({
                "scope": scope, "category": category,
                "assistant_count": reference.sum(), "rules_count": predicted.sum(),
                "matches": correct,
                "precision_vs_assistant": correct / predicted.sum() if predicted.any() else None,
                "recall_vs_assistant": correct / reference.sum() if reference.any() else None,
            })
        pairs = population.groupby(["label", "root_cause_rules"], as_index=False).size()
        pairs = pairs.rename(columns={"label": "assistant_category", "size": "cases"})
        disagreements.append(pairs.assign(scope=scope))

    return pd.DataFrame(summary), pd.DataFrame(class_counts), pd.concat(disagreements, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference_csv", type=Path, help="Local CSV of complaint_id and assistant label")
    parser.add_argument("--gold", type=Path, default=ROOT / "docs/labelling/gold_set.csv")
    parser.add_argument("--tags", type=Path, default=ROOT / "data/tags/rules_tags.parquet")
    args = parser.parse_args()
    cases = read_cases(args.reference_csv, args.gold, args.tags)
    summary, class_counts, pairs = evaluate(cases)
    write(summary, "assistant_review_summary")
    write(class_counts, "assistant_review_categories")
    write(pairs[["scope", "assistant_category", "root_cause_rules", "cases"]], "assistant_review_confusion")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
