"""Publishing: the report built on an export and pushed to a local bare remote's gh-pages branch."""

import os
import subprocess
from pathlib import Path

import duckdb
import pytest

from open_data_platform.defs.publish_report import publish

ENV = {**os.environ, **{f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "Test"), ("EMAIL", "test@example.com"))}}


def bare_remote(tmp_path: Path) -> str:
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", remote], check=True)
    return str(remote)


def published_files(remote: str) -> list[str]:
    files = subprocess.run(["git", "--git-dir", remote, "ls-tree", "-r", "--name-only", "gh-pages"], capture_output=True, text=True)
    return files.stdout.splitlines()


def test_publish_pushes_the_built_report_to_gh_pages(tmp_path):
    data = tmp_path / "report_data.parquet"
    duckdb.sql(
        f"""copy (select '2026-11-01'::date as month, 'A1' as network_operator, 7 as state_key, 'Tyrol' as federal_state,
        500.0 as download_mbit, 50.0 as upload_mbit, 20.0 as ping_ms) to '{data}' (format parquet)"""
    )
    remote = bare_remote(tmp_path)

    publish(data, remote, ENV)

    files = published_files(remote)
    assert "index.html" in files
    # Without it, GitHub Pages' Jekyll drops the _app directory holding the report's code.
    assert ".nojekyll" in files
    assert any(f.startswith("_app/") for f in files)


def test_publish_without_an_export_fails_and_pushes_nothing(tmp_path):
    remote = bare_remote(tmp_path)

    with pytest.raises(FileNotFoundError, match="export"):
        publish(tmp_path / "missing.parquet", remote, ENV)

    assert published_files(remote) == []
