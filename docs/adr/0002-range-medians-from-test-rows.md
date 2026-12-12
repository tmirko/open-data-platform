# Report computes reporting-range medians in the browser from 5G test rows

A reporting range can be any run of whole months, and its median cannot be derived from monthly medians, so the report ships one row per counted 5G test (month, network operator, federal state, download, upload, ping) as Parquet and computes medians in the browser with DuckDB-WASM. This keeps medians exact and needs no per-range models, at the cost of a payload that grows with every month; Dagster exports the file after each monthly run because nothing else may open the warehouse (ADR-0001).

## Considered Options

- **Monthly download histograms, median from summed bins**: tiny payload but approximate medians; the fallback if the Parquet payload grows too large to load comfortably.
- **Precomputed month / year / all-time aggregates only**: exact and small, but rules out arbitrary ranges.
