---
title: 5G speed by federal state and network operator
---

```sql months
select min(month) as first_month, max(month) as latest_month from report.tests_5g
```

```sql cells
select
    federal_state,
    network_operator,
    median(download_mbit) as median_download_mbit,
    median(upload_mbit) as median_upload_mbit,
    median(ping_ms) as median_ping_ms,
    count(*) as test_count
from report.tests_5g
where month = (select max(month) from report.tests_5g)
group by all
order by federal_state, network_operator
```

## <Value data={months} column=latest_month fmt="mmmm yyyy"/>

<DataTable data={cells} rows=all>
    <Column id=federal_state title="Federal state"/>
    <Column id=network_operator title="Network operator"/>
    <Column id=median_download_mbit title="Median download (Mbit/s)" fmt="0.0"/>
    <Column id=median_upload_mbit title="Median upload (Mbit/s)" fmt="0.0"/>
    <Column id=median_ping_ms title="Median ping (ms)" fmt="0.0"/>
    <Column id=test_count title="5G tests" fmt="#,##0"/>
</DataTable>

<footer>

Data: <Value data={months} column=first_month fmt="mmmm yyyy"/> – <Value data={months} column=latest_month fmt="mmmm yyyy"/>
Speed tests from [RTR-Netztest](https://www.netztest.at/) open data, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Federal-state boundaries from [Statistik Austria](https://www.statistik.at/), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

</footer>
