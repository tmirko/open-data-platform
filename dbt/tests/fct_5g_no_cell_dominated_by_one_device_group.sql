-- No network operator x federal state x month cell gets more than half of its counted 5G tests from one device group
-- (municipality x SIM code x ASN x device model): a test burst must not set a cell's median, even spread over several days.
with device_groups as (
    select f.month, n.network_operator, f.state_key, f.gkz, f.sim_mcc_mnc, f.asn, f.device_model, count(*) as test_count
    from {{ ref('fct_speed_tests') }} as f
    join {{ ref('dim_networks') }} as n using (asn)
    where f.cat_technology = '5G'
        and not f.exceeds_burst_cap
    group by all
)
select month, network_operator, state_key, max(test_count) / sum(test_count) as top_device_group_share
from device_groups
group by all
having max(test_count) > 0.5 * sum(test_count)
