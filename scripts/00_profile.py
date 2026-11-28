"""Data profile: grain, columns, the traps - written to docs/data_profile.md."""
import matplotlib.pyplot as plt
import pandas as pd
from common import ROOT, START, END, connect, save, write, BLUE, ORANGE

con = connect()


def one(sql):
    return con.sql(sql).fetchone()[0]


MEANING = {
    "date_received": "Date the CFPB received the complaint",
    "product": "Product the consumer chose (labels renamed over time)",
    "sub_product": "Product detail",
    "issue": "Issue the consumer chose from a fixed list",
    "sub_issue": "Issue detail",
    "narrative": "Consumer's own description; published only if the consumer consented",
    "company_public_response": "Company's optional public statement",
    "company": "Company the complaint was sent to (parent-company name)",
    "state": "Consumer's state",
    "zip_code": "Consumer's ZIP (may be masked)",
    "tags": "'Older American', 'Servicemember' flags",
    "submitted_via": "Channel: Web, Referral, Phone, ...",
    "date_sent": "Date the CFPB forwarded it to the company",
    "company_response": "How the company closed it: explanation, monetary relief, non-monetary relief, ...",
    "timely_response": "Whether the company responded within 15 days",
    "complaint_id": "Unique complaint number",
}

rows = []
for col, meaning in MEANING.items():
    t, n, nulls, distinct = con.sql(f"""select typeof(any_value("{col}")), count(*),
        count(*) filter (where "{col}" is null or "{col}"::varchar = ''), count(distinct "{col}") from scope""").fetchone()
    ex = [str(r[0])[:60] for r in con.sql(f"""select distinct "{col}" from scope
        where "{col}" is not null and "{col}"::varchar <> '' using sample 3000 rows limit 3""").fetchall()]
    rows.append({"column": col, "type": t, "% null/blank": f"{nulls / n:.1%}", "distinct": f"{distinct:,}",
                 "examples": " / ".join(ex), "meaning": meaning})
cols = pd.DataFrame(rows)

exports = write(con.sql("""
select export_no, min(date_received) as first_date, max(date_received) as last_date, count(*) as rows,
       round(avg((coalesce(narrative, '') <> '')::int), 3) as narrative_share
from complaints group by 1 order by 1
""").df(), "export_controls")

traps = pd.DataFrame([
    ("Archive has 16 columns: 'Consumer consent provided?' and 'Consumer disputed?' are not in it",
     "narratives are present only where consent was given, so consent = has narrative"),
    ("Product renamed: 'Credit card or prepaid card' -> 'Credit card' (and 'Prepaid card')",
     f"old label last used {one("select max(date_received) from complaints where product = 'Credit card or prepaid card'")}; "
     f"new label first used {one("select min(date_received) from complaints where product = 'Credit card'")}"),
    ("Old label mixes prepaid cards in; only credit-card sub-products kept",
     f"{one("select count(*) from complaints where product = 'Credit card or prepaid card' and sub_product not in ('General-purpose credit card or charge card', 'Store credit card')"):,} prepaid rows excluded"),
    ("Narrative share collapses in 2026 across the database (0% in the Aug 2026 export)",
     f"in scope: {one('select avg(has_narrative::int) from scope where year(date_received) = 2025'):.1%} in 2025 vs "
     f"{one('select avg(has_narrative::int) from scope where year(date_received) = 2026'):.1%} in 2026"),
    ("Complaints received after 14 Aug 2026 exist in the last export but never got narratives",
     f"{one("select count(*) from complaints where date_received > '2026-08-14'"):,} rows, excluded"),
    ("Still 'In progress' (no final company response)",
     f"{one('select count(*) from scope where in_progress'):,} in scope"),
    ("Untimely responses (company missed 15 days)",
     f"{one("select count(*) from scope where timely_response = 'No'"):,} in scope"),
    ("2025-26 volume surge is credit reporting, outside this scope",
     f"credit reporting = {one("select avg((product ilike 'credit report%')::int) from complaints where year(date_received) = 2025"):.1%} of all 2025 complaints"),
    ("January 2025 spike in scope (Block, Inc. and Early Warning Services)",
     f"{one("select count(*) from scope where month = '2025-01-01'"):,} complaints vs "
     f"{one("select median(n) from (select month, count(*) n from scope group by 1)"):,.0f} median month"),
    ("Duplicate Complaint IDs across exports",
     f"{one('select count(*) - count(distinct complaint_id) from complaints'):,} duplicates"),
    ("Copy-paste template campaigns: identical narrative text filed many times",
     f"{one('select sum(n) from (select count(*) n from scope where has_narrative group by narrative having count(*) > 1)'):,.0f} "
     f"narratives repeat {one('select count(*) from (select narrative from scope where has_narrative group by 1 having count(*) > 1)'):,} texts; "
     f"largest single text repeated {one('select max(n) from (select count(*) n from scope where has_narrative group by narrative)'):,} times (Cash App, Jan 2025)"),
    ("Company names are parent companies (e.g. 'JPMORGAN CHASE & CO.'); raw counts are not market share",
     f"{one('select count(distinct company) from scope'):,} companies in scope"),
], columns=["trap", "count / evidence"])

vol = con.sql("""
select month, segment, count(*) as complaints, count(*) filter (where has_narrative) as with_narrative
from scope group by all order by all
""").df()
fig, ax = plt.subplots(figsize=(9, 4))
for seg, col in [("Credit card", BLUE), ("Wallet / transfer", ORANGE)]:
    d = vol[vol.segment == seg]
    ax.plot(d.month, d.complaints / 1e3, color=col, label=f"{seg}: all")
    ax.plot(d.month, d.with_narrative / 1e3, color=col, ls=":", lw=1.5, label=f"{seg}: with narrative")
ax.set_ylabel("Complaints per month (thousands)")
ax.legend(loc="upper left")
ax.set_title("No gaps from Jan 2023 to Aug 2026; one huge wallet spike in Jan 2025")
save(fig, "00_monthly_volume")

n_scope = one("select count(*) from scope")
md = f"""# Data profile - CFPB complaints with narratives (credit cards and digital wallets)

Source: CFPB Consumer Complaint Database Narratives Archive, exports 4-21
(https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/).

## Grain

One row = one complaint a consumer filed with the CFPB, with the company's response as of the export.
All 18 exports: {one('select count(*) from complaints'):,} complaints, received
{one('select min(date_received) from complaints')} to {one('select max(date_received) from complaints')},
{one('select count(*) - count(distinct complaint_id) from complaints'):,} duplicate IDs.

Project scope: received {START} to {END}; products 'Credit card', 'Credit card or prepaid card' (credit-card
sub-products only) and 'Money transfer, virtual currency, or money service' (domestic transfers and
mobile/digital wallets only): **{n_scope:,} complaints**, of which
{one('select count(*) from scope where has_narrative'):,} have a narrative.

## Exports

{exports.to_markdown(index=False)}

## Columns (in-scope rows)

{cols.to_markdown(index=False)}

## Traps found

{traps.to_markdown(index=False)}

![Monthly volume](../charts/00_monthly_volume.png)
"""
(ROOT / "docs" / "data_profile.md").parent.mkdir(exist_ok=True)
(ROOT / "docs" / "data_profile.md").write_text(md, encoding="utf-8")
print(cols[["column", "type", "% null/blank", "distinct"]].to_string(index=False))
print()
print(traps.to_string(index=False))
