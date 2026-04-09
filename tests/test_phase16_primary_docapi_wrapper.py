from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from docapi_runtime_bridge import phase1_fixture_root
from scripts.docapi import resolve_docapi_cli_origin


REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = phase1_fixture_root()
CONTROLLER_DIR = FIXTURE_ROOT / "back" / "src" / "main" / "java" / "jp" / "co" / "fminc" / "socia" / "aplAprList"


def test_repo_root_docapi_wrapper_prefers_promoted_primary_cli() -> None:
    origin = resolve_docapi_cli_origin()

    assert origin == REPO_ROOT / "scripts" / "docapi_cli.py"
    assert origin.exists()


def test_repo_root_docapi_wrapper_runs_snapshot_flow(tmp_path: Path) -> None:
    env = dict(os.environ)
    env["DOCAPI_HOME"] = str(tmp_path / ".docapi-home")
    env["USERPROFILE"] = str(tmp_path / ".user-home")
    env["HOME"] = str(tmp_path / ".user-home")

    result = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "docapi.py"),
            "run",
            "--path",
            str(CONTROLLER_DIR),
            "--pick",
            "1",
            "--yes",
            "--non-interactive",
            "--output-dir",
            str(tmp_path / "output"),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )

    assert result.returncode == 0, result.stderr

    output_root = tmp_path / "output"
    run_dirs = sorted(path for path in output_root.iterdir() if path.is_dir())
    assert len(run_dirs) == 1

    run_dir = run_dirs[0]
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    published_workbooks = sorted(path for path in output_root.iterdir() if path.is_file() and path.suffix == ".xlsx")

    assert manifest["selected_api"]["path"] == "/api/aplAprList/show"
    assert (run_dir / "api_spec.xlsx").exists()
    assert (run_dir / "workbook_validation.json").exists()
    assert len(published_workbooks) == 1
    assert "Run completed." in result.stdout
