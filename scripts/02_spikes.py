"""Spike detection: monthly complaints per issue vs a rolling median baseline (robust z-score)."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from common import connect, save, write, BLUE, ORANGE, GREY

WINDOW, MIN_HISTORY, Z_CUT, MIN_EXCESS, MIN_BASELINE = 6, 6, 3.5, 200, 20
con = connect()

# Full month x issue grid so months with zero complaints count as zero.
series = con.sql("""
with m as (select distinct month from scope), i as (select distinct segment, issue from scope),
c as (select segment, issue, month, count(*) as n from scope group by all)
select i.segment, i.issue, m.month, coalesce(c.n, 0) as complaints
from i cross join m left join c using (segment, issue, month)
order by all
""").df()


def robust(g):
    prior = g.complaints.shift(1).rolling(WINDOW, min_periods=MIN_HISTORY)
    g["baseline"] = prior.median()
    mad = g.complaints.shift(1).rolling(WINDOW, min_periods=MIN_HISTORY).apply(
        lambda x: np.median(np.abs(x - np.median(x))), raw=True)
    g["robust_z"] = (g.complaints - g.baseline) / (1.4826 * mad.clip(lower=1))
    return g


series = series.groupby(["segment", "issue"], group_keys=False).apply(robust)
write(series, "issue_monthly_series")
# A spike needs an established baseline: new issue labels (CFPB renamed issues in Aug 2023) start at 0.
flags = series[(series.robust_z > Z_CUT) & (series.complaints - series.baseline > MIN_EXCESS)
               & (series.baseline >= MIN_BASELINE)].copy()
flags["excess"] = flags.complaints - flags.baseline
write(flags.sort_values("excess", ascending=False), "spike_flags")
# Top 3 distinct events: a different issue and a different month each.
picked = []
for _, r in flags.sort_values("excess", ascending=False).iterrows():
    if all(r.issue != p.issue and r.month != p.month for p in picked):
        picked.append(r)
    if len(picked) == 3:
        break
top = pd.DataFrame(picked)

rows = []
for _, r in top.iterrows():
    w = f"segment = '{r.segment}' and issue = '{r.issue.replace(chr(39), chr(39) * 2)}' and month = '{r.month.date()}'"
    comp, comp_n = con.sql(f"select company, count(*) from scope where {w} group by 1 order by 2 desc limit 1").fetchone()
    templ = con.sql(f"""select count(*) filter (where has_narrative and narrative in (
            select narrative from scope where has_narrative group by 1 having count(*) > 1)) / count(*)
        from scope where {w}""").fetchone()[0]
    text, text_n = con.sql(f"""select narrative, count(*) from scope where {w} and has_narrative
        group by 1 order by 2 desc limit 1""").fetchone()
    peak = con.sql(f"select date_received, count(*) from scope where {w} group by 1 order by 2 desc limit 1").fetchone()
    rows.append({"segment": r.segment, "issue": r.issue, "month": r.month.date(), "complaints": int(r.complaints),
                 "baseline": r.baseline, "robust_z": round(r.robust_z, 1), "excess": int(r.excess),
                 "top_company": comp, "top_company_share": round(comp_n / r.complaints, 3),
                 "share_template_text": round(templ, 3), "peak_day": peak[0], "peak_day_complaints": peak[1],
                 "most_repeated_text_count": text_n, "most_repeated_text_start": " ".join(text.split()[:40])})
spikes = write(pd.DataFrame(rows), "top_spikes")
print(f"{len(flags)} issue-months flagged (robust z > {Z_CUT} and > {MIN_EXCESS} above baseline)\n")
for s in rows:
    for k, v in s.items():
        print(f"  {k}: {v}")
    print()

# Chart: the biggest spike's series with its baseline.
b = top.iloc[0]
g = series[(series.segment == b.segment) & (series.issue == b.issue)]
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.plot(g.month, g.complaints, color=ORANGE, label="Complaints")
ax.plot(g.month, g.baseline, color=GREY, ls="--", lw=1.5, label=f"Baseline (median of prior {WINDOW} months)")
ax.set_ylabel("Complaints per month")
ax.legend(loc="upper right")
ax.set_title(f"'{b.issue}' jumped to {int(b.complaints):,} in {b.month:%b %Y} - "
             f"{rows[0]['top_company_share']:.0%} at {rows[0]['top_company']}")
save(fig, "02_top_spike")
