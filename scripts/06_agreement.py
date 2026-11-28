"""Prepare a blinded gold set and evaluate tags against completed human labels."""

import argparse
from pathlib import Path

import duckdb
import pandas as pd
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix

from common import ROOT, TAXONOMY, write

LAB = ROOT / "docs" / "labelling"
TAGS = ROOT / "data" / "tags"
SHEET = LAB / "gold_set_labels.xlsx"
GOLD_SIZE = 200


def checked_ids(frame, source):
    ids = frame["complaint_id"].astype("string").str.strip()
    if not ids.str.fullmatch(r"[0-9]+", na=False).all():
        raise ValueError(f"{source}: complaint IDs must be nonempty digit strings.")
    if ids.duplicated().any():
        raise ValueError(f"{source}: the same complaint ID appears more than once.")
    return frame.assign(complaint_id=ids)


def read_gold():
    gold = pd.read_csv(LAB / "gold_set.csv", dtype={"complaint_id": "string"})
    gold = checked_ids(gold, "Gold sample")
    expected = {"Credit card": 100, "Wallet / transfer": 100}
    if (
        gold["segment"].value_counts(dropna=False).to_dict() != expected
        or gold["narrative"].fillna("").str.strip().eq("").any()
        or gold["narrative"].duplicated().any()
    ):
        raise ValueError("The gold sample must have 100 distinct narratives from each segment.")
    return gold


def make_sheet(gold, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.workbook.defined_name import DefinedName
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "label"
    ws.append(["complaint_id", "segment", "narrative", "label", "notes"])
    for row in gold.sample(frac=1, random_state=2026).itertuples():
        ws.append([row.complaint_id, row.segment, row.narrative, None, None])
        # Source narratives are data, including any that start with an equals sign.
        ws.cell(ws.max_row, 3).data_type = "s"
        ws.cell(ws.max_row, 3).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[ws.max_row].height = 75

    cat = wb.create_sheet("categories")
    cat.append(["category", "use it when"])
    for category, definition in TAXONOMY.items():
        cat.append([category, definition])
    wb.defined_names.add(DefinedName("RootCauses", attr_text=f"categories!$A$2:$A${cat.max_row}"))
    dropdown = DataValidation(type="list", formula1="RootCauses", allow_blank=True)
    dropdown.showErrorMessage = True
    dropdown.errorTitle = "Unknown category"
    dropdown.error = "Select a category from the list."
    ws.add_data_validation(dropdown)
    dropdown.add(f"D2:D{ws.max_row}")

    for sheet in (ws, cat):
        sheet.sheet_view.showGridLines = False
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="17364D")
    for column, width in zip("ABCDE", [15, 22, 105, 29, 35]):
        ws.column_dimensions[column].width = width
    cat.column_dimensions["A"].width = 29
    cat.column_dimensions["B"].width = 105
    ws.freeze_panes = "C2"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def read_labels(path, gold, minimum):
    frame = pd.read_excel(
        path, sheet_name="label", usecols=["complaint_id", "label"], dtype="string"
    )
    frame = checked_ids(frame, "Review workbook")
    if set(frame["complaint_id"]) != set(gold["complaint_id"]):
        raise ValueError("Review workbook IDs differ from the local gold sample.")
    labels = frame.assign(label=frame["label"].str.strip().replace("", pd.NA)).dropna()
    if not labels["label"].isin(TAXONOMY).all():
        raise ValueError("Review workbook contains a label outside the taxonomy.")
    if len(labels) < minimum or labels.empty:
        raise ValueError(f"{len(labels)}/{GOLD_SIZE} labels are complete. Add labels in column D.")
    return labels


def compare(name, frame, label_count):
    labels = list(TAXONOMY)
    reference = frame["label"]
    predicted = frame["prediction"]
    accuracy = accuracy_score(reference, predicted)
    kappa = cohen_kappa_score(reference, predicted, labels=labels)
    matrix = pd.DataFrame(
        confusion_matrix(reference, predicted, labels=labels), index=labels, columns=labels
    )
    correct = pd.Series(matrix.values.diagonal(), index=labels)
    support = matrix.sum(axis=1)
    predicted_support = matrix.sum(axis=0)
    per_class = pd.DataFrame(
        {
            "category": labels,
            "support": support.values,
            "recall": correct.div(support.where(support.ne(0))).round(3).values,
            "precision": correct.div(predicted_support.where(predicted_support.ne(0))).round(3).values,
        }
    )
    write(matrix.reset_index(names="reference \\ predicted"), f"confusion_{name}")
    write(per_class, f"per_class_{name}")
    return {
        "tagger": name,
        "n": len(frame),
        "accuracy": round(accuracy, 4),
        "kappa": round(kappa, 4) if pd.notna(kappa) else None,
        "human_labels": label_count,
        "gold_size": GOLD_SIZE,
        "coverage": round(len(frame) / label_count, 4),
        "review_status": "complete" if label_count == GOLD_SIZE else "interim",
    }


def join_predictions(labels, predictions, column, source):
    predictions = checked_ids(predictions, source)
    tagged = labels.merge(predictions, on="complaint_id", how="left", validate="one_to_one")
    tagged = tagged.rename(columns={column: "prediction"})
    if not tagged["prediction"].dropna().isin(TAXONOMY).all():
        raise ValueError(f"{source}: predictions contain a category outside the taxonomy.")
    return tagged.dropna(subset=["prediction"])


def evaluate(labels):
    with duckdb.connect() as con:
        con.register("gold_labels", labels)
        rules = con.execute(
            """
            select r.complaint_id::varchar as complaint_id, r.root_cause_rules
            from read_parquet(?) r join gold_labels l
                on r.complaint_id::varchar = l.complaint_id
            """,
            [(TAGS / "rules_tags.parquet").as_posix()],
        ).df()
    rules = join_predictions(labels, rules, "root_cause_rules", "Rules tags")
    if len(rules) != len(labels):
        raise ValueError("Rules predictions are missing for reviewed IDs. Rebuild the rules tags.")

    llm_file = TAGS / "llm_tags_gold.csv"
    llm = None
    if llm_file.exists():
        predictions = pd.read_csv(
            llm_file, usecols=["complaint_id", "root_cause_llm"], dtype="string"
        )
        llm = join_predictions(labels, predictions, "root_cause_llm", "Model tags")
        if llm.empty:
            raise ValueError("The local model tag file has no predictions for reviewed IDs.")

    rows = [compare("rules", rules, len(labels))]
    if llm is not None:
        if len(llm) < len(labels):
            overlap = rules[rules["complaint_id"].isin(llm["complaint_id"])]
            rows.append(compare("rules_llm_overlap", overlap, len(labels)))
        rows.append(compare("llm", llm, len(labels)))
    print(write(pd.DataFrame(rows), "agreement_summary").to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, default=SHEET)
    parser.add_argument("--prepare", action="store_true", help="Create a new blank review workbook.")
    parser.add_argument("--allow-partial", action="store_true", help="Mark available labels as interim.")
    args = parser.parse_args()

    try:
        gold = read_gold()
        if not args.workbook.exists():
            make_sheet(gold, args.workbook)
            print(f"Prepared {args.workbook} with {len(gold)} blinded cases.")
            return
        if args.prepare:
            print(f"Review workbook already exists at {args.workbook}.")
            return
        labels = read_labels(args.workbook, gold, 1 if args.allow_partial else GOLD_SIZE)
        evaluate(labels)
    except (ValueError, FileNotFoundError, duckdb.Error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
