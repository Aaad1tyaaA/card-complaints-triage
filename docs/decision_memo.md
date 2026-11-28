# Complaint triage priorities

**To:** Head of Customer Complaints / Card Servicing Operations

**Bottom line.** Build two triage routes first: send unauthorized-activity complaints straight to a fraud specialist, and give card-dispute customers an evidence checklist at intake. They rank first and second of six candidate fixes, and the order holds after removing copy-paste template complaints. Keep manual triage as the fallback until the root-cause tags pass a human review.

| Fix | Reach (tagged complaints) | Closed without relief | Tag precision | Effort (person-months) | RICE | Rank, excluding templates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Route unauthorized activity to a fraud specialist | 23,009 | 69.3% | 61.5% | 3 | 3,271 | 1 |
| Guide customers through dispute evidence collection | 27,417 | 70.6% | 45.2% | 3 | 2,915 | 2 |
| Create a scam intake and recovery queue | 25,745 | 91.1% | 40.0% | 4 | 2,344 | 3 |

**What the data shows.** The study covers 393,108 CFPB complaints about credit cards, digital wallets and domestic transfers received from January 2023 to August 14, 2026; 207,780 carry a published narrative. Card complaints closed with relief 34.0% of the time, wallet and transfer complaints 7.1%. Card purchase-dispute complaints roughly doubled year on year (2,939 in January 2026 against 1,479 in January 2025), and 78% of that month's volume says the company is not resolving a dispute. Scam complaints get relief least often (8.9%), but 11,217 of the 25,745 are copy-paste template filings; their reach falls to 14,528 without them.

**How the score works.** RICE = reach × impact × confidence ÷ effort. Reach is the number of tagged complaints. Impact is the share of resolved complaints closed without relief. Confidence is the keyword rules' precision for that cause against a blinded 200-case AI assistant review. Effort is a person-month assumption. The score ranks which fixes to investigate first.

**Risks.** The tags come from keyword rules that matched an assistant reviewer on 98 of 200 cases (49.0%, Cohen's kappa 0.398), and only 21 of 71 wallet cases after removing templates. Confidence values rest on small samples (3 to 31 rules predictions per cause). Effort figures are assumptions. CFPB relief labels are what companies reported, and the public data cannot adjust for customer base, severity or eligibility.

**What would change the decision.** If human labels put fraud tag precision below 55%, dispute evidence guidance moves to first. Scam intake would need precision above 56% to rank first with templates included, and cannot rank first once templates are removed. If Operations sizes fraud routing at more than 3.4 person-months, dispute guidance also moves to first. If the paid LLM tagger agrees with human labels far better than the rules, re-run the ranking on LLM tags before committing build time.

**Company comparison.** Compare the five largest reporters by observed volume within each segment. Weight each firm's issue-specific relief rates to the all-company recorded-outcome issue mix. Use only issues with at least 20 results in every compared firm after template removal. This retains 93.46% of the credit-card standard population and 98.18% of the wallet standard population. [CFPB database notes](https://www.consumerfinance.gov/data-research/consumer-complaints/)

**Pilot measurement.** Track time to first specialist assignment, correct-first-queue rate, manual overrides, relief by segment and cause, and reopened cases. Sample complaints where the rules or the LLM disagree with human review. Keep urgency and existing fraud protections independent of the priority score.

**Reproduction.** `outputs/relief_by_root_cause.csv`, `outputs/relief_company_adjusted.csv`, `outputs/relief_standard_weights.csv` and `outputs/rice_priorities.csv` contain the analysis. Relief rates use recorded outcomes and exclude in-progress cases. [Classification review](assistant_review.md)
