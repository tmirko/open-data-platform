# Austrian 5G Speed Report

[![CI](https://github.com/tmirko/open-data-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/tmirko/open-data-platform/actions/workflows/ci.yml)

Which mobile network has the fastest 5G in each Austrian federal state? An automated monthly pipeline over crowdsourced RTR-Netztest speed tests (since 2024-01), published as a static report.

**Live report → https://tmirko.github.io/open-data-platform/**

![Report: fastest network per federal state](docs/report.png)

## Architecture

```mermaid
flowchart LR
    rtr[RTR-Netztest<br>monthly export] --> raw[Dagster<br>raw speed tests]
    raw --> stg[dbt staging]
    stg --> fct[dbt fact]
    fct --> ifc[dbt interface view]
    ifc --> pq[Parquet export]
    pq --> ev[Evidence report<br>DuckDB-WASM]
    ev --> gh[GitHub Pages]
```

**Stack:** Dagster · dbt · DuckDB · Postgres (Dagster metadata) · Evidence · Docker Compose · pixi · pytest + Playwright

## Engineering highlights

- **Orchestration:** Dagster with monthly partitions and eager automation; a new month flows from raw to report with no schedules ([ADR-0003](docs/adr/0003-eager-automation-virtual-views.md)).
- **Modelling:** dbt layers staging → fact → `ifc_` interface view, with seeds mapping each test's ASN to its carrying network.
- **Data quality:** only [counted tests](GLOSSARY.md#speed-tests) count: implausible tests and demo SIMs are dropped, test bursts are capped at 10 per device group, and cells under 100 tests are flagged as low-count.
- **Exact medians for any month range:** the report ships counted test rows as Parquet and computes medians in the browser with DuckDB-WASM ([ADR-0002](docs/adr/0002-range-medians-from-test-rows.md)).

Domain terms are defined in [GLOSSARY.md](GLOSSARY.md).

## Run locally

Requires Docker and [pixi](https://pixi.sh).

```sh
cp .env.example .env   # set POSTGRES_PASSWORD
pixi run up            # Dagster UI at localhost:3000
pixi run report        # report at localhost:3001/open-data-platform/
```

## License

Code: [MIT](LICENSE). Data: [RTR-Netztest open data](https://www.rtr.at/TKP/service/rtr-nettest/help/legal_aspects/netztest_3rd_party_open_data.en.html), © RTR-GmbH, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
