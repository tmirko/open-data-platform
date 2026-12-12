import os
from pathlib import Path

import dagster as dg
import duckdb

# Counted 5G tests, as in the 5G aggregate (agg_5g_network_state_month), with only the columns the report reads.
QUERY = """
select f.month, n.network_operator, f.state_key, s.federal_state, f.download_mbit, f.upload_mbit, f.ping_ms
from fct_speed_tests as f
join dim_networks as n using (asn)
join dim_federal_states as s using (state_key)
where f.cat_technology = '5G' and not f.exceeds_burst_cap
order by f.month, n.network_operator, f.state_key
"""


def export_report_data(warehouse: str, output: Path) -> int:
    """Write the counted 5G tests to a Parquet file, replacing it only once complete; return the rows written."""
    with duckdb.connect(warehouse, read_only=True) as con:
        # use_tmp_file: DuckDB writes beside the target and renames it into place on success.
        return con.execute(f"copy ({QUERY}) to '{output}' (format parquet, use_tmp_file true)").fetchone()[0]


@dg.asset(
    deps=["fct_speed_tests"],
    # Eager, but without waiting for every month of the fact to exist.
    automation_condition=dg.AutomationCondition.eager().without(~dg.AutomationCondition.any_deps_missing()),
)
def report_data() -> dg.MaterializeResult:
    """Every counted 5G test with its network operator, federal state and month: the report's only data (ADR-0002)."""
    output = Path(os.environ["REPORT_DATA_PATH"])
    rows = export_report_data(os.environ["WAREHOUSE_PATH"], output)
    return dg.MaterializeResult(metadata={"rows": rows, "size_bytes": output.stat().st_size})


# Dagster's default automation sensor starts stopped; this one runs as soon as the code location loads.
report_data_automation = dg.AutomationConditionSensorDefinition(
    "report_data_automation", target=[report_data], default_status=dg.DefaultSensorStatus.RUNNING
)
