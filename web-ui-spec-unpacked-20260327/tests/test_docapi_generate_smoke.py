from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "phase1"
BACK_ROOT = FIXTURE_ROOT / "back" / "src" / "main" / "java"
CONTROLLER_DIR = BACK_ROOT / "jp" / "co" / "fminc" / "socia" / "aplAprList"


def _cli_command() -> list[str]:
    return [sys.executable, "-m", "scripts.docapi_cli"]


def _run_docapi(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(**__import__("os").environ)
    env["DOCAPI_HOME"] = str(PACKAGE_ROOT / "tests" / ".tmp-docapi-home")
    env["USERPROFILE"] = str(PACKAGE_ROOT / "tests" / ".tmp-user-home")
    env["HOME"] = str(PACKAGE_ROOT / "tests" / ".tmp-user-home")
    return subprocess.run(
        [*_cli_command(), *args],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_docapi_generate_writes_phase1_artifacts(tmp_path: Path) -> None:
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

    run_dirs = sorted(path for path in tmp_path.iterdir() if path.is_dir())
    assert len(run_dirs) == 1
    run_dir = run_dirs[0]

    scan_path = run_dir / "scan.json"
    analysis_path = run_dir / "analysis.json"
    api_config_path = run_dir / "api_config.json"
    quality_path = run_dir / "quality_report.json"
    glossary_path = run_dir / "project_glossary.json"
    workbook_path = run_dir / "api_spec.xlsx"
    export_path = run_dir / "export.json"
    workbook_validation_path = run_dir / "workbook_validation.json"
    manifest_path = run_dir / "manifest.json"
    published_workbooks = sorted(path for path in tmp_path.iterdir() if path.is_file() and path.suffix == ".xlsx")

    assert scan_path.exists()
    assert analysis_path.exists()
    assert api_config_path.exists()
    assert quality_path.exists()
    assert glossary_path.exists()
    assert workbook_path.exists()
    assert export_path.exists()
    assert workbook_validation_path.exists()
    assert manifest_path.exists()
    assert len(published_workbooks) == 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    api_config = json.loads(api_config_path.read_text(encoding="utf-8"))
    glossary = json.loads(glossary_path.read_text(encoding="utf-8"))
    quality_report = json.loads(quality_path.read_text(encoding="utf-8"))
    export_report = json.loads(export_path.read_text(encoding="utf-8"))
    workbook_validation = json.loads(workbook_validation_path.read_text(encoding="utf-8"))

    assert manifest["artifacts"]["scan"] == "scan.json"
    assert manifest["artifacts"]["analysis"] == "analysis.json"
    assert manifest["artifacts"]["project_glossary"] == "project_glossary.json"
    assert manifest["artifacts"]["api_config"] == "api_config.json"
    assert manifest["artifacts"]["quality_report"] == "quality_report.json"
    assert manifest["artifacts"]["api_spec"] == "api_spec.xlsx"
    assert manifest["artifacts"]["export"] == "export.json"
    assert manifest["artifacts"]["workbook_validation"] == "workbook_validation.json"
    assert manifest["artifacts"]["published_api_spec"] == published_workbooks[0].name
    assert any(step["name"] == "project_glossary" and step["source"] == "generated" for step in manifest["pipeline"])
    assert {"cover", "api_info", "request_params", "response_params"} <= set(api_config)
    assert api_config["api_info"]["url"] == "/api/aplAprList/show"
    assert glossary["metadata"]["back_root"].endswith("src\\main\\java")
    assert {"metadata", "tables", "columns", "fields", "lookup"} <= set(glossary)
    assert {"status", "score", "issues"} <= set(quality_report)
    assert {"output_path", "template_path", "project_config_path", "published_output_path"} <= set(export_report)
    assert {"status", "issues", "sheet_names"} <= set(workbook_validation)
    assert Path(export_report["published_output_path"]).name == published_workbooks[0].name


def test_docapi_draft_writes_run_local_glossary_when_not_provided(tmp_path: Path) -> None:
    result = _run_docapi(
        "draft",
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

    run_dirs = sorted(path for path in tmp_path.iterdir() if path.is_dir())
    assert len(run_dirs) == 1
    run_dir = run_dirs[0]

    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    glossary = json.loads((run_dir / "project_glossary.json").read_text(encoding="utf-8"))

    assert manifest["artifacts"]["project_glossary"] == "project_glossary.json"
    assert all(step["name"] != "export" for step in manifest["pipeline"])
    assert any(step["name"] == "project_glossary" and step["source"] == "generated" for step in manifest["pipeline"])
    assert glossary["metadata"]["db_root"].endswith("back\\db")


def test_docapi_run_alias_writes_generate_artifacts(tmp_path: Path) -> None:
    result = _run_docapi(
        "run",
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
    run_dir = next(path for path in tmp_path.iterdir() if path.is_dir())
    assert (run_dir / "api_spec.xlsx").exists()
    assert (run_dir / "export.json").exists()
    published_workbooks = sorted(path for path in tmp_path.iterdir() if path.is_file() and path.suffix == ".xlsx")
    assert len(published_workbooks) == 1
    assert "Run completed." in result.stdout
    assert "- Run status: pending" in result.stdout
    assert "- Published workbook: API設計書-表示.xlsx" in result.stdout
    assert "Next commands:" in result.stdout
    assert "[analyze]" not in result.stdout
    assert "UserWarning" not in result.stdout


def test_docapi_runs_and_gate_latest_workflow(tmp_path: Path) -> None:
    generate_result = _run_docapi(
        "run",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--output-dir",
        str(tmp_path),
        "--provider",
        "none",
    )
    assert generate_result.returncode == 0, generate_result.stderr

    runs_result = _run_docapi("runs", "--output-dir", str(tmp_path), "--json")
    assert runs_result.returncode == 0, runs_result.stderr
    runs_payload = json.loads(runs_result.stdout)
    assert len(runs_payload["runs"]) == 1
    assert runs_payload["runs"][0]["api_path"] == "/api/aplAprList/show"
    assert runs_payload["runs"][0]["overall_status"] == "pending"

    gate_result = _run_docapi(
        "gate",
        "--latest",
        "--output-dir",
        str(tmp_path),
        "--provider",
        "none",
        "--json",
    )
    assert gate_result.returncode == 0, gate_result.stderr
    gate_payload = json.loads(gate_result.stdout)
    assert gate_payload["stage"] == "both"
    assert gate_payload["approval"]["stage"] == "approval"
    assert gate_payload["postcheck"]["stage"] == "postcheck"

    gate_text_result = _run_docapi(
        "gate",
        "--latest",
        "--output-dir",
        str(tmp_path),
        "--provider",
        "none",
    )
    assert gate_text_result.returncode == 0, gate_text_result.stderr
    assert "Gate completed." in gate_text_result.stdout
    assert "- Overall gate status: review" in gate_text_result.stdout
    assert "- Approval gate: review" in gate_text_result.stdout
    assert "- Postcheck gate: pass" in gate_text_result.stdout
    assert "Next commands:" in gate_text_result.stdout

    filtered_runs_result = _run_docapi("runs", "--output-dir", str(tmp_path), "--status", "review", "--json")
    assert filtered_runs_result.returncode == 0, filtered_runs_result.stderr
    filtered_runs_payload = json.loads(filtered_runs_result.stdout)
    assert len(filtered_runs_payload["runs"]) == 1
    assert filtered_runs_payload["runs"][0]["overall_status"] == "review"

    latest_runs_result = _run_docapi("runs", "--output-dir", str(tmp_path), "--latest", "--json")
    assert latest_runs_result.returncode == 0, latest_runs_result.stderr
    latest_runs_payload = json.loads(latest_runs_result.stdout)
    assert len(latest_runs_payload["runs"]) == 1

    api_filtered_result = _run_docapi("runs", "--output-dir", str(tmp_path), "--api-contains", "aplAprList", "--json")
    assert api_filtered_result.returncode == 0, api_filtered_result.stderr
    api_filtered_payload = json.loads(api_filtered_result.stdout)
    assert len(api_filtered_payload["runs"]) == 1
    assert api_filtered_payload["runs"][0]["api_path"] == "/api/aplAprList/show"


def test_docapi_run_missing_target_shows_user_facing_error() -> None:
    result = _run_docapi("run")

    assert result.returncode == 2
    assert "docapi run needs one target." in result.stderr
    assert "Choose exactly one of `--api`, `--path`, or `--package`." in result.stderr


def test_docapi_run_multi_candidate_without_pick_shows_user_facing_error() -> None:
    result = _run_docapi(
        "run",
        "--path",
        str(CONTROLLER_DIR),
        "--non-interactive",
    )

    assert result.returncode == 2
    assert "More than one API matched this target." in result.stderr
    assert "Re-run with `--pick <n>`" in result.stderr


def test_docapi_gate_latest_without_runs_shows_user_facing_error(tmp_path: Path) -> None:
    result = _run_docapi(
        "gate",
        "--latest",
        "--output-dir",
        str(tmp_path),
        "--provider",
        "none",
    )

    assert result.returncode == 2
    assert "No previous runs were found in the selected output directory." in result.stderr
    assert "Run `docapi run ...` first" in result.stderr


def test_docapi_glossary_writes_json(tmp_path: Path) -> None:
    back_root = tmp_path / "back" / "src" / "main" / "java"
    front_root = tmp_path / "front"
    db_root = tmp_path / "back" / "db" / "createtable"
    model_dir = back_root / "jp" / "co" / "example" / "model"

    db_root.mkdir(parents=True)
    model_dir.mkdir(parents=True)
    front_root.mkdir(parents=True)

    (db_root / "Crt_role_groups.sql").write_text(
        "/*\n TableName: 権限グループ\n*/\n"
        "CREATE TABLE `role_groups` (\n"
        "  `groupid` bigint NOT NULL COMMENT '権限グループID'\n"
        ") COMMENT = '権限グループ';\n",
        encoding="utf-8",
    )
    (model_dir / "SampleModel.java").write_text(
        "package jp.co.example.model;\n"
        "public class SampleModel {\n"
        "  /** 機能ID */\n"
        "  private String functionId;\n"
        "}\n",
        encoding="utf-8",
    )
    (front_root / "types.ts").write_text(
        "export interface sample {\n"
        "  /** 支給年月一覧 */\n"
        "  paymentNengetsuList?: string[];\n"
        "}\n",
        encoding="utf-8",
    )
    output_path = tmp_path / "project_glossary.json"

    result = _run_docapi(
        "glossary",
        "--back-root",
        str(back_root),
        "--front-root",
        str(front_root),
        "-o",
        str(output_path),
    )

    assert result.returncode == 0, result.stderr
    assert output_path.exists()
    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["tables"]["role_groups"]["label"] == "権限グループ"
    assert payload["fields"]["functionId"]["label"] == "機能ID"
    assert payload["fields"]["paymentNengetsuList"]["label"] == "支給年月一覧"
