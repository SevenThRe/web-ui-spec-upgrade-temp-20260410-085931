from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import openpyxl


REPO_ROOT = Path(__file__).resolve().parents[1]
ANALYZER = REPO_ROOT / "web-ui-spec" / "scripts" / "analyze_code.py"
GENERATOR = REPO_ROOT / "web-ui-spec" / "scripts" / "generate_from_template.py"
VALIDATOR = REPO_ROOT / "web-ui-spec" / "scripts" / "validate_spec.py"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "components" / "itembox.vue"
SAMPLE = REPO_ROOT / "web-ui-spec" / "samples" / "component_itembox_sample.json"


def test_validate_shared_component_workbook_with_analysis(tmp_path: Path) -> None:
    analysis_path = tmp_path / "component-analysis.json"
    workbook_path = tmp_path / "component-itembox.xlsx"

    analyze = subprocess.run(
        [
            sys.executable,
            str(ANALYZER),
            "--component-file",
            str(FIXTURE),
            "--component-id",
            "itemBox",
            "-o",
            str(analysis_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert analyze.returncode == 0, analyze.stderr

    generate = subprocess.run(
        [sys.executable, str(GENERATOR), str(SAMPLE), "-o", str(workbook_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert generate.returncode == 0, generate.stderr

    validate = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            str(workbook_path),
            "--analysis-json",
            str(analysis_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert validate.returncode == 0, validate.stdout
    report = json.loads(validate.stdout)

    assert report["status"] == "pass"
    assert report["component_mode"] is True
    issue_codes = [issue["code"] for issue in report["issues"]]
    assert "component_prop_name_mismatch" in issue_codes
    assert "component_example_placeholder" in issue_codes
    mismatch_issue = next(issue for issue in report["issues"] if issue["code"] == "component_prop_name_mismatch")
    assert mismatch_issue["details"]["workbook_name"] == "repeatDrag"
    assert mismatch_issue["details"]["code_name"] == "repeatDragFlag"


def test_validate_shared_component_workbook_without_analysis(tmp_path: Path) -> None:
    workbook_path = tmp_path / "component-itembox.xlsx"
    generate = subprocess.run(
        [sys.executable, str(GENERATOR), str(SAMPLE), "-o", str(workbook_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert generate.returncode == 0, generate.stderr

    validate = subprocess.run(
        [sys.executable, str(VALIDATOR), str(workbook_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert validate.returncode == 0, validate.stdout
    report = json.loads(validate.stdout)
    assert report["component_mode"] is True


def test_validate_shared_component_usage_graph_detects_unknown_prop(tmp_path: Path) -> None:
    analysis_path = tmp_path / "component-analysis.json"
    workbook_path = tmp_path / "component-itembox-broken.xlsx"

    analyze = subprocess.run(
        [
            sys.executable,
            str(ANALYZER),
            "--component-file",
            str(FIXTURE),
            "--component-id",
            "itemBox",
            "-o",
            str(analysis_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert analyze.returncode == 0, analyze.stderr

    generate = subprocess.run(
        [sys.executable, str(GENERATOR), str(SAMPLE), "-o", str(workbook_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert generate.returncode == 0, generate.stderr

    workbook = openpyxl.load_workbook(workbook_path)
    sheet = workbook["内部-処理詳細"]
    sheet["E70"] = '  :ghostProp="ghostProp"'
    workbook.save(workbook_path)

    validate = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            str(workbook_path),
            "--analysis-json",
            str(analysis_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert validate.returncode == 1, validate.stdout
    report = json.loads(validate.stdout)
    issue_codes = [issue["code"] for issue in report["issues"]]
    assert "component_usage_prop_missing_in_workbook" in issue_codes
    assert "component_usage_prop_missing_in_code" in issue_codes
