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


def _proposal_payload(
    *,
    proposal_id: str,
    current_active_revision: int | None = None,
    proposed_rules: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "proposal_id": proposal_id,
        "target_kind": "writer_rule_pack",
        "target_scope": "family",
        "family_id": "api/aplAprList/show",
        "source_feedback_ids": ["fb-001"],
        "source_work_item_ids": ["wi-001"],
        "current_active_revision": current_active_revision,
        "proposed_rules": proposed_rules or {"required_titles": ["申請一覧表示API"]},
        "submitted_by": "operator-a",
        "operator_note": "family hardening",
    }


def _write_proposal(path: Path, payload: dict[str, object]) -> Path:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def test_learning_help_and_submit_list_surface(tmp_path: Path) -> None:
    help_result = _run_docapi(tmp_path, "--help")
    assert help_result.returncode == 0
    assert "learning-submit" in help_result.stdout
    assert "learning-list-active" in help_result.stdout

    learning_root = tmp_path / "learning-root"
    proposal_path = _write_proposal(tmp_path / "writer-family.json", _proposal_payload(proposal_id="writer-family"))

    submit_result = _run_docapi(
        tmp_path,
        "learning-submit",
        str(proposal_path),
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert submit_result.returncode == 0, submit_result.stderr
    submit_payload = json.loads(submit_result.stdout)
    assert submit_payload["proposal_id"] == "writer-family"
    assert submit_payload["state"] == "submitted"

    list_result = _run_docapi(
        tmp_path,
        "learning-list",
        "--learning-root",
        str(learning_root),
        "--state",
        "submitted",
        "--target-kind",
        "writer_rule_pack",
        "--json",
    )
    assert list_result.returncode == 0, list_result.stderr
    list_payload = json.loads(list_result.stdout)
    assert list_payload["count"] == 1
    assert list_payload["items"][0]["proposal_id"] == "writer-family"


def test_learning_promote_does_not_activate_aliases(tmp_path: Path) -> None:
    learning_root = tmp_path / "learning-root"
    proposal_path = _write_proposal(tmp_path / "writer-family.json", _proposal_payload(proposal_id="writer-family"))

    for args in (
        ("learning-submit", str(proposal_path)),
        ("learning-validate", "--proposal-id", "writer-family", "--validated-by", "validator-a"),
        ("learning-approve", "--proposal-id", "writer-family", "--approved-by", "reviewer-a"),
        ("learning-promote", "--proposal-id", "writer-family", "--promoted-by", "promoter-a"),
    ):
        result = _run_docapi(
            tmp_path,
            *args,
            "--learning-root",
            str(learning_root),
            "--json",
        )
        assert result.returncode == 0, result.stderr

    active_result = _run_docapi(
        tmp_path,
        "learning-list-active",
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert active_result.returncode == 0, active_result.stderr
    active_payload = json.loads(active_result.stdout)
    assert active_payload["count"] == 0


def test_learning_activate_and_rollback_round_trip(tmp_path: Path) -> None:
    learning_root = tmp_path / "learning-root"
    proposal_v1 = _write_proposal(tmp_path / "writer-r1.json", _proposal_payload(proposal_id="writer-r1"))
    proposal_v2 = _write_proposal(
        tmp_path / "writer-r2.json",
        _proposal_payload(
            proposal_id="writer-r2",
            current_active_revision=1,
            proposed_rules={"required_titles": ["申請一覧表示API", "承認フラグ"]},
        ),
    )

    def run_ok(*command: str) -> dict[str, object]:
        result = _run_docapi(
            tmp_path,
            *command,
            "--learning-root",
            str(learning_root),
            "--json",
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    run_ok("learning-submit", str(proposal_v1))
    run_ok("learning-validate", "--proposal-id", "writer-r1", "--validated-by", "validator-a")
    run_ok("learning-approve", "--proposal-id", "writer-r1", "--approved-by", "reviewer-a")
    run_ok("learning-promote", "--proposal-id", "writer-r1", "--promoted-by", "promoter-a")
    run_ok("learning-activate", "--proposal-id", "writer-r1", "--activated-by", "operator-a")

    run_ok("learning-submit", str(proposal_v2))
    run_ok("learning-validate", "--proposal-id", "writer-r2", "--validated-by", "validator-a")
    run_ok("learning-approve", "--proposal-id", "writer-r2", "--approved-by", "reviewer-a")
    run_ok("learning-promote", "--proposal-id", "writer-r2", "--promoted-by", "promoter-a")
    activated = run_ok("learning-activate", "--proposal-id", "writer-r2", "--activated-by", "operator-a")
    assert activated["active_revision"] == 2

    before_rollback = run_ok("learning-list-active")
    assert before_rollback["items"][0]["active_revision"] == 2

    rolled_back = run_ok(
        "learning-rollback",
        "--target-kind",
        "writer_rule_pack",
        "--family-id",
        "api/aplAprList/show",
        "--activated-by",
        "operator-a",
    )
    assert rolled_back["active_revision"] == 1
    assert rolled_back["previous_revision"] == 2

    after_rollback = run_ok("learning-list-active")
    assert after_rollback["items"][0]["active_revision"] == 1


def test_learning_promote_before_approval_fails_without_state_change(tmp_path: Path) -> None:
    learning_root = tmp_path / "learning-root"
    proposal_path = _write_proposal(tmp_path / "writer-family.json", _proposal_payload(proposal_id="writer-family"))

    submit_result = _run_docapi(
        tmp_path,
        "learning-submit",
        str(proposal_path),
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert submit_result.returncode == 0, submit_result.stderr

    promote_result = _run_docapi(
        tmp_path,
        "learning-promote",
        "--proposal-id",
        "writer-family",
        "--promoted-by",
        "promoter-a",
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert promote_result.returncode != 0
    assert "approved before promotion" in promote_result.stderr

    list_result = _run_docapi(
        tmp_path,
        "learning-list",
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert list_result.returncode == 0, list_result.stderr
    list_payload = json.loads(list_result.stdout)
    assert list_payload["items"][0]["state"] == "submitted"


def test_baseline_adopt_and_list_surface(tmp_path: Path) -> None:
    from openpyxl import Workbook

    learning_root = tmp_path / "learning-root"
    run_dir = tmp_path / "run-1"
    run_dir.mkdir()
    workbook_path = run_dir / "api_spec.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "表紙"
    worksheet["C8"] = "api/aplAprList/show"
    workbook.save(workbook_path)
    workbook.close()

    adopt_result = _run_docapi(
        tmp_path,
        "baseline-adopt",
        "--family-id",
        "api/aplAprList/show",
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
    adopt_payload = json.loads(adopt_result.stdout)
    assert adopt_payload["family_id"] == "api/aplAprList/show"

    list_result = _run_docapi(
        tmp_path,
        "baseline-list",
        "--family-id",
        "api/aplAprList/show",
        "--learning-root",
        str(learning_root),
        "--json",
    )
    assert list_result.returncode == 0, list_result.stderr
    list_payload = json.loads(list_result.stdout)
    assert list_payload["count"] == 1
    assert list_payload["items"][0]["accepted_by"] == "reviewer-a"
