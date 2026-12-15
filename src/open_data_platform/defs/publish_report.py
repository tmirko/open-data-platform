import base64
import os
import subprocess
from pathlib import Path

import dagster as dg

PUBLISH = Path(__file__).parents[3] / "report" / "publish.sh"
PAGES_REMOTE = "https://github.com/tmirko/open-data-platform.git"


@dg.asset(deps=["report_data"], tags={"automation": "manual"})
def publish_report() -> None:
    """The report built on the latest export, force-pushed to gh-pages, which GitHub Pages serves (root).

    Materialized by hand (ADR-0003). Needs GITHUB_TOKEN: a fine-grained token with Contents read/write on this repo.
    """
    # Compose passes an empty value when .env has none.
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise dg.Failure("Set GITHUB_TOKEN in .env, then restart the stack (pixi run up).")
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    env = {
        **os.environ,
        # The token goes in a header from the environment, never in the remote URL, argv or logs.
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
        "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {basic}",
        **{f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "Dagster"), ("EMAIL", "dagster@localhost"))},
    }
    subprocess.run([PUBLISH, os.environ["REPORT_DATA_PATH"], PAGES_REMOTE], env=env, check=True)
