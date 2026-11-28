select month, segment, issue, count(*) as complaints,
       count(*) filter (where resolved) as resolved,
       count(*) filter (where resolved and relief) as relief,
       count(*) filter (where resolved and explanation_only) as explanation_only,
       count(*) filter (where timely) as timely,
       count(*) filter (where timely_known) as timely_known,
       count(*) filter (where root_cause is not null) as narratives,
       count(*) filter (where is_template) as template_flags
from outcomes group by all order by month, segment, issue;
