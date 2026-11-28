select company, count(*) as complaints,
       round(avg(timely::int), 4) as timely_rate,
       round(avg(relief::int) filter (where not in_progress), 4) as relief_rate,
       round(avg((company_response = 'Closed with monetary relief')::int)
                 filter (where not in_progress), 4) as monetary_relief_rate,
       round(avg(explanation_only::int) filter (where not in_progress), 4) as explanation_only_rate,
       round(avg(has_narrative::int), 4) as narrative_rate
from scope group by all order by complaints desc, company limit 10;
