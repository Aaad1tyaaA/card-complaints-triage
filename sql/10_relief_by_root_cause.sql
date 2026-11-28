select variant, root_cause, complaints, resolved, relief, segment,
       relief / nullif(resolved, 0) as relief_rate
from cause_summary order by variant, segment, root_cause;
