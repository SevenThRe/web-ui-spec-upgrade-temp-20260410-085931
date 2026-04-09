from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.learning_promotions import (
    activate_rule_pack,
    promote_rule_pack,
    rollback_rule_pack,
)
from scripts.learning_registry import (
    approve_learning_proposal,
    get_learning_proposal,
    initialize_learning_registry,
    list_learning_proposals,
    list_proposal_events,
    list_active_rule_packs,
    submit_learning_proposal,
    validate_learning_proposal,
)


def _proposal_payload(
    *,
    proposal_id: str,
    target_kind: str = "writer_rule_pack",
    target_scope: str = "family",
    family_id: str | None = "api/aplAprList/show",
    source_feedback_ids: list[str] | None = None,
    source_work_item_ids: list[str] | None = None,
    current_active_revision: int | None = None,
    proposed_rules: dict[str, object] | None = None,
    submitted_by: str = "operator-a",
    operator_note: str = "family hardening",
    global_rationale: str | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "proposal_id": proposal_id,
        "target_kind": target_kind,
        "target_scope": target_scope,
        "family_id": family_id,
        "source_feedback_ids": source_feedback_ids or ["fb-001"],
        "source_work_item_ids": source_work_item_ids or ["wi-001"],
        "current_active_revision": current_active_revision,
        "proposed_rules": proposed_rules or {"required_titles": ["申請一覧表示API"]},
        "submitted_by": submitted_by,
        "operator_note": operator_note,
    }
    if global_rationale is not None:
        payload["global_rationale"] = global_rationale
    return payload


def _write_proposal(path: Path, payload: dict[str, object]) -> Path:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def test_malformed_proposals_fail_closed_before_persistence(tmp_path: Path) -> None:
    initialize_learning_registry(tmp_path)
    invalid_path = _write_proposal(
        tmp_path / "invalid-proposal.json",
        {
            **_proposal_payload(proposal_id="writer-invalid"),
            "family_id": None,
            "unexpected": True,
        },
    )

    with pytest.raises(ValueError):
        submit_learning_proposal(invalid_path, learning_root=tmp_path)

    proposals = list_learning_proposals(tmp_path)
    assert proposals["count"] == 0


def test_lifecycle_requires_validate_before_approve_promote_and_activate(tmp_path: Path) -> None:
    initialize_learning_registry(tmp_path)
    proposal_path = _write_proposal(tmp_path / "writer-family.json", _proposal_payload(proposal_id="writer-family"))
    submit_learning_proposal(proposal_path, learning_root=tmp_path)

    with pytest.raises(ValueError):
        approve_learning_proposal("writer-family", learning_root=tmp_path, approved_by="reviewer-a")
    with pytest.raises(ValueError):
        promote_rule_pack("writer-family", learning_root=tmp_path, promoted_by="promoter-a")
    with pytest.raises(ValueError):
        activate_rule_pack("writer-family", learning_root=tmp_path, activated_by="operator-a")

    validated = validate_learning_proposal("writer-family", learning_root=tmp_path, validated_by="validator-a")
    assert validated["state"] == "validated"

    approved = approve_learning_proposal("writer-family", learning_root=tmp_path, approved_by="reviewer-a")
    assert approved["state"] == "approved"

    promoted = promote_rule_pack("writer-family", learning_root=tmp_path, promoted_by="promoter-a")
    assert promoted["state"] == "promoted"

    proposal = get_learning_proposal("writer-family", learning_root=tmp_path)
    assert proposal["state"] == "promoted"


def test_promote_writes_immutable_snapshot_without_touching_active_alias(tmp_path: Path) -> None:
    initialize_learning_registry(tmp_path)
    proposal_path = _write_proposal(tmp_path / "writer-r1.json", _proposal_payload(proposal_id="writer-r1"))
    submit_learning_proposal(proposal_path, learning_root=tmp_path)
    validate_learning_proposal("writer-r1", learning_root=tmp_path, validated_by="validator-a")
    approve_learning_proposal("writer-r1", learning_root=tmp_path, approved_by="reviewer-a")

    promoted = promote_rule_pack("writer-r1", learning_root=tmp_path, promoted_by="promoter-a")

    snapshot_path = tmp_path / promoted["snapshot_path"]
    assert snapshot_path.exists()
    snapshot_payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert snapshot_payload["revision"] == 1
    assert snapshot_payload["proposal"]["proposal_id"] == "writer-r1"

    active_payload = json.loads((tmp_path / "rule-packs" / "writer" / "active.json").read_text(encoding="utf-8"))
    assert active_payload["active_aliases"] == {}

    active_list = list_active_rule_packs(tmp_path)
    assert active_list["count"] == 0


def test_rollback_restores_previous_revision_and_keeps_newer_snapshot(tmp_path: Path) -> None:
    initialize_learning_registry(tmp_path)

    proposal_v1 = _write_proposal(tmp_path / "writer-r1.json", _proposal_payload(proposal_id="writer-r1"))
    submit_learning_proposal(proposal_v1, learning_root=tmp_path)
    validate_learning_proposal("writer-r1", learning_root=tmp_path, validated_by="validator-a")
    approve_learning_proposal("writer-r1", learning_root=tmp_path, approved_by="reviewer-a")
    promote_rule_pack("writer-r1", learning_root=tmp_path, promoted_by="promoter-a")
    activate_rule_pack("writer-r1", learning_root=tmp_path, activated_by="operator-a")

    proposal_v2 = _write_proposal(
        tmp_path / "writer-r2.json",
        _proposal_payload(
            proposal_id="writer-r2",
            current_active_revision=1,
            proposed_rules={"required_titles": ["申請一覧表示API", "承認フラグ"]},
        ),
    )
    submit_learning_proposal(proposal_v2, learning_root=tmp_path)
    validate_learning_proposal("writer-r2", learning_root=tmp_path, validated_by="validator-a")
    approve_learning_proposal("writer-r2", learning_root=tmp_path, approved_by="reviewer-a")
    promote_rule_pack("writer-r2", learning_root=tmp_path, promoted_by="promoter-a")
    activate_rule_pack("writer-r2", learning_root=tmp_path, activated_by="operator-a")

    rolled_back = rollback_rule_pack(
        target_kind="writer_rule_pack",
        family_id="api/aplAprList/show",
        learning_root=tmp_path,
        activated_by="operator-a",
    )

    assert rolled_back["active_revision"] == 1
    assert rolled_back["previous_revision"] == 2
    assert (tmp_path / "rule-packs" / "writer" / "versions" / "r2" / "pack.json").exists()

    active_list = list_active_rule_packs(tmp_path)
    assert active_list["items"][0]["active_revision"] == 1

    event_types = [event["event_type"] for event in list_proposal_events(tmp_path)["items"]]
    assert "rolled_back" in event_types


def test_global_scope_needs_extra_evidence_and_rationale(tmp_path: Path) -> None:
    initialize_learning_registry(tmp_path)
    proposal_path = _write_proposal(
        tmp_path / "writer-global.json",
        _proposal_payload(
            proposal_id="writer-global",
            target_scope="global",
            family_id=None,
            source_feedback_ids=["fb-001"],
            source_work_item_ids=[],
        ),
    )

    with pytest.raises(ValueError):
        submit_learning_proposal(proposal_path, learning_root=tmp_path)
