-- Rules tags cover every scoped complaint with a nonempty narrative.
-- Read the coverage marker from the tags to avoid a scan of narrative text.
create or replace temp table scope as
select c.complaint_id, c.company, c.sub_product, c.issue, c.company_response,
       case when product = 'Money transfer, virtual currency, or money service'
            then 'Wallet / transfer' else 'Credit card' end                       as segment,
       date_trunc('month', date_received)::date                                  as month,
       t.complaint_id is not null                                                as has_narrative,
       company_response in ('Closed with monetary relief', 'Closed with non-monetary relief') as relief,
       company_response = 'Closed with explanation'                              as explanation_only,
       company_response = 'In progress'                                          as in_progress,
       timely_response = 'Yes'                                                   as timely
from complaints c left join rules_tags t using (complaint_id)
where date_received between '2023-01-01' and '2026-08-14'
  and (product = 'Credit card'
       or (product = 'Credit card or prepaid card' and sub_product in ('General-purpose credit card or charge card', 'Store credit card'))
       or (product = 'Money transfer, virtual currency, or money service' and sub_product in ('Domestic (US) money transfer', 'Mobile or digital wallet')));

