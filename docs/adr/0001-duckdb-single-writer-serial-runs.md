# DuckDB single writer: runs execute one at a time

The warehouse is a single DuckDB file, which only one process can hold for writing, and no writer can open it while another process (including `pixi run explore`) has it open. So Dagster runs are queued with `max_concurrent_runs: 1` and execute their steps one at a time, which makes a monthly backfill run partition by partition. We accept the slower backfill for a zero-ops warehouse; a client-server warehouse (Postgres, MotherDuck) would lift this limit.
