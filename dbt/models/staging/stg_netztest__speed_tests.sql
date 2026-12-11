-- Austrian, plausible mobile tests on a mapped network operator's ASN, without demo SIMs.
select
    open_test_uuid,
    time_utc,
    date_trunc('month', time_utc)::date as month,
    cat_technology,
    asn,
    gkz,
    gkz // 10000 as state_key,
    sim_mcc_mnc,
    model as device_model,
    download_kbit / 1000 as download_mbit,
    upload_kbit / 1000 as upload_mbit,
    ping_ms
from {{ source('raw', 'speed_tests') }}
where country_location = 'AT'
    and not implausible
    and cat_technology like '%G'
    and asn in (select asn from {{ ref('dim_networks') }})
    and sim_mcc_mnc is distinct from '232-09'
