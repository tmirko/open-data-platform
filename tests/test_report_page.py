"""Seam B: the report built against a fixture export, served statically and driven in a headless browser."""

import functools
import http.server
import os
import subprocess
import threading
from pathlib import Path

import duckdb
import pytest
from playwright.sync_api import Page, expect

REPORT = Path(__file__).parents[1] / "report"

# Tyrol's A1 medians: October 100, November 500, both months together 450.
FIXTURE = """
select month::date as month, network_operator, state_key, federal_state, download_mbit, upload_mbit, ping_ms
from (values
    ('2026-10-01', 'A1', 7, 'Tyrol', 100.0, 10.0, 30.0),
    ('2026-11-01', 'A1', 7, 'Tyrol', 400.0, 40.0, 20.0),
    ('2026-11-01', 'A1', 7, 'Tyrol', 500.0, 50.0, 15.0),
    ('2026-11-01', 'A1', 7, 'Tyrol', 600.0, 60.0, 10.0),
    ('2026-11-01', 'Drei', 9, 'Vienna', 250.0, 25.0, 18.0)
) t(month, network_operator, state_key, federal_state, download_mbit, upload_mbit, ping_ms)
"""


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    # Chromium's libgbm and libasound come from the pixi env rather than system packages.
    return {**browser_type_launch_args, "env": {**os.environ, "LD_LIBRARY_PATH": f"{os.environ['CONDA_PREFIX']}/lib"}}


@pytest.fixture(scope="session")
def report_url(tmp_path_factory):
    data = tmp_path_factory.mktemp("export") / "report_data.parquet"
    duckdb.sql(f"copy ({FIXTURE}) to '{data}' (format parquet)")
    env = {**os.environ, "EVIDENCE_VAR__report_data": str(data)}
    for script in ("sources", "build"):
        subprocess.run(["npm", "run", script], cwd=REPORT, env=env, check=True, capture_output=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=REPORT / "build")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


def test_page_shows_the_latest_month_by_default(page: Page, report_url):
    page.goto(report_url)

    expect(page.get_by_role("heading", name="November 2026")).to_be_visible()
    tyrol_a1 = page.get_by_role("row").filter(has_text="Tyrol").filter(has_text="A1")
    expect(tyrol_a1).to_contain_text("500.0")
    expect(page.get_by_role("row").filter(has_text="Vienna").filter(has_text="Drei")).to_contain_text("250.0")


def test_page_carries_the_attribution_footer(page: Page, report_url):
    page.goto(report_url)

    footer = page.locator("footer")
    expect(footer).to_contain_text("RTR-Netztest")
    expect(footer).to_contain_text("Statistik Austria")
    expect(footer).to_contain_text("CC BY 4.0")
    expect(footer).to_contain_text("October 2026 – November 2026")
