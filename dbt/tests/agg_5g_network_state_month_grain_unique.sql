-- One row per network operator x federal state x month.
select month, network_operator, state_key, count(*) as row_count
from {{ ref('agg_5g_network_state_month') }}
group by all
having count(*) > 1
