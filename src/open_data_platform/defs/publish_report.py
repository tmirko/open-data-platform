import base64
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import dagster as dg

REPORT = Path(__file__).parents[3] / "report"
PAGES_REMOTE = "https://github.com/tmirko/open-data-platform.git"


def publish(data: Path, remote: str, env: dict[str, str]) -> None:
    """Build the report on an export and force-push the build to the remote's gh-pages branch."""
    if not data.is_file():
        raise FileNotFoundError(f"No report data export at {data}; materialize report_data first.")
    env = {**env, "EVIDENCE_VAR__report_data": str(data.resolve())}
    build = REPORT / "build"
    # Evidence copies its output over build/ without clearing it, so stale files would be published too.
    shutil.rmtree(build, ignore_errors=True)
    for script in ("sources", "build"):
        subprocess.run(["npm", "run", script], cwd=REPORT, env=env, check=True)
    # Without it, GitHub Pages' Jekyll drops the _app directory holding the report's code.
    (build / ".nojekyll").touch()

    # gh-pages holds only the latest build: a parentless commit made in a throwaway repo.
    with tempfile.TemporaryDirectory() as git_dir:
        git = ["git", "--git-dir", git_dir]

        def output(*args: str) -> str:
            return subprocess.run([*git, *args], env=env, check=True, capture_output=True, text=True).stdout.strip()

        output("init", "--bare")
        output("--work-tree", str(build), "add", "-A", "-f")
        commit = output("commit-tree", output("write-tree"), "-m", "Publish report")
        subprocess.run([*git, "push", "-q", "-f", remote, f"{commit}:refs/heads/gh-pages"], env=env, check=True)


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
    publish(Path(os.environ["REPORT_DATA_PATH"]), PAGES_REMOTE, env)
