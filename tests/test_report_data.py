from datetime import date

import duckdb
import pytest

from open_data_platform.defs.report_data import export_report_data


def warehouse_with(path, *facts):
    """A warehouse holding the dimension seeds and the given fct_speed_tests rows."""
    with duckdb.connect(str(path)) as con:
        con.execute("create table dim_networks as from (values (8447, 'A1'), (8412, 'Magenta'), (25255, 'Drei'), (51265, 'Drei')) t(asn, network_operator)")
        con.execute("create table dim_federal_states as from (values (7, 'Tyrol'), (9, 'Vienna')) t(state_key, federal_state)")
        con.execute(
            "create table fct_speed_tests (open_test_uuid varchar, month date, cat_technology varchar, asn integer, state_key integer,"
            " download_mbit double, upload_mbit double, ping_ms double, exceeds_burst_cap boolean)"
        )
        con.executemany("insert into fct_speed_tests values (?, ?, ?, ?, ?, ?, ?, ?, ?)", facts)
    return str(path)


def exported(path):
    return duckdb.sql(f"from read_parquet('{path}') order by download_mbit").fetchall()


def test_export_contains_exactly_the_counted_5g_tests(tmp_path):
    warehouse = warehouse_with(
        tmp_path / "warehouse.duckdb",
        ("O1", date(2026, 10, 1), "5G", 8447, 7, 500.0, 50.0, 12.5, False),
        ("O2", date(2026, 11, 1), "5G", 51265, 9, 300.0, 30.0, 20.0, False),
        ("O3", date(2026, 11, 1), "4G", 8412, 9, 100.0, 10.0, 30.0, False),
        ("O4", date(2026, 11, 1), "5G", 8412, 9, 900.0, 90.0, 5.0, True),
    )
    out = tmp_path / "report_data.parquet"

    rows = export_report_data(warehouse, out)

    assert rows == 2
    assert exported(out) == [
        (date(2026, 11, 1), "Drei", 9, "Vienna", 300.0, 30.0, 20.0),
        (date(2026, 10, 1), "A1", 7, "Tyrol", 500.0, 50.0, 12.5),
    ]
    assert [c[0] for c in duckdb.sql(f"describe from read_parquet('{out}')").fetchall()] == [
        "month", "network_operator", "state_key", "federal_state", "download_mbit", "upload_mbit", "ping_ms",
    ]


def test_failed_export_keeps_existing_file(tmp_path):
    good = warehouse_with(tmp_path / "good.duckdb", ("O1", date(2026, 10, 1), "5G", 8447, 7, 500.0, 50.0, 12.5, False))
    out = tmp_path / "report_data.parquet"
    export_report_data(good, out)
    before = out.read_bytes()
    broken = warehouse_with(tmp_path / "broken.duckdb", ("O2", date(2026, 11, 1), "5G", 8447, 7, 1.0, 1.0, 1.0, False))
    with duckdb.connect(broken) as con:  # fails mid-query, after the output is opened
        con.execute("alter table fct_speed_tests rename to fct_rows")
        con.execute("create view fct_speed_tests as select * replace (error('boom') as download_mbit) from fct_rows")

    with pytest.raises(duckdb.Error):
        export_report_data(broken, out)

    assert out.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir() if p.name.startswith("report_data")] == ["report_data.parquet"]
