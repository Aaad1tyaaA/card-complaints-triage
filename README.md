# Card and wallet complaints: fix the right thing first

[![tests](https://github.com/Aaad1tyaaA/card-complaints-triage/actions/workflows/tests.yml/badge.svg)](https://github.com/Aaad1tyaaA/card-complaints-triage/actions/workflows/tests.yml)

**Bottom line: build fraud-specialist routing and a dispute-evidence checklist first. Together they cover 50,426 tagged complaints, and they rank first and second whether or not copy-paste template campaigns are counted.**

[Live app](https://aditya-card-complaints.streamlit.app) · [Decision memo](docs/decision_memo.md) · [Power BI dashboard](dashboard/Complaint_Operations.pbix) · [Editable Power BI project](dashboard/powerbi/Complaint_Operations.pbip) · [Dashboard PDF](output/pdf/cfpb-complaints-dashboard.pdf) · [Business requirements](docs/Business_Requirements.pdf) · [Traceability and RICE workbook](excel/Requirements_Traceability.xlsx) · [Data profile](docs/data_profile.md)

Open the `.pbix` to view the saved dashboard. To open an editable copy and load its CSV data, run `Open dashboard.cmd` and select **Home → Refresh** in Power BI Desktop.

![Relief rate by segment](charts/01_relief_by_segment.png)
![Relief rate for the ten most-complained-about firms](charts/01_relief_top10.png)

| Question | Finding | What it means |
| --- | --- | --- |
| Who gets helped? | Card complaints close with relief 34.0% of the time, wallet and transfer complaints 7.1% | Wallet customers mostly get an explanation only |
| Where did volume spike? | January 2025 wallet complaints hit 42,086 against a baseline of 124. About 65% named Block, and roughly half shared one template. | Repeated submissions materially affect the raw volume signal. |
| What is growing? | Card purchase-dispute complaints doubled year on year (1,479 to 2,939 in January) | The dispute process is the pressure point |
| What should we build first? | Fraud routing (RICE 3,271) and dispute evidence guidance (2,915) lead; scam intake is third (2,344) | Order holds after removing templates |
| How reliable are the tags? | Keyword rules agreed with a blinded AI assistant on 98 of 200 cases (kappa 0.398). | Keep manual triage while an independent human review is pending. |

**How I got there**
1. Loaded 18 CFPB narrative-archive exports (14.5M complaints, 0 duplicate IDs) into DuckDB.
2. Scoped to credit cards, digital wallets and domestic transfers from January 2023 to 14 August 2026: 393,108 complaints.
3. Built the metric tree: timely response, relief, explanation-only and narrative rates by segment, issue and firm.
4. Flagged 31 unusual issue-months with a rolling median baseline and traced the largest to company and template text.
5. Tagged 207,780 narratives into ten root causes with keyword rules and checked them against a blinded 200-case AI assistant review.
6. Compared relief by cause and firm with direct standardization, then ranked six fixes with RICE.

**Reproduce**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/run_all.py
```

Put archive exports 4–21 (`CCDB_Export_*.zip`) in `data/raw/` first. `run_all.py` builds `complaints.duckdb`, runs every module and saves each step's output in `outputs/logs/`. `python -m pytest -q` runs the fixture checks. The optional LLM tagger is `scripts/05_tag_llm.py`: `--estimate` prints the cost, `--gold` tags the 200-case sample with your Anthropic key.

**Repo map**

| Folder | Contents |
| --- | --- |
| `scripts/` | Database build, analysis modules 00–09, `run_all.py` |
| `sql/` | The same analysis as DuckDB SQL |
| `notebooks/` | Executed walkthrough notebooks |
| `outputs/`, `charts/` | Result tables, logs and charts |
| `docs/` | Memo, data profile, requirements, workflows, Power BI spec, India notes, review method |
| `excel/` | Traceability, service KPIs and editable RICE sheets |
| `dashboard/` | Power BI project; `app/` holds the Streamlit app |
| `tests/` | Data checks on a small fixture, run in CI |

**Data and limits.** Source: [CFPB Consumer Complaint Database narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/). Narratives appear only where consumers consented, and almost none were published after mid-2026. Relief labels are what companies reported; the data has no customer counts, so complaint counts are not market share. Root-cause tags are keyword rules pending human validation, and RICE effort figures are assumptions.

Built with AI assistance; I chose the questions, directed the work and checked the results. [AI log](docs/ai_log.md)
