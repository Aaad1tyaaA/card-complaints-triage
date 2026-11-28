# Blinded CFPB classification review

Treat the keyword classifier as exploratory evidence. In a blinded assistant review, the classifier matched 98 of 200 cases. The comparison supports keeping manual triage in the proposed workflow and retaining the planned human review before using labels to route complaints.

## Agreement against the assistant labels

| Sample | Matched | Cases | Agreement | Cohen's kappa |
| --- | ---: | ---: | ---: | ---: |
| All cases | 98 | 200 | 49.0% | 0.398 |
| Credit cards | 53 | 100 | 53.0% | 0.461 |
| Wallet and transfer | 45 | 100 | 45.0% | 0.261 |
| Excluding flagged templates | 74 | 171 | 43.3% | 0.355 |
| Wallet and transfer, excluding flagged templates | 21 | 71 | 29.6% | 0.158 |
| Flagged templates only | 24 | 29 | 82.8% | 0.000 |

The assistant assigned all 29 flagged cases to the broad service and access category. The rules assigned 24 to that category and five to authorized scams. A frequent shared category explains the high observed agreement and zero kappa in this subset.

The rules agreed on 12 of the 20 assistant-labeled authorized scams, 2 of 22 restrictions or closures, and 2 of 15 transfer problems. On this sample, the gap is largest in wallet and transfer cases after the template filter. Keep security and payment-urgency triggers independent of complaint text tags. Consider case evidence for authorization, the movement of funds, and account restrictions when revising the rules.

## Method and limits

The sample contains 100 distinct credit-card narratives and 100 distinct wallet and transfer narratives, separate from the taxonomy design sample. The assistant assigned one label per case from the ten-category taxonomy using narrative excerpts and expanded text for ambiguous cases. The labels were recorded before joining the saved keyword predictions or template flags. Generic allegations without details of a transfer or authorization went to the broad service and access category.

This is agreement with one assistant's judgments. It does not estimate human-verified accuracy or the distribution of causes in all CFPB complaints. The sample is balanced by segment and includes near-duplicate template narratives. The RICE model uses the per-cause rules precision from this review as its confidence factor. Human raters should complete their independent review before consulting these results.

| File | Contents |
| --- | --- |
| [Agreement by sample](../outputs/assistant_review_summary.csv) | Cases, matched labels, observed agreement and kappa by scope and segment |
| [Category counts](../outputs/assistant_review_categories.csv) | Reference counts, rule counts and matches |
| [Confusion counts](../outputs/assistant_review_confusion.csv) | Aggregate label pairs for each template treatment |

`scripts/09_assistant_review.py` rebuilds the aggregates from the local sample, rules Parquet and an assistant label CSV. Row-level narratives and labels are kept with the local working files. The human label workbook and the paid provider comparison remain separate.

## Running the human review

After the pipeline builds the gold sample and rules tags, prepare the local workbook:

```powershell
python scripts/06_agreement.py --prepare
```

Give an independent reviewer `docs/labelling/gold_set_labels.xlsx` and the category guide on its second worksheet. The workbook holds 100 unique narratives from each segment. The reviewer picks a label in column D before seeing any tagger prediction. Keep the workbook local, then score it:

```powershell
python scripts/06_agreement.py
```

The default evaluation requires all 200 labels. Use `--workbook PATH` for another review copy and `--allow-partial` for an interim check. The summary shows label counts, prediction coverage, accuracy and Cohen's kappa; class and confusion outputs hold aggregate counts. To compare the paid LLM tagger on the same cases, run `python scripts/05_tag_llm.py --gold` first and read the `rules_llm_overlap` row.
