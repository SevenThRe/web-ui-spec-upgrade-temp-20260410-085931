from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "phase1"
BACK_ROOT = FIXTURE_ROOT / "back" / "src" / "main" / "java"
CONTROLLER_DIR = BACK_ROOT / "jp" / "co" / "fminc" / "socia" / "aplAprList"


def _run_docapi(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(**__import__("os").environ)
    env["DOCAPI_HOME"] = str(PACKAGE_ROOT / "tests" / ".tmp-docapi-home")
    env["USERPROFILE"] = str(PACKAGE_ROOT / "tests" / ".tmp-user-home")
    env["HOME"] = str(PACKAGE_ROOT / "tests" / ".tmp-user-home")
    return subprocess.run(
        [sys.executable, "-m", "scripts.docapi_cli", *args],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def _make_run(tmp_path: Path) -> Path:
    result = _run_docapi(
        "generate",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--output-dir",
        str(tmp_path),
    )
    assert result.returncode == 0, result.stderr
    return next(path for path in tmp_path.iterdir() if path.is_dir())


def test_docapi_approve_writes_dual_gate_artifacts(tmp_path: Path) -> None:
    run_dir = _make_run(tmp_path)

    result = _run_docapi("approve", "--run-dir", str(run_dir))
    assert result.returncode == 0, result.stderr

    trust_path = run_dir / "approval_trust.json"
    quality_path = run_dir / "approval_quality.json"
    aggregate_path = run_dir / "approval_gate.json"
    manifest_path = run_dir / "manifest.json"

    assert trust_path.exists()
    assert quality_path.exists()
    assert aggregate_path.exists()

    trust_report = json.loads(trust_path.read_text(encoding="utf-8"))
    quality_report = json.loads(quality_path.read_text(encoding="utf-8"))
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert trust_report["stage"] == "approval"
    assert trust_report["axis"] == "trust"
    assert quality_report["stage"] == "approval"
    assert quality_report["axis"] == "quality"
    assert aggregate["stage"] == "approval"
    assert manifest["artifacts"]["approval_trust"] == "approval_trust.json"
    assert manifest["artifacts"]["approval_quality"] == "approval_quality.json"
    assert manifest["artifacts"]["approval_gate"] == "approval_gate.json"


def test_docapi_postcheck_writes_snapshot_and_dual_gate_artifacts(tmp_path: Path) -> None:
    run_dir = _make_run(tmp_path)

    result = _run_docapi("postcheck", "--run-dir", str(run_dir))
    assert result.returncode == 0, result.stderr

    snapshot_path = run_dir / "postcheck_snapshot.json"
    trust_path = run_dir / "postcheck_trust.json"
    quality_path = run_dir / "postcheck_quality.json"
    aggregate_path = run_dir / "postcheck_gate.json"
    manifest_path = run_dir / "manifest.json"

    assert snapshot_path.exists()
    assert trust_path.exists()
    assert quality_path.exists()
    assert aggregate_path.exists()

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    trust_report = json.loads(trust_path.read_text(encoding="utf-8"))
    quality_report = json.loads(quality_path.read_text(encoding="utf-8"))
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert "cover" in snapshot
    assert "sequence" in snapshot
    assert trust_report["stage"] == "postcheck"
    assert trust_report["axis"] == "trust"
    assert quality_report["stage"] == "postcheck"
    assert quality_report["axis"] == "quality"
    assert aggregate["stage"] == "postcheck"
    assert manifest["artifacts"]["postcheck_snapshot"] == "postcheck_snapshot.json"
    assert manifest["artifacts"]["postcheck_trust"] == "postcheck_trust.json"
    assert manifest["artifacts"]["postcheck_quality"] == "postcheck_quality.json"
    assert manifest["artifacts"]["postcheck_gate"] == "postcheck_gate.json"


def test_docapi_generate_with_ai_gate_report_emits_gate_artifacts(tmp_path: Path) -> None:
    result = _run_docapi(
        "generate",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--ai-gate",
        "report",
        "--output-dir",
        str(tmp_path),
    )
    assert result.returncode == 0, result.stderr

    run_dir = next(path for path in tmp_path.iterdir() if path.is_dir())
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

    assert (run_dir / "approval_trust.json").exists()
    assert (run_dir / "approval_quality.json").exists()
    assert (run_dir / "approval_gate.json").exists()
    assert (run_dir / "postcheck_snapshot.json").exists()
    assert (run_dir / "postcheck_trust.json").exists()
    assert (run_dir / "postcheck_quality.json").exists()
    assert (run_dir / "postcheck_gate.json").exists()
    assert manifest["artifacts"]["approval_gate"] == "approval_gate.json"
    assert manifest["artifacts"]["postcheck_gate"] == "postcheck_gate.json"
