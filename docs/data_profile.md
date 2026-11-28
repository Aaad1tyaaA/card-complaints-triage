# Data profile - CFPB complaints with narratives (credit cards and digital wallets)

Source: CFPB Consumer Complaint Database Narratives Archive, exports 4-21
(https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/).

## Grain

One row = one complaint a consumer filed with the CFPB, with the company's response as of the export.
All 18 exports: 14,482,997 complaints, received
2022-11-01 to 2026-08-31,
0 duplicate IDs.

Project scope: received 2023-01-01 to 2026-08-14; products 'Credit card', 'Credit card or prepaid card' (credit-card
sub-products only) and 'Money transfer, virtual currency, or money service' (domestic transfers and
mobile/digital wallets only): **393,108 complaints**, of which
207,780 have a narrative.

## Exports

|   export_no | first_date          | last_date           |    rows |   narrative_share |
|------------:|:--------------------|:--------------------|--------:|------------------:|
|           4 | 2022-11-01 00:00:00 | 2023-08-31 00:00:00 |  987495 |             0.393 |
|           5 | 2023-09-01 00:00:00 | 2024-03-31 00:00:00 |  945532 |             0.337 |
|           6 | 2024-04-01 00:00:00 | 2024-07-31 00:00:00 |  839903 |             0.329 |
|           7 | 2024-08-01 00:00:00 | 2024-10-31 00:00:00 |  824514 |             0.279 |
|           8 | 2024-11-01 00:00:00 | 2024-12-31 00:00:00 |  591058 |             0.262 |
|           9 | 2025-01-01 00:00:00 | 2025-02-28 00:00:00 |  811019 |             0.327 |
|          10 | 2025-03-01 00:00:00 | 2025-04-30 00:00:00 |  803073 |             0.262 |
|          11 | 2025-05-01 00:00:00 | 2025-06-30 00:00:00 |  827343 |             0.265 |
|          12 | 2025-07-01 00:00:00 | 2025-08-31 00:00:00 |  968761 |             0.242 |
|          13 | 2025-09-01 00:00:00 | 2025-10-31 00:00:00 | 1023636 |             0.154 |
|          14 | 2025-11-01 00:00:00 | 2025-12-31 00:00:00 | 1009132 |             0.133 |
|          15 | 2026-01-01 00:00:00 | 2026-02-28 00:00:00 | 1038383 |             0.033 |
|          16 | 2026-03-01 00:00:00 | 2026-03-31 00:00:00 |  614945 |             0.035 |
|          17 | 2026-04-01 00:00:00 | 2026-04-30 00:00:00 |  618293 |             0.034 |
|          18 | 2026-05-01 00:00:00 | 2026-05-31 00:00:00 |  619940 |             0.028 |
|          19 | 2026-06-01 00:00:00 | 2026-06-30 00:00:00 |  620794 |             0.027 |
|          20 | 2026-07-01 00:00:00 | 2026-07-31 00:00:00 |  672036 |             0.015 |
|          21 | 2026-08-01 00:00:00 | 2026-08-31 00:00:00 |  667140 |             0     |

## Columns (in-scope rows)

