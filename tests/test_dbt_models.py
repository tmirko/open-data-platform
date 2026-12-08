import json
from datetime import date
from pathlib import Path

import duckdb
import pytest
from dbt.cli.main import dbtRunner

from open_data_platform.defs.speed_tests import load_month
from test_speed_tests import write_csv

DBT_PROJECT = Path(__file__).parents[1] / "dbt"


@pytest.fixture
def warehouse(tmp_path, monkeypatch):
    path = str(tmp_path / "warehouse.duckdb")
    monkeypatch.setenv("WAREHOUSE_PATH", path)
    return path


def dbt_build(tmp_path, month):
    args = ["build", "--project-dir", DBT_PROJECT, "--profiles-dir", DBT_PROJECT, "--vars", json.dumps({"month": month})]
    result = dbtRunner().invoke([str(a) for a in args] + ["--target-path", str(tmp_path / "target"), "--log-path", str(tmp_path / "logs")])
    assert result.success, result.exception


def fact(warehouse, columns):
    with duckdb.connect(warehouse) as con:  # dbt-duckdb keeps an in-process read-write connection open
        return con.sql(f"select {columns} from fct_speed_tests order by open_test_uuid").fetchall()


def test_fact_keeps_only_austrian_plausible_mobile_tests_of_mapped_network_operators(tmp_path, warehouse):
    csv = write_csv(
        tmp_path / "2026-10.csv",
        "P1,A1-5G,2026-10-01 00:00:24,5G,90001,AT,500000,50000,12.5,232-01,8447,false,Android",
        "P2,spusu-4G,2026-10-31 23:59:56,4G,30101,AT,20500,5000,30.0,,51265,false,iOS",
        "P3,abroad,2026-10-02 00:00:00,5G,,DE,1,1,1.0,,8447,false,",
        "P4,implausible,2026-10-02 00:00:00,5G,90001,AT,1,1,1.0,,8447,true,",
        "P5,fixed,2026-10-02 00:00:00,LAN,90001,AT,1,1,1.0,,8447,false,",
        "P6,unknown-generation,2026-10-02 00:00:00,MOBILE,90001,AT,1,1,1.0,,8447,false,",
        "P7,vpn,2026-10-02 00:00:00,5G,90001,AT,1,1,1.0,,13335,false,",
        "P8,demo-sim,2026-10-02 00:00:00,5G,90001,AT,1,1,1.0,232-09,8447,false,Android",
    )
    load_month(warehouse, csv, date(2026, 10, 1))

    dbt_build(tmp_path, "2026-10")

    assert fact(warehouse, "open_test_uuid, month, asn, state_key, download_mbit, upload_mbit, ping_ms") == [
        ("A1-5G", date(2026, 10, 1), 8447, 9, 500.0, 50.0, 12.5),
        ("spusu-4G", date(2026, 10, 1), 51265, 3, 20.5, 5.0, 30.0),
    ]


def test_rebuilding_a_month_replaces_only_that_month(tmp_path, warehouse):
    sept = write_csv(tmp_path / "2026-09.csv", "P9,sept,2026-09-15 10:00:00,4G,30101,AT,1,1,1.0,,8412,false,")
    oct_first = write_csv(
        tmp_path / "2026-10a.csv",
        "P1,oct-1,2026-10-01 00:00:00,5G,90001,AT,1,1,1.0,,8447,false,",
        "P2,oct-2,2026-10-02 00:00:00,5G,90001,AT,1,1,1.0,,8447,false,",
    )
    oct_republished = write_csv(tmp_path / "2026-10b.csv", "P1,oct-1,2026-10-01 00:00:00,5G,90001,AT,1,1,1.0,,8447,false,")
    load_month(warehouse, sept, date(2026, 9, 1))
    load_month(warehouse, oct_first, date(2026, 10, 1))
    dbt_build(tmp_path, "2026-09")
    dbt_build(tmp_path, "2026-10")
    dbt_build(tmp_path, "2026-10")
    assert fact(warehouse, "open_test_uuid") == [("oct-1",), ("oct-2",), ("sept",)]

    load_month(warehouse, oct_republished, date(2026, 10, 1))
    dbt_build(tmp_path, "2026-10")

    assert fact(warehouse, "open_test_uuid") == [("oct-1",), ("sept",)]
