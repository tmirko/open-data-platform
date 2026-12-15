"""Seam B: the report built against a fixture export, served statically and driven in a headless browser."""

import functools
import http.server
import os
import subprocess
import threading
from pathlib import Path
from urllib.parse import urljoin

import duckdb
import pytest
from playwright.sync_api import Page, expect

REPORT = Path(__file__).parents[1] / "report"

FIXTURE = """
select month::date as month, network_operator, state_key, federal_state, download_mbit, download_mbit / 10 as upload_mbit, 20.0 as ping_ms
from (
    -- Tyrol's A1 medians: October 100, November 500, both months together 450 (not 300, the average of monthly medians).
    values
        ('2026-10-01', 'A1', 7, 'Tyrol', 100.0),
        ('2026-11-01', 'A1', 7, 'Tyrol', 400.0),
        ('2026-11-01', 'A1', 7, 'Tyrol', 500.0),
        ('2026-11-01', 'A1', 7, 'Tyrol', 600.0),
        -- One Vorarlberg Drei test in each of these months, so each preset counts a different number of them.
        ('2025-01-01', 'Drei', 8, 'Vorarlberg', 250.0),
        ('2025-11-01', 'Drei', 8, 'Vorarlberg', 250.0),
        ('2025-12-01', 'Drei', 8, 'Vorarlberg', 250.0),
        ('2026-01-01', 'Drei', 8, 'Vorarlberg', 250.0),
        ('2026-02-01', 'Drei', 8, 'Vorarlberg', 250.0),
        ('2026-10-01', 'Drei', 8, 'Vorarlberg', 250.0),
        ('2026-11-01', 'Drei', 8, 'Vorarlberg', 250.0)
    union all
    -- 60 Salzburg Magenta tests in each of October and November: low-count per month, not over both.
    select m, 'Magenta', 5, 'Salzburg', 300.0 from (values ('2026-10-01'), ('2026-11-01')) t(m), range(60)
    union all
    -- Map cells: test_count tests at one download speed each.
    select month, network_operator, state_key, federal_state, download_mbit
    from (
        values
            -- Vienna: A1 fastest in October, Drei in November (by 100 Mbit/s over A1).
            ('2026-10-01', 'A1', 9, 'Vienna', 100, 500.0),
            ('2026-10-01', 'Magenta', 9, 'Vienna', 100, 200.0),
            ('2026-10-01', 'Drei', 9, 'Vienna', 100, 400.0),
            ('2026-11-01', 'A1', 9, 'Vienna', 100, 300.0),
            ('2026-11-01', 'Magenta', 9, 'Vienna', 100, 200.0),
            ('2026-11-01', 'Drei', 9, 'Vienna', 100, 400.0),
            -- Carinthia: Magenta has the highest median but only 99 tests.
            ('2026-11-01', 'A1', 2, 'Carinthia', 100, 300.0),
            ('2026-11-01', 'Magenta', 2, 'Carinthia', 99, 500.0),
            ('2026-11-01', 'Drei', 2, 'Carinthia', 100, 100.0),
            -- Styria: A1 and Magenta tie exactly at the top.
            ('2026-11-01', 'A1', 6, 'Styria', 100, 300.0),
            ('2026-11-01', 'Magenta', 6, 'Styria', 100, 300.0),
            ('2026-11-01', 'Drei', 6, 'Styria', 100, 100.0)
    ) c(month, network_operator, state_key, federal_state, test_count, download_mbit), range(100) r(i)
    where i < test_count
) t(month, network_operator, state_key, federal_state, download_mbit)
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
    # Served under the configured basePath, as on GitHub Pages.
    root = tmp_path_factory.mktemp("site")
    (root / "open-data-platform").symlink_to(REPORT / "build")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/open-data-platform/"
    server.shutdown()


def row(page: Page, state: str, operator: str):
    return page.get_by_role("row").filter(has_text=state).filter(has_text=operator)


def open_report(page: Page, report_url: str):
    # Fail fast: every step should settle within a few seconds.
    page.set_default_timeout(5000)
    # Dropdowns ignore clicks until the page has hydrated.
    page.goto(report_url, wait_until="networkidle")


def search(page: Page, dropdown: str, text: str):
    # Dropdowns render only their first five options until searched.
    page.get_by_role("combobox", name=dropdown).click()
    page.get_by_placeholder(dropdown).fill(text)


def choose(page: Page, dropdown: str, option: str):
    search(page, dropdown, option)
    # A closed dropdown's options can linger, so look only in this dropdown's list.
    options = page.locator("[data-cmdk-root]").filter(has=page.get_by_placeholder(dropdown))
    options.get_by_role("option", name=option, exact=True).click()


def test_page_shows_the_latest_month_by_default(page: Page, report_url):
    open_report(page, report_url)

    expect(page.get_by_role("heading", name="November 2026", exact=True)).to_be_visible()
    expect(row(page, "Tyrol", "A1")).to_contain_text("500.0")
    expect(row(page, "Vorarlberg", "Drei").get_by_role("cell").nth(5)).to_have_text("1")


@pytest.mark.parametrize(
    ("preset", "heading", "vorarlberg_tests"),
    [
        ("Latest month", "November 2026", "1"),
        ("Last 12 months", "December 2025 – November 2026", "5"),
        ("2025", "January 2025 – December 2025", "3"),
        ("2026 (Jan–Nov)", "January 2026 – November 2026", "4"),
        ("All time", "January 2025 – November 2026", "7"),
    ],
)
def test_preset_selects_its_months(page: Page, report_url, preset, heading, vorarlberg_tests):
    open_report(page, report_url)

    choose(page, "Reporting range", preset)

    expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
    expect(row(page, "Vorarlberg", "Drei").get_by_role("cell").nth(5)).to_have_text(vorarlberg_tests)


def test_custom_range_offers_only_whole_months(page: Page, report_url):
    open_report(page, report_url)

    choose(page, "Reporting range", "Custom range")
    page.get_by_role("combobox", name="From").click()

    # The data's months in order (only the first five render until searched), never days.
    expect(page.get_by_role("option")).to_have_text(
        ["January 2025", "November 2025", "December 2025", "January 2026", "February 2026"]
    )


def test_multi_month_median_is_over_all_its_tests(page: Page, report_url):
    open_report(page, report_url)

    choose(page, "Reporting range", "Custom range")
    choose(page, "From", "October 2026")
    choose(page, "To", "November 2026")

    expect(page.get_by_role("heading", name="October 2026 – November 2026", exact=True)).to_be_visible()
    expect(row(page, "Tyrol", "A1").get_by_role("cell").nth(2)).to_have_text("450.0")


def test_custom_range_can_be_a_single_earlier_month(page: Page, report_url):
    open_report(page, report_url)

    choose(page, "Reporting range", "Custom range")
    choose(page, "From", "October 2026")
    choose(page, "To", "October 2026")

    expect(page.get_by_role("heading", name="October 2026", exact=True)).to_be_visible()
    expect(row(page, "Tyrol", "A1").get_by_role("cell").nth(2)).to_have_text("100.0")


def test_table_marks_low_count_cells_for_the_range(page: Page, report_url):
    open_report(page, report_url)

    expect(row(page, "Salzburg", "Magenta")).to_contain_text("Low count")

    choose(page, "Reporting range", "Custom range")
    choose(page, "From", "October 2026")

    expect(row(page, "Salzburg", "Magenta").get_by_role("cell").nth(5)).to_have_text("120")
    expect(row(page, "Salzburg", "Magenta")).not_to_contain_text("Low count")
    expect(row(page, "Tyrol", "A1")).to_contain_text("Low count")


def test_table_keeps_cells_without_tests_in_the_range_as_low_count(page: Page, report_url):
    open_report(page, report_url)

    choose(page, "Reporting range", "2025")

    expect(row(page, "Tyrol", "A1").get_by_role("cell").nth(5)).to_have_text("0")
    expect(row(page, "Tyrol", "A1")).to_contain_text("Low count")


A1, MAGENTA, DREI = "#DA291C", "#E20074", "#00A0D2"
UNDECIDED = "url(#undecided)"


def state(page: Page, name: str):
    return page.get_by_role("button", name=name, exact=True)


def test_map_shows_all_nine_federal_states(page: Page, report_url):
    open_report(page, report_url)

    for name in (
        "Burgenland", "Carinthia", "Lower Austria", "Upper Austria", "Salzburg",
        "Styria", "Tyrol", "Vorarlberg", "Vienna",
    ):
        expect(state(page, name)).to_be_visible()


def test_map_logo_is_legible_even_in_vienna(page: Page, report_url):
    open_report(page, report_url)

    logo = page.get_by_role("img", name="Drei logo in Vienna")
    expect(logo).to_be_visible()
    assert logo.bounding_box()["height"] >= 24
    assert page.request.get(urljoin(page.url, logo.get_attribute("href"))).ok


def test_map_shows_the_fastest_network_for_the_range(page: Page, report_url):
    open_report(page, report_url)

    expect(state(page, "Vienna")).to_have_attribute("fill", DREI)
    expect(page.get_by_role("img", name="Drei logo in Vienna")).to_be_visible()

    choose(page, "Reporting range", "Custom range")
    choose(page, "From", "October 2026")
    choose(page, "To", "October 2026")

    expect(state(page, "Vienna")).to_have_attribute("fill", A1)
    expect(page.get_by_role("img", name="A1 logo in Vienna")).to_be_visible()
    expect(page.get_by_role("img", name="Drei logo in Vienna")).to_have_count(0)


@pytest.mark.parametrize(
    "name",
    [pytest.param("Carinthia", id="one network operator low-count"), pytest.param("Styria", id="top medians tie")],
)
def test_map_leaves_a_state_undecided(page: Page, report_url, name):
    open_report(page, report_url)

    expect(state(page, name)).to_have_attribute("fill", UNDECIDED)
    expect(page.get_by_role("img", name=f"in {name}")).to_have_count(0)


def test_map_tooltip_shows_medians_test_counts_and_margin(page: Page, report_url):
    open_report(page, report_url)

    state(page, "Vienna").hover()

    tooltip = page.get_by_role("tooltip")
    expect(tooltip).to_contain_text("Vienna")
    expect(tooltip.get_by_role("row").filter(has_text="Drei")).to_contain_text("400.0")
    expect(tooltip.get_by_role("row").filter(has_text="A1")).to_contain_text("300.0")
    expect(tooltip.get_by_role("row").filter(has_text="Magenta")).to_contain_text("100")
    expect(tooltip).to_contain_text("Drei leads A1 by 100.0 Mbit/s")


def test_map_tooltip_explains_an_undecided_state(page: Page, report_url):
    open_report(page, report_url)

    state(page, "Carinthia").hover()

    expect(page.get_by_role("tooltip")).to_contain_text("Undecided")


def test_map_has_a_legend(page: Page, report_url):
    open_report(page, report_url)

    legend = page.get_by_role("list", name="Legend")
    expect(legend.get_by_role("listitem")).to_have_text(
        ["A1", "Magenta", "Drei", "Undecided: a network operator has fewer than 100 5G tests, or the top medians tie"]
    )


def test_page_carries_the_attribution_footer(page: Page, report_url):
    open_report(page, report_url)

    footer = page.locator("footer")
    expect(footer).to_contain_text("RTR-Netztest")
    expect(footer).to_contain_text("Statistik Austria")
    expect(footer).to_contain_text("CC BY 4.0")
    expect(footer).to_contain_text("January 2025 – November 2026")
