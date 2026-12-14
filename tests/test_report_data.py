from datetime import date

import duckdb
import pytest

from open_data_platform.defs.report_data import export_report_data


def warehouse_with(path, *facts):
    """A warehouse whose report interface view holds the given (month, network_operator, state_key, federal_state, download, upload, ping) rows."""
    with duckdb.connect(str(path)) as con:
        con.execute(
            "create table ifc_report__5g_tests (month date, network_operator varchar, state_key integer, federal_state varchar,"
            " download_mbit double, upload_mbit double, ping_ms double)"
        )
        con.executemany("insert into ifc_report__5g_tests values (?, ?, ?, ?, ?, ?, ?)", facts)
    return str(path)


def exported(path):
    return duckdb.sql(f"from read_parquet('{path}') order by download_mbit").fetchall()


def test_export_contains_every_row_of_the_report_interface(tmp_path):
    warehouse = warehouse_with(
        tmp_path / "warehouse.duckdb",
        (date(2026, 10, 1), "A1", 7, "Tyrol", 500.0, 50.0, 12.5),
        (date(2026, 11, 1), "Drei", 9, "Vienna", 300.0, 30.0, 20.0),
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
    good = warehouse_with(tmp_path / "good.duckdb", (date(2026, 10, 1), "A1", 7, "Tyrol", 500.0, 50.0, 12.5))
    out = tmp_path / "report_data.parquet"
    export_report_data(good, out)
    before = out.read_bytes()
    broken = warehouse_with(tmp_path / "broken.duckdb", (date(2026, 11, 1), "A1", 7, "Tyrol", 1.0, 1.0, 1.0))
    with duckdb.connect(broken) as con:  # fails mid-query, after the output is opened
        con.execute("alter table ifc_report__5g_tests rename to ifc_rows")
        con.execute("create view ifc_report__5g_tests as select * replace (error('boom') as download_mbit) from ifc_rows")

    with pytest.raises(duckdb.Error):
        export_report_data(broken, out)

    assert out.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir() if p.name.startswith("report_data")] == ["report_data.parquet"]
