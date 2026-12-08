import dagster as dg
import pytest

from open_data_platform.definitions import defs

RAW = dg.AssetKey(["raw", "speed_tests"])
STAGING = dg.AssetKey("stg_netztest__speed_tests")
FACT = dg.AssetKey("fct_speed_tests")
NETWORKS = dg.AssetKey("dim_networks")
STATES = dg.AssetKey("dim_federal_states")


@pytest.fixture(scope="module")
def asset_graph():
    # Dev mode makes the dbt component parse the project instead of expecting build-time state.
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DAGSTER_IS_DEV_CLI", "1")
        mp.setenv("WAREHOUSE_PATH", "unused.duckdb")
        return defs().resolve_asset_graph()


def test_lineage_runs_raw_through_staging_to_fact_with_both_dimensions(asset_graph):
    assert RAW in asset_graph.get(STAGING).parent_keys
    assert {STAGING, NETWORKS, STATES} <= asset_graph.get(FACT).parent_keys


def test_only_the_fact_is_monthly(asset_graph):
    monthly = asset_graph.get(RAW).partitions_def
    assert asset_graph.get(FACT).partitions_def == monthly
    for key in (STAGING, NETWORKS, STATES):
        assert asset_graph.get(key).partitions_def is None
