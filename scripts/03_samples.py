"""Draw the taxonomy-design sample and the gold set (stratified by segment, unique texts, fixed seed)."""
import pandas as pd
from common import ROOT, connect

con = connect()
LAB = ROOT / "docs" / "labelling"
LAB.mkdir(parents=True, exist_ok=True)

# One row per distinct narrative text (template campaigns would otherwise dominate any sample).
con.sql("""
create or replace temp view uniq as
select complaint_id, segment, sub_product, issue, company, month, narrative
from (select *, row_number() over (partition by narrative order by complaint_id) as k
      from scope where has_narrative) where k = 1
""")
pool = con.sql("""
select *, hash(complaint_id || 'seed-2026') as h from uniq
""").df().sort_values("h")

design = pool.groupby("segment").head(300)
gold = pool.drop(design.index).groupby("segment").head(100)

design[["complaint_id", "segment", "sub_product", "issue", "company", "narrative"]].to_csv(
    LAB / "taxonomy_design_sample.csv", index=False)
gold[["complaint_id", "segment", "sub_product", "issue", "company", "narrative"]].to_csv(
    LAB / "gold_set.csv", index=False)
print(f"unique narratives: {len(pool):,}")
print(f"design sample: {len(design)} ({design.segment.value_counts().to_dict()})")
print(f"gold set: {len(gold)} ({gold.segment.value_counts().to_dict()})")
