import os
import shutil
import tempfile
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

import dagster as dg
import duckdb

from open_data_platform.defs.warehouse.template_vars import EAGER, MONTHLY

EXPORT_URL = "https://www.netztest.at/RMBTStatisticServer/export/{name}.zip"

COLUMNS = {
    "open_test_uuid": "VARCHAR",
    "time_utc": "TIMESTAMP",
    "cat_technology": "VARCHAR",
    "gkz": "INTEGER",
    "country_location": "VARCHAR",
    "download_kbit": "INTEGER",
    "upload_kbit": "INTEGER",
    "ping_ms": "DOUBLE",
    "sim_mcc_mnc": "VARCHAR",
    "asn": "BIGINT",
    "implausible": "BOOLEAN",
    "model": "VARCHAR",
}


def load_month(warehouse: str, csv_path: Path, month: date) -> int:
    """Replace the month's rows in raw.speed_tests with those in an RTR-Netztest export CSV, in one transaction; return the rows loaded."""
    columns = ", ".join(COLUMNS)
    in_month = "time_utc >= $month and time_utc < $month + interval 1 month"
    with duckdb.connect(warehouse) as con:
        con.execute("begin")
        con.execute("create schema if not exists raw")
        con.execute(f"create table if not exists raw.speed_tests ({', '.join(f'{c} {t}' for c, t in COLUMNS.items())})")
        con.execute(f"delete from raw.speed_tests where {in_month}", {"month": month})
        rows = con.execute(
            f"insert into raw.speed_tests select {columns} from read_csv($csv, header = true, types = $types) where {in_month}",
            {"csv": str(csv_path), "types": COLUMNS, "month": month},
        ).fetchone()[0]
        con.execute("commit")
    return rows


# Eager fetches each new month once; if RTR has not published it yet, the month stays missing until backfilled (ADR-0003).
@dg.asset(key_prefix="raw", partitions_def=MONTHLY, automation_condition=EAGER)
def speed_tests(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """Every RTR-Netztest speed test of the month, as published in the monthly open-data export."""
    month = context.partition_key
    name = f"netztest-opendata-{month}"
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / f"{name}.zip"
        with urllib.request.urlopen(EXPORT_URL.format(name=name), timeout=60) as response, archive.open("wb") as f:
            shutil.copyfileobj(response, f)
        with zipfile.ZipFile(archive) as z:
            csv_path = z.extract(f"{name}.csv", tmp)
        rows = load_month(os.environ["WAREHOUSE_PATH"], Path(csv_path), date.fromisoformat(f"{month}-01"))
    return dg.MaterializeResult(metadata={"rows": rows})
