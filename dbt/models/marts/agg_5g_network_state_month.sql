{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='month', on_schema_change='append_new_columns', tags=['monthly']) }}
-- Test count and median 5G download, upload and ping per network operator, federal state and month.
-- is_low_test_count flags cells too small for a precise median; consumers filter on it rather than lose the cell.
select
    f.month,
    n.network_operator,
    f.state_key,
    count(*) as test_count,
    count(*) < {{ var('min_test_count') }} as is_low_test_count,
    median(f.download_mbit) as median_download_mbit,
    median(f.upload_mbit) as median_upload_mbit,
    median(f.ping_ms) as median_ping_ms
from {{ ref('fct_speed_tests') }} as f
join {{ ref('dim_networks') }} as n using (asn)
where f.cat_technology = '5G'
    and not f.exceeds_burst_cap
    and f.month = '{{ var("month") }}-01'::date
group by all
