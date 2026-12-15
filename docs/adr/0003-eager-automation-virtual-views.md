# Eager automation by default; dbt views are virtual assets

Every asset runs on `AutomationCondition.eager().resolve_through_virtual()` instead of schedules, and dbt views (staging, and the `ifc_` interfaces a consumer reads) are Dagster virtual assets, so they hold no data of their own and automation looks through them to the tables they read. A new month therefore flows raw → fact → report export with no one starting a run, and the report's interface (`ifc_report__5g_tests`) shows in the lineage without being a stored copy. Seeds stay real assets: they are tables loaded from CSV, and as virtual assets a changed CSV would be invisible downstream.

Consequences we accept:

- Virtual assets are a Dagster preview feature; an API change there touches every automation condition.
- Looking through a view does not create it, so an asset also waits until the assets it reads directly exist. Views and the report export, being unpartitioned over monthly assets, do not wait for every month; a new view is first built after the next fact update, and the export only after that.
- Eager only targets the latest monthly partition; older months are backfilled by hand.
- `raw/speed_tests` is fetched once when its month's partition appears. If RTR has not yet published that export, the run fails and eager does not retry: the month stays missing until backfilled.
- Eager can queue several runs at once; they still execute one at a time (ADR-0001).
- `publish_report` is the one exception: tagged `automation: manual`, it is materialized by hand from the Dagster UI or `pixi run publish`, so nothing reaches the public site without a look at the month first.

## Considered Options

- **Schedules per asset**: predictable timing, but every new asset needs its own schedule and downstream refreshes are wired by hand.
- **Views as normal assets**: simpler, but each new fact month marks them stale and they need their own materialization to pass the update on.
- **Cron retry for `raw/speed_tests`** (try daily until the export exists): no silent missing month, at the cost of an exception to the one automation rule.
