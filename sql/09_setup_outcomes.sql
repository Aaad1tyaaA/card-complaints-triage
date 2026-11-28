create or replace temp table outcomes as
select s.complaint_id, s.month, s.segment, s.company, coalesce(s.issue, '(missing)') as issue,
       coalesce(not s.in_progress and s.relief is not null, false) as resolved,
       coalesce(s.relief, false) as relief,
       coalesce(s.explanation_only, false) as explanation_only,
       s.timely is not null as timely_known, coalesce(s.timely, false) as timely,
       t.root_cause_rules as root_cause, coalesce(t.is_template, false) as is_template
from scope s left join rules_tags t using (complaint_id);

create or replace temp view outcome_variants as
select *, 'all' as variant from outcomes
union all
select *, 'exclude_flagged' as variant from outcomes where not is_template;

create or replace temp table cause_summary as
select variant, coalesce(segment, 'All') as segment, root_cause, count(*) as complaints,
       count(*) filter (where resolved) as resolved,
       count(*) filter (where resolved and relief) as relief
from outcome_variants where root_cause is not null
group by grouping sets ((variant, segment, root_cause), (variant, root_cause));

create or replace temp view company_counts as
select segment, company, count(*) as count
from outcomes where resolved and company is not null group by all;

create or replace temp view compared_firms as
select segment, company from company_counts
qualify row_number() over (partition by segment order by count desc, company) <= 5;

create or replace temp view company_cells as
select variant, o.segment, o.company, issue, count(*) as resolved, sum(relief::int) as relief
from outcome_variants o join compared_firms f using (segment, company)
where o.resolved group by all;

create or replace temp view issue_weights as
with reference as (
    select segment, issue, count(*) as standard_count from outcomes where resolved group by all
), segments as (select segment, count(*) as firms from compared_firms group by segment),
supported as (
    select segment, issue, count(*) as firms from company_cells
    where variant = 'exclude_flagged' and resolved >= 20 group by all
), labelled as (
    select r.*, coalesce(s.firms >= 2 and s.firms = p.firms, false) as common_support
    from reference r join segments s using (segment) left join supported p using (segment, issue)
)
select issue, standard_count, common_support,
       case when common_support then standard_count /
           sum(standard_count) filter (where common_support) over (partition by segment) else 0 end as weight,
       segment
from labelled;
