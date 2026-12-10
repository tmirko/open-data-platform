{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='month', tags=['monthly']) }}
select
    f.month,
    n.network_operator,
    f.state_key,
    count(*) as test_count,
    median(f.download_mbit) as median_download_mbit,
    median(f.upload_mbit) as median_upload_mbit,
    median(f.ping_ms) as median_ping_ms
from {{ ref('fct_speed_tests') }} as f
join {{ ref('dim_networks') }} as n using (asn)
where f.cat_technology = '5G'
    and f.month = '{{ var("month") }}-01'::date
group by all
