with reference as (
    select segment, sum(standard_count) as standard_resolved,
           sum(standard_count) filter (where common_support) as standard_supported,
           count(*) filter (where common_support) as supported_issues
    from issue_weights group by segment
)
select c.variant, c.segment, c.company, sum(c.resolved) as resolved,
       coalesce(sum(c.resolved) filter (where w.common_support), 0) as supported_resolved,
       sum(c.relief) / sum(c.resolved) as raw_rate,
       sum(c.relief) filter (where w.common_support) / sum(c.resolved) filter (where w.common_support) as raw_supported_rate,
       sum(w.weight * c.relief / c.resolved) filter (where w.common_support) as adjusted_rate,
       coalesce(r.standard_supported, 0) / r.standard_resolved as standard_coverage,
       coalesce(sum(c.resolved) filter (where w.common_support), 0) / sum(c.resolved) as company_coverage,
       r.supported_issues, r.standard_resolved, 20 as min_cell
from company_cells c join issue_weights w using (segment, issue) join reference r using (segment)
group by c.variant, c.segment, c.company, r.standard_resolved, r.standard_supported, r.supported_issues
order by c.variant, c.segment, resolved desc, c.company;
