{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='month', tags=['monthly']) }}
-- depends_on: {{ ref('dim_networks') }}, {{ ref('dim_federal_states') }}
select open_test_uuid, time_utc, month, cat_technology, asn, state_key, download_mbit, upload_mbit, ping_ms
from {{ ref('stg_netztest__speed_tests') }}
where month = '{{ var("month") }}-01'::date