| column                  | type    | % null/blank   |   distinct | examples                                                                                                                                                                                   | meaning                                                                           |
|:------------------------|:--------|:---------------|-----------:|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------|
| date_received           | DATE    | 0.0%           |      1,322 | 2025-08-16 / 2023-09-18 / 2023-10-12                                                                                                                                                       | Date the CFPB received the complaint                                              |
| product                 | VARCHAR | 0.0%           |          3 | Credit card / Credit card or prepaid card / Money transfer, virtual currency, or money service                                                                                             | Product the consumer chose (labels renamed over time)                             |
| sub_product             | VARCHAR | 0.0%           |          4 | General-purpose credit card or charge card / Store credit card / Domestic (US) money transfer                                                                                              | Product detail                                                                    |
| issue                   | VARCHAR | 0.0%           |         29 | Getting a credit card / Problem with a credit reporting company's investigation into / Fraud or scam                                                                                       | Issue the consumer chose from a fixed list                                        |
| sub_issue               | VARCHAR | 28.6%          |         56 | Credit card company isn't resolving a dispute about a purcha / Was not notified of investigation status or results / Confusing or misleading advertising about the credit card             | Issue detail                                                                      |
| narrative               | VARCHAR | 47.1%          |    170,920 | There have been un authorized charged made several from XXXX / I am filing a complaint against Cash App ( Block , Inc. ) du / I am filing a new and distinct complaint against Western Uni | Consumer's own description; published only if the consumer consented              |
| company_public_response | VARCHAR | 63.2%          |         10 | Company has responded to the consumer and the CFPB and choos / Company believes it acted appropriately as authorized by con / Company disputes the facts presented in the complaint        | Company's optional public statement                                               |
| company                 | VARCHAR | 0.0%           |      1,091 | CAPITAL ONE FINANCIAL CORPORATION / AMERICAN EXPRESS COMPANY / Chime Financial Inc                                                                                                         | Company the complaint was sent to (parent-company name)                           |
| state                   | VARCHAR | 0.6%           |         60 | NY / MA / PA                                                                                                                                                                               | Consumer's state                                                                  |
| zip_code                | VARCHAR | 0.1%           |     17,077 | 78573 / 11710 / 93638                                                                                                                                                                      | Consumer's ZIP (may be masked)                                                    |
| tags                    | VARCHAR | 86.4%          |          3 | Older American / Older American, Servicemember / Servicemember                                                                                                                             | 'Older American', 'Servicemember' flags                                           |
| submitted_via           | VARCHAR | 0.0%           |          4 | Web / Phone / Referral                                                                                                                                                                     | Channel: Web, Referral, Phone, ...                                                |
| date_sent               | DATE    | 0.0%           |      1,343 | 2025-04-02 / 2026-03-19 / 2026-02-24                                                                                                                                                       | Date the CFPB forwarded it to the company                                         |
| company_response        | VARCHAR | 0.0%           |          5 | Closed with explanation / Closed with monetary relief / Untimely response                                                                                                                  | How the company closed it: explanation, monetary relief, non-monetary relief, ... |
| timely_response         | VARCHAR | 0.0%           |          2 | No / Yes                                                                                                                                                                                   | Whether the company responded within 15 days                                      |
| complaint_id            | BIGINT  | 0.0%           |    393,108 | 10696973 / 19185940 / 10884967                                                                                                                                                             | Unique complaint number                                                           |

## Traps found

| trap                                                                                              | count / evidence                                                                                    |
|:--------------------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------------------------|
| Archive has 16 columns: 'Consumer consent provided?' and 'Consumer disputed?' are not in it       | narratives are present only where consent was given, so consent = has narrative                     |
| Product renamed: 'Credit card or prepaid card' -> 'Credit card' (and 'Prepaid card')              | old label last used 2023-08-25; new label first used 2023-08-17                                     |
| Old label mixes prepaid cards in; only credit-card sub-products kept                              | 3,393 prepaid rows excluded                                                                         |
| Narrative share collapses in 2026 across the database (0% in the Aug 2026 export)                 | in scope: 60.8% in 2025 vs 35.2% in 2026                                                            |
| Complaints received after 14 Aug 2026 exist in the last export but never got narratives           | 361,832 rows, excluded                                                                              |
| Still 'In progress' (no final company response)                                                   | 2,152 in scope                                                                                      |
| Untimely responses (company missed 15 days)                                                       | 2,483 in scope                                                                                      |
| 2025-26 volume surge is credit reporting, outside this scope                                      | credit reporting = 88.4% of all 2025 complaints                                                     |
| January 2025 spike in scope (Block, Inc. and Early Warning Services)                              | 57,311 complaints vs 7,900 median month                                                             |
| Duplicate Complaint IDs across exports                                                            | 0 duplicates                                                                                        |
| Copy-paste template campaigns: identical narrative text filed many times                          | 39,686 narratives repeat 2,826 texts; largest single text repeated 7,747 times (Cash App, Jan 2025) |
| Company names are parent companies (e.g. 'JPMORGAN CHASE & CO.'); raw counts are not market share | 1,091 companies in scope                                                                            |

![Monthly volume](../charts/00_monthly_volume.png)
