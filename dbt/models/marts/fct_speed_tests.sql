{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='month', tags=['monthly']) }}
-- Lineage to the dimensions the keys point at; the relationships tests check the keys.
-- depends_on: {{ ref('dim_networks') }}, {{ ref('dim_federal_states') }}
select open_test_uuid, time_utc, month, cat_technology, asn, gkz, state_key, sim_mcc_mnc, device_model, download_mbit, upload_mbit, ping_ms,
    -- A test burst's tests beyond its first 10, which results leave out. A device group is a municipality x SIM code x ASN x device model.
    row_number() over (
        partition by time_utc::date, cat_technology, gkz, sim_mcc_mnc, asn, device_model
        order by time_utc, open_test_uuid
    ) > 10 as exceeds_burst_cap
from {{ ref('stg_netztest__speed_tests') }}
where month = '{{ var("month") }}-01'::date
