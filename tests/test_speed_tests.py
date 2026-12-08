from datetime import date, datetime

import duckdb
import pytest

from open_data_platform.defs.speed_tests import load_month, speed_tests

HEADER = "open_uuid,open_test_uuid,time_utc,cat_technology,gkz,country_location,download_kbit,upload_kbit,ping_ms,sim_mcc_mnc,asn,implausible,platform\n"


def write_csv(path, *rows):
    path.write_text(HEADER + "".join(row + "\n" for row in rows))
    return path


def month_counts(warehouse):
    with duckdb.connect(warehouse, read_only=True) as con:
        return dict(con.sql("select strftime(time_utc, '%Y-%m'), count(*) from raw.speed_tests group by 1").fetchall())


def test_load_month_loads_every_speed_test(tmp_path):
    warehouse = str(tmp_path / "warehouse.duckdb")
    csv = write_csv(
        tmp_path / "2026-10.csv",
        "P1,O1,2026-10-01 00:00:24,5G,90001,AT,500000,50000,12.5,232-01,8447,false,Android",
        "P2,O2,2026-10-31 23:59:56,LAN,,,94648,38469,11.3,,8412,true,",
    )

    load_month(warehouse, csv, date(2026, 10, 1))

    with duckdb.connect(warehouse, read_only=True) as con:
        rows = con.sql("select * from raw.speed_tests order by open_test_uuid").fetchall()
    assert rows[0][0] == "O1"
    assert rows[0][2:] == ("5G", 90001, "AT", 500000, 50000, 12.5, "232-01", 8447, False)
    assert rows[1][3] is None and rows[1][-1] is True
    assert len(rows) == 2


def test_rerun_replaces_only_that_month(tmp_path):
    warehouse = str(tmp_path / "warehouse.duckdb")
    sept = write_csv(tmp_path / "2026-09.csv", "P9,O9,2026-09-15 10:00:00,4G,30101,AT,1,1,1.0,,8412,false,")
    oct_first = write_csv(
        tmp_path / "2026-10a.csv",
        "P1,O1,2026-10-01 00:00:00,5G,,,1,1,1.0,,8447,false,",
        "P2,O2,2026-10-02 00:00:00,5G,,,1,1,1.0,,8447,false,",
    )
    oct_republished = write_csv(tmp_path / "2026-10b.csv", "P1,O1,2026-10-01 00:00:00,5G,,,1,1,1.0,,8447,false,")

    load_month(warehouse, sept, date(2026, 9, 1))
    load_month(warehouse, oct_first, date(2026, 10, 1))
    load_month(warehouse, oct_first, date(2026, 10, 1))
    assert month_counts(warehouse) == {"2026-09": 1, "2026-10": 2}

    load_month(warehouse, oct_republished, date(2026, 10, 1))
    assert month_counts(warehouse) == {"2026-09": 1, "2026-10": 1}


def test_failed_load_keeps_previous_rows(tmp_path):
    warehouse = str(tmp_path / "warehouse.duckdb")
    good = write_csv(tmp_path / "good.csv", "P1,O1,2026-10-01 00:00:00,5G,,,1,1,1.0,,8447,false,")
    broken = write_csv(tmp_path / "broken.csv", "P2,O2,2026-10-02 00:00:00,5G,,,not-a-number,1,1.0,,8447,false,")
    load_month(warehouse, good, date(2026, 10, 1))

    with pytest.raises(duckdb.Error):
        load_month(warehouse, broken, date(2026, 10, 1))

    assert month_counts(warehouse) == {"2026-10": 1}


def test_partitions_are_complete_months_from_2024_01():
    keys = speed_tests.partitions_def.get_partition_keys(current_time=datetime(2026, 12, 8, 19, 0))

    assert keys[0] == "2024-01"
    assert keys[-1] == "2026-11"
    assert len(keys) == 35
