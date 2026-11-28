with months as (select distinct month from scope),
issues as (select distinct segment, issue from scope),
observed as (select segment, issue, month, count(*) as complaints from scope group by all),
series as (
    select i.segment, i.issue, m.month, coalesce(o.complaints, 0) as complaints
    from issues i cross join months m left join observed o using (segment, issue, month)
), previous_six as (
    select *, list(complaints) over prior as previous, median(complaints) over prior as baseline
    from series
    window prior as (partition by segment, issue order by month rows between 6 preceding and 1 preceding)
), scores as (
    select segment, issue, month, complaints, baseline,
           (complaints - baseline) /
             (1.4826 * greatest(1, list_median(list_transform(previous, n -> abs(n - baseline))))) as robust_z,
           complaints - baseline as excess
    from previous_six where len(previous) = 6
)
select * from scores where robust_z > 3.5 and excess > 200 and baseline >= 20
order by excess desc, segment, issue, month;
