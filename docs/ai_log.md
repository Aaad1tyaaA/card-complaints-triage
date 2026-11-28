# AI log

I built this project with an AI assistant. I chose the questions, the taxonomy approach and the decision framing, directed the work, and reviewed every result before keeping it. The assistant wrote most of the code and drafts; the checks below are where reviewing the output against the data changed something.

| Check | What it caught | What I did |
| --- | --- | --- |
| Columns in each export | The archive has 16 columns; "Consumer consent provided?" and "Consumer disputed?" are not in it | Treated a published narrative as consent and dropped the dispute metric |
| Duplicate IDs across 18 exports | 0 duplicates among 14,482,997 complaints | Kept the latest-export rule anyway; the first version ran out of memory and was rewritten as a group-by and join |
| Distinct narrative texts | 39,686 narratives repeat just 2,826 texts; one Cash App text appears 7,747 times | Tagged unique texts once and added a template flag to every analysis |
| Spike baselines | Issue labels renamed in August 2023 started at zero and looked like spikes | Required an established baseline of at least 20 a month |
| Keyword rules | Matching on brand names (Zelle, Cash App) put a brand, not a cause, in `transfer_problem` | Removed brand words; the class now holds 855 complaints |
| Rules against a blinded review | 98 of 200 matched (49.0%, kappa 0.398); 21 of 71 wallet cases after removing templates | Kept manual triage in the workflow and used per-cause precision as RICE confidence |
| RICE formula | Impact was "relief gap floored at zero", so 3 of 6 fixes scored exactly 0, and confidence was a flat 35% | Impact is now the share closed without relief and confidence is measured precision; fraud routing replaced scam intake at the top |
| Independent recomputation | Recomputed relief by cause from the raw database | Matched the saved outputs exactly (for example scam 8.94%, account restrictions 19.98%) |
| Python against SQL | All 13 SQL modules rerun on the full database | Matched the Python outputs |
| Power BI project | A regenerated report kept an old text box and an unused parameter table | Fixed the generator to clear stale files before writing |
| Regulatory facts | The Ombudsman scheme changed to RB-IOS 2026 on 1 July 2026; FY 2024–25 complaints were 13,34,244, up 13.55% | Checked against RBI's own press releases before quoting |

Still pending: human labels for the 200-case gold set and the paid LLM tagging run.
