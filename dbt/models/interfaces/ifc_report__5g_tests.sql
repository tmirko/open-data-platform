-- The report's interface (ADR-0002): one row per counted 5G test, with only the columns the report reads.
select f.month, n.network_operator, f.state_key, s.federal_state, f.download_mbit, f.upload_mbit, f.ping_ms
from {{ ref('fct_speed_tests') }} as f
join {{ ref('dim_networks') }} as n using (asn)
join {{ ref('dim_federal_states') }} as s using (state_key)
where f.cat_technology = '5G' and not f.exceeds_burst_cap
