import os
from pathlib import Path

import dagster as dg
import duckdb

QUERY = "from ifc_report__5g_tests order by month, network_operator, state_key"


def export_report_data(warehouse: str, output: Path) -> int:
    """Write the counted 5G tests to a Parquet file, replacing it only once complete; return the rows written."""
    with duckdb.connect(warehouse, read_only=True) as con:
        # use_tmp_file: DuckDB writes beside the target and renames it into place on success.
        return con.execute(f"copy ({QUERY}) to '{output}' (format parquet, use_tmp_file true)").fetchone()[0]


@dg.asset(
    deps=["ifc_report__5g_tests"],
    # Eager, but without waiting for every month of the fact to exist (ADR-0003).
    automation_condition=dg.AutomationCondition.eager().without(~dg.AutomationCondition.any_deps_missing()).resolve_through_virtual(),
)
def report_data() -> dg.MaterializeResult:
    """Every counted 5G test with its network operator, federal state and month: the report's only data (ADR-0002)."""
    output = Path(os.environ["REPORT_DATA_PATH"])
    rows = export_report_data(os.environ["WAREHOUSE_PATH"], output)
    return dg.MaterializeResult(metadata={"rows": rows, "size_bytes": output.stat().st_size})
