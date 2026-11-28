with fixes(root_cause, fix, effort) as (values
    ('fraud_unauthorized', 'Route unauthorized activity to a fraud specialist', 3.0),
    ('scam_authorized', 'Create a scam intake and recovery queue', 4.0),
    ('merchant_dispute', 'Guide customers through dispute evidence collection', 3.0),
    ('payment_posting', 'Route payment posting issues to reconciliation', 2.0),
    ('account_closed_frozen', 'Provide restriction status and review requests', 4.0),
    ('transfer_problem', 'Track pending transfers and trigger trace requests', 3.0)
), precision as (
    -- Rules precision for each cause in the blinded 200-case review
    select case scope when 'All cases' then 'all' else 'exclude_flagged' end as variant,
           category as root_cause, precision_vs_assistant as confidence
    from review_categories where scope in ('All cases', 'Excluding flagged')
), segment_totals as (
    select variant, segment, sum(resolved) as resolved, sum(relief) as relief
    from cause_summary where segment <> 'All' group by all
), baseline as (
    select c.variant, c.root_cause, f.fix, f.effort as effort_person_months,
           sum(c.complaints) as reach, sum(c.resolved) as resolved,
           sum(c.relief) / sum(c.resolved) as relief_rate,
           sum(c.resolved * (t.relief - c.relief) / (t.resolved - c.resolved)) / sum(c.resolved) as benchmark_rate
    from cause_summary c join fixes f using (root_cause) join segment_totals t using (variant, segment)
    group by all
), impact as (
    select b.*, b.benchmark_rate - b.relief_rate as relief_gap,
           1 - b.relief_rate as impact, p.confidence
    from baseline b join precision p using (variant, root_cause)
), scores as (
    select *, reach * impact * confidence / effort_person_months as rice from impact
)
select variant, row_number() over (partition by variant order by rice desc, reach desc) as rank,
       fix, root_cause, reach, resolved, relief_rate, benchmark_rate, relief_gap, impact, confidence,
       'Rules precision in blinded 200-case review' as confidence_basis, effort_person_months, rice
from scores order by variant, rank;
