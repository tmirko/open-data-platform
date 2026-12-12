-- Every network operator x federal state x month cell with fewer than min_test_count 5G tests is flagged, and no other cell is:
-- below that count the median's 95% bootstrap CI spans about half the median itself.
select month, network_operator, state_key, test_count, is_low_test_count
from {{ ref('agg_5g_network_state_month') }}
where is_low_test_count is distinct from (test_count < {{ var('min_test_count') }})
