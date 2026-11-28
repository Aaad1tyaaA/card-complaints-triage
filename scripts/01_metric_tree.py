"""Customer-experience metric tree: volume, mix, timely, relief, explanation-only and narrative rates."""
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from common import connect, save, write, BLUE, ORANGE, INK2

con = connect()

# Response-based rates exclude complaints still 'In progress' (no final response yet).
METRICS = """
count(*)                                                              as complaints,
round(avg(timely::int), 4)                                            as timely_rate,
round(avg(relief::int) filter (where not in_progress), 4)             as relief_rate,
round(avg((company_response = 'Closed with monetary relief')::int)
      filter (where not in_progress), 4)                              as monetary_relief_rate,
round(avg(explanation_only::int) filter (where not in_progress), 4)   as explanation_only_rate,
round(avg(has_narrative::int), 4)                                     as narrative_rate
"""


def by(keys, where="", order="complaints desc", limit=""):
    return con.sql(f"select {keys}, {METRICS} from scope {where} group by all order by {order} {limit}").df()


overall = write(by("'All in scope' as scope_name"), "kpi_overall")
monthly = write(by("month, segment", order="1, 2"), "kpi_monthly")
segment = write(by("segment"), "kpi_segment")
sub = write(by("segment, sub_product"), "kpi_sub_product")
issue = write(by("segment, issue"), "kpi_issue")
top10 = write(by("company", limit="limit 10"), "kpi_top10_companies")

print("Overall:")
print(overall.to_string(index=False))
print("\nBy segment:")
print(segment.to_string(index=False))
print("\nTop 10 companies (raw counts are not market share):")
print(top10.to_string(index=False))

# Chart 1: relief rate over time by segment.
fig, ax = plt.subplots(figsize=(9, 4.2))
for seg, col in [("Credit card", BLUE), ("Wallet / transfer", ORANGE)]:
    d = monthly[monthly.segment == seg]
    ax.plot(d.month, d.relief_rate, color=col, label=seg)
ax.yaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
ax.set_ylabel("Closed with relief")
ax.legend(loc="center left")
yr = write(by("year(month) as year, segment", order="1, 2"), "kpi_yearly")
c = yr[yr.segment == "Credit card"].set_index("year").relief_rate
ax.set_title(f"Card relief fell from {c[2024]:.0%} (2024) to {c[2026]:.0%} (2026); wallets stayed below cards throughout")
save(fig, "01_relief_by_segment")

# Chart 2: top 10 companies - relief rate, sorted.
t = top10.sort_values("relief_rate")
fig, ax = plt.subplots(figsize=(9, 4.8))
ax.barh(t.company.str.slice(0, 38), t.relief_rate, color=BLUE, height=0.6)
for y, (v, n) in enumerate(zip(t.relief_rate, t.complaints)):
    ax.text(v + 0.005, y, f"{v:.0%}  ({n:,} complaints)", va="center", color=INK2, fontsize=8)
ax.xaxis.set_major_formatter(mt.PercentFormatter(1, decimals=0))
ax.set_xlim(0, max(t.relief_rate) * 1.35)
ax.set_xlabel("Share of closed complaints with monetary or non-monetary relief")
ax.set_title(f"Relief rates range from {t.relief_rate.min():.0%} to {t.relief_rate.max():.0%} across the 10 most-complained-about firms")
save(fig, "01_relief_top10")
