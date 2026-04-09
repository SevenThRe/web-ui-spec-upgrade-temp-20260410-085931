from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = REPO_ROOT / "tests" / "fixtures" / "phase1"
CONTROLLER_DIR = FIXTURE_ROOT / "back" / "src" / "main" / "java" / "jp" / "co" / "fminc" / "socia" / "aplAprList"


def _cli_command() -> list[str]:
    return [sys.executable, "-m", "scripts.docapi_cli"]


def _run_docapi(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["DOCAPI_HOME"] = str(tmp_path / ".docapi-home")
    env["USERPROFILE"] = str(tmp_path / ".user-home")
    env["HOME"] = str(tmp_path / ".user-home")
    return subprocess.run(
        [*_cli_command(), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_docapi_batch_operator_surface_round_trip(tmp_path: Path) -> None:
    output_root = tmp_path / "output"
    plan_path = output_root / "batch-plan.json"
    control_plane_path = output_root / "batch-control-plane.json"
    state_path = output_root / "batch-execution-state.json"

    plan_result = _run_docapi(
        tmp_path,
        "batch-plan",
        "--target",
        f"path:{CONTROLLER_DIR}",
        "--default-pick",
        "1",
        "--output-dir",
        str(output_root),
        "--output-json",
        str(plan_path),
        "--json",
    )
    assert plan_result.returncode == 0, plan_result.stderr
    plan_payload = json.loads(plan_result.stdout)
    assert plan_payload["targets"][0]["command_parts"][:3] == ["python", "scripts/docapi.py", "generate"]
    assert plan_path.exists()

    execute_result = _run_docapi(
        tmp_path,
        "batch-execute",
        str(plan_path),
        "--json",
    )
    assert execute_result.returncode == 0, execute_result.stderr
    execute_payload = json.loads(execute_result.stdout)
    assert execute_payload["status"] in {"completed", "review"}
    assert state_path.exists()

    gate_result = _run_docapi(
        tmp_path,
        "gate",
        "--latest",
        "--output-dir",
        str(output_root),
        "--provider",
        "none",
        "--json",
    )
    assert gate_result.returncode == 0, gate_result.stderr
    gate_payload = json.loads(gate_result.stdout)
    assert gate_payload["status"] == "review"

    status_result = _run_docapi(
        tmp_path,
        "batch-status",
        str(plan_path),
        "--execution-state",
        str(state_path),
        "--output-json",
        str(control_plane_path),
        "--json",
    )
    assert status_result.returncode == 0, status_result.stderr
    status_payload = json.loads(status_result.stdout)
    assert status_payload["batch_status"] == "review"
    assert status_payload["targets"][0]["stages"]["approval_gate"]["status"] == "review"
    assert control_plane_path.exists()

    route_result = _run_docapi(
        tmp_path,
        "batch-route",
        str(control_plane_path),
        "--json",
    )
    assert route_result.returncode == 0, route_result.stderr
    route_payload = json.loads(route_result.stdout)
    assert "reviewer" in route_payload["owner_queues"]
    assert len(route_payload["owner_queues"]["reviewer"]) == 1

    summary_result = _run_docapi(
        tmp_path,
        "batch-summary",
        str(output_root),
        "--execution-state",
        str(state_path),
        "--json",
    )
    assert summary_result.returncode == 0, summary_result.stderr
    summary_payload = json.loads(summary_result.stdout)
    assert summary_payload["counts"]["review"] == 1
    assert summary_payload["runs"][0]["api_path"] == "/api/aplAprList/show"
