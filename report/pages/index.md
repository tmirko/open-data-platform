---
title: 5G speed by federal state and network operator
---

<Dropdown name=preset data={presets} value=value label=label order=sort title="Reporting range" defaultValue="latest"/>

<!-- Mounted even when hidden, so the range query always has its inputs. -->
<span hidden={inputs.preset.value !== 'custom'}>
<Dropdown name=from data={months} value=value label=label order=month title="From"/>
<Dropdown name=to data={months} value=value label=label order="month desc" title="To"/>
</span>

## <Value data={range} column=label/>

<FastestNetworkMap data={fastest}/>

<DataTable data={cells} rows=all>
    <Column id=federal_state title="Federal state"/>
    <Column id=network_operator title="Network operator"/>
    <Column id=median_download_mbit title="Median download (Mbit/s)" fmt="0.0"/>
    <Column id=median_upload_mbit title="Median upload (Mbit/s)" fmt="0.0"/>
    <Column id=median_ping_ms title="Median ping (ms)" fmt="0.0"/>
    <Column id=test_count title="5G tests" fmt="#,##0"/>
    <Column id=low_count title="Note"/>
</DataTable>

<footer>

Data: <Value data={bounds} column=first_month fmt="mmmm yyyy"/> – <Value data={bounds} column=latest_month fmt="mmmm yyyy"/>
Speed tests from [RTR-Netztest](https://www.netztest.at/) open data, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Federal-state boundaries from [Statistik Austria](https://www.statistik.at/), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

</footer>

<!-- Page queries; Evidence runs them wherever they sit, and dev mode shows each one inline, so they come last. -->

```sql months
select distinct month, month::varchar as value, strftime(month, '%B %Y') as label
from report.tests_5g
```

```sql bounds
select min(month) as first_month, max(month) as latest_month from ${months}
```

```sql presets
-- Reporting ranges of whole months; each calendar year is clamped to the data, so a partial year gets its month span in the label.
with bounds as (select * from ${bounds}),
years as (
    select year(month) as yr, min(month) as start_month, max(month) as end_month
    from ${months}
    group by all
)
select 'latest' as value, 'Latest month' as label, latest_month as start_month, latest_month as end_month, 0 as sort
from bounds
union all
select 'last12', 'Last 12 months', greatest(first_month, (latest_month - interval 11 month)::date), latest_month, 1
from bounds
union all
select
    yr::varchar,
    yr::varchar || case
        when month(start_month) = 1 and month(end_month) = 12 then ''
        when start_month = end_month then ' (' || strftime(start_month, '%b') || ')'
        else ' (' || strftime(start_month, '%b') || '–' || strftime(end_month, '%b') || ')'
    end,
    start_month,
    end_month,
    yr
from years
union all
select 'all', 'All time', first_month, latest_month, 10000 from bounds
union all
select 'custom', 'Custom range', null, null, 10001
```

```sql range
with selected as (
    select
        coalesce(start_month, least('${inputs.from.value}', '${inputs.to.value}')::date) as start_month,
        coalesce(end_month, greatest('${inputs.from.value}', '${inputs.to.value}')::date) as end_month
    from ${presets}
    where value = '${inputs.preset.value}'
)
select
    *,
    case
        when start_month = end_month then strftime(start_month, '%B %Y')
        else strftime(start_month, '%B %Y') || ' – ' || strftime(end_month, '%B %Y')
    end as label
from selected
```

```sql cells
-- Medians over all the range's 5G tests, never combined monthly medians (ADR-0002).
-- Every federal state x network operator gets a row, so a cell with no tests in the range still shows as low-count.
select
    state_key,
    federal_state,
    network_operator,
    median(download_mbit) as median_download_mbit,
    median(upload_mbit) as median_upload_mbit,
    median(ping_ms) as median_ping_ms,
    count(month) as test_count,
    -- A low-count cell has fewer than 100 5G tests (GLOSSARY.md; the threshold issue #6 set for the warehouse).
    case when count(month) < 100 then 'Low count' else '' end as low_count
from (select distinct state_key, federal_state from report.tests_5g)
cross join (select distinct network_operator from report.tests_5g)
left join (
    select t.*
    from report.tests_5g t, ${range} r
    where t.month between r.start_month and r.end_month
) using (state_key, federal_state, network_operator)
group by all
order by federal_state, network_operator
```

```sql fastest
-- The fastest network per federal state is the network operator with the highest median download. The state is undecided
-- if any of the three network operators has a low-count cell there (or none at all), or the top medians are exactly equal.
with ranked as (
    select
        state_key,
        count(*) filter (where low_count = '') as counted_operators,
        list(median_download_mbit order by median_download_mbit desc) as medians,
        list(network_operator order by median_download_mbit desc) as ranking
    from ${cells}
    group by state_key
),
decided as (
    select state_key, ranking[1] as fastest_network, ranking[2] as runner_up, medians[1] - medians[2] as margin_mbit
    from ranked
    where counted_operators = 3 and medians[1] > medians[2]
)
select c.state_key, c.network_operator, c.median_download_mbit, c.test_count, c.low_count, d.fastest_network, d.runner_up, d.margin_mbit
from ${cells} c
left join decided d using (state_key)
order by c.state_key, c.median_download_mbit desc nulls last, c.network_operator
```
