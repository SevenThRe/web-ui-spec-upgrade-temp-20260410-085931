from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from openpyxl import Workbook

from scripts.accepted_workbook_compare import build_report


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


def _write_workbook(path: Path, *, title: str, detail: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "表紙"
    ws["C8"] = title
    detail_ws = wb.create_sheet("処理詳細")
    detail_ws["A1"] = detail
    wb.save(path)
    wb.close()


def test_build_report_distinguishes_pass_review_and_fail(tmp_path: Path) -> None:
    baseline = tmp_path / "baseline.xlsx"
    same_candidate = tmp_path / "same.xlsx"
    drift_candidate = tmp_path / "drift.xlsx"
    fail_candidate = tmp_path / "fail.xlsx"

    _write_workbook(baseline, title="api/aplAprList/show", detail="申請一覧を取得する。")
    _write_workbook(same_candidate, title="api/aplAprList/show", detail="申請一覧を取得する。")
    _write_workbook(drift_candidate, title="api/aplAprList/show", detail="別の説明。")

    wb = Workbook()
    ws = wb.active
    ws.title = "表紙"
    ws["C8"] = "api/aplAprList/show"
    wb.save(fail_candidate)
    wb.close()

    pass_report = build_report(candidate_workbook=same_candidate, baselines=[baseline])
    review_report = build_report(candidate_workbook=drift_candidate, baselines=[baseline])
    fail_report = build_report(candidate_workbook=fail_candidate, baselines=[baseline])

    assert pass_report["status"] == "pass"
    assert review_report["status"] == "review"
    assert review_report["mismatch_count"] >= 1
    assert fail_report["status"] == "fail"
    assert fail_report["structural_issue_count"] >= 1


def test_docapi_gate_can_include_accepted_baseline_comparison(tmp_path: Path) -> None:
    output_root = tmp_path / "output"

    generate_result = _run_docapi(
        tmp_path,
        "run",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--output-dir",
        str(output_root),
        "--provider",
        "none",
    )
    assert generate_result.returncode == 0, generate_result.stderr

    published_workbook = next(path for path in output_root.iterdir() if path.is_file() and path.suffix == ".xlsx")
    gate_result = _run_docapi(
        tmp_path,
        "gate",
        "--latest",
        "--output-dir",
        str(output_root),
        "--provider",
        "none",
        "--accepted-baseline",
        str(published_workbook),
        "--json",
    )
    assert gate_result.returncode == 0, gate_result.stderr
    gate_payload = json.loads(gate_result.stdout)
    assert gate_payload["accepted_comparison"]["status"] == "pass"

    runs_result = _run_docapi(
        tmp_path,
        "runs",
        "--output-dir",
        str(output_root),
        "--json",
    )
    assert runs_result.returncode == 0, runs_result.stderr
    runs_payload = json.loads(runs_result.stdout)
    assert runs_payload["runs"][0]["accepted_comparison_status"] == "pass"


def test_accepted_compare_can_resolve_curated_family_baselines(tmp_path: Path) -> None:
    learning_root = tmp_path / "learning-root"
    run_dir = tmp_path / "run-1"
    run_dir.mkdir()
    workbook_path = run_dir / "api_spec.xlsx"
    _write_workbook(workbook_path, title="api/aplAprList/show", detail="申請一覧を取得する。")
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps({"selected_api": {"path": "/api/aplAprList/show", "id": "aplAprList/show"}}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    adopt_result = _run_docapi(
        tmp_path,
        "baseline-adopt",
        "--family-id",
        "/api/aplAprList/show",
        "--run-dir",
        str(run_dir),
        "--accepted-by",
        "reviewer-a",
        "--reason",
        "known good baseline",
        "--approved",
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert adopt_result.returncode == 0, adopt_result.stderr

    compare_result = _run_docapi(
        tmp_path,
        "accepted-compare",
        "--run-dir",
        str(run_dir),
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert compare_result.returncode == 0, compare_result.stderr
    compare_payload = json.loads(compare_result.stdout)
    assert compare_payload["status"] == "pass"
    assert compare_payload["resolution_mode"] == "family_registry"
    assert compare_payload["family_id"] == "/api/aplAprList/show"


def test_gate_and_compare_report_missing_when_no_curated_family_exists(tmp_path: Path) -> None:
    output_root = tmp_path / "output"

    generate_result = _run_docapi(
        tmp_path,
        "run",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--output-dir",
        str(output_root),
        "--provider",
        "none",
    )
    assert generate_result.returncode == 0, generate_result.stderr

    compare_result = _run_docapi(
        tmp_path,
        "accepted-compare",
        "--latest",
        "--output-dir",
        str(output_root),
        "--learning-root",
        str(tmp_path / "learning-root"),
        "--json",
    )
    assert compare_result.returncode == 0, compare_result.stderr
    compare_payload = json.loads(compare_result.stdout)
    assert compare_payload["status"] == "missing"

    gate_result = _run_docapi(
        tmp_path,
        "gate",
        "--latest",
        "--output-dir",
        str(output_root),
        "--provider",
        "none",
        "--learning-root",
        str(tmp_path / "learning-root"),
        "--json",
    )
    assert gate_result.returncode == 0, gate_result.stderr
    gate_payload = json.loads(gate_result.stdout)
    assert gate_payload["accepted_comparison"]["status"] == "missing"
