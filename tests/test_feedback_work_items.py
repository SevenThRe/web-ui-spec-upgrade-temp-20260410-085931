from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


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


def test_feedback_work_items_create_list_and_update(tmp_path: Path) -> None:
    feedback_record = {
        "feedback_id": "fb-001",
        "created_at": "2026-04-08T00:00:00Z",
        "run_dir": str(tmp_path / "run-1"),
        "artifact": "api_spec.xlsx",
        "sheet": "APIシーケンス&DFD",
        "cell": "C10",
        "issue_type": "naming",
        "severity": "high",
        "scope": "family",
        "actual": "表示",
        "expected": "申請一覧表示API",
        "comment": "Header title is too generic",
        "evidence_source": {"kind": "user_review", "path": None, "note": ""},
        "run_context": {},
    }
    feedback_path = tmp_path / "feedback-record.json"
    feedback_path.write_text(json.dumps(feedback_record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    classification = {
        "feedback_id": "fb-001",
        "classification_version": 1,
        "primary_owner": "writer",
        "promote_writer_rule": True,
        "promote_gate_rule": False,
        "promote_regression": True,
        "point_fix_only": False,
        "likely_gate_miss": False,
        "writer_targets": ["glossary_rules", "generator_rules"],
        "gate_targets": [],
        "recommended_actions": ["update_writer_rules", "add_regression_coverage"],
        "rationale": ["The issue is stable enough to improve deterministic generation logic."],
        "source": str(feedback_path),
    }
    classification_path = tmp_path / "feedback-classification.json"
    classification_path.write_text(json.dumps(classification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    work_items_dir = tmp_path / "work-items"
    create_result = _run_docapi(
        tmp_path,
        "feedback-work",
        str(classification_path),
        "--work-items-dir",
        str(work_items_dir),
        "--json",
    )
    assert create_result.returncode == 0, create_result.stderr
    create_payload = json.loads(create_result.stdout)
    assert create_payload["count"] == 2
    assert {item["owner"] for item in create_payload["items"]} == {"writer", "regression"}

    list_result = _run_docapi(
        tmp_path,
        "work-items",
        "--work-items-dir",
        str(work_items_dir),
        "--owner",
        "writer",
        "--json",
    )
    assert list_result.returncode == 0, list_result.stderr
    list_payload = json.loads(list_result.stdout)
    assert list_payload["count"] == 1
    writer_item = list_payload["items"][0]
    assert writer_item["recommended_action"] == "update_writer_rules"
    assert writer_item["status"] == "ready"

    update_result = _run_docapi(
        tmp_path,
        "work-items",
        "--work-items-dir",
        str(work_items_dir),
        "--work-item-id",
        writer_item["work_item_id"],
        "--set-status",
        "completed",
        "--json",
    )
    assert update_result.returncode == 0, update_result.stderr
    update_payload = json.loads(update_result.stdout)
    assert update_payload["status"] == "completed"

    completed_result = _run_docapi(
        tmp_path,
        "work-items",
        "--work-items-dir",
        str(work_items_dir),
        "--status",
        "completed",
        "--json",
    )
    assert completed_result.returncode == 0, completed_result.stderr
    completed_payload = json.loads(completed_result.stdout)
    assert completed_payload["count"] == 1
    assert completed_payload["items"][0]["work_item_id"] == writer_item["work_item_id"]
