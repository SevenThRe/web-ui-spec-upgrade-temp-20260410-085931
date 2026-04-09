from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.learning_models import RulePackVersion, model_dump_json_ready, proposal_scope_key, validate_rule_pack_version_payload
from scripts.learning_registry import (
    _get_active_rule_pack_alias,
    _get_promoted_rule_pack_by_proposal,
    _get_promoted_rule_pack_by_revision,
    _insert_promoted_rule_pack,
    _next_revision,
    _proposal_model_from_payload,
    _record_state_event,
    _set_proposal_activation,
    _set_proposal_promotion,
    _upsert_active_rule_pack_alias,
    get_learning_proposal,
    initialize_learning_registry,
    iso_timestamp,
    list_active_rule_packs,
    resolve_learning_root,
)


def _rule_pack_dir_name(target_kind: str) -> str:
    return "writer" if target_kind == "writer_rule_pack" else "gate"


def _snapshot_relative_path(target_kind: str, revision: int) -> Path:
    return Path("rule-packs") / _rule_pack_dir_name(target_kind) / "versions" / f"r{revision}" / "pack.json"


def _active_file_path(learning_root: Path, target_kind: str) -> Path:
    return learning_root / "rule-packs" / _rule_pack_dir_name(target_kind) / "active.json"


def _write_active_alias_file(learning_root: Path, target_kind: str) -> None:
    payload = {
        "target_kind": target_kind,
        "active_aliases": {},
    }
    for item in list_active_rule_packs(learning_root, target_kind=target_kind)["items"]:
        payload["active_aliases"][item["scope_key"]] = item
    _active_file_path(learning_root, target_kind).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def promote_rule_pack(
    proposal_id: str,
    *,
    learning_root: Path | str | None = None,
    promoted_by: str,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    proposal = get_learning_proposal(proposal_id, learning_root=root)
    if proposal["state"] != "approved":
        raise ValueError("Proposal must be approved before promotion.")

    proposal_model = _proposal_model_from_payload(proposal)
    scope_key = proposal_scope_key(
        target_scope=proposal_model.target_scope,
        family_id=getattr(proposal_model, "family_id", None),
    )
    revision = _next_revision(root, target_kind=proposal_model.target_kind)
    promoted_at = iso_timestamp()

    snapshot = RulePackVersion(
        revision=revision,
        target_kind=proposal_model.target_kind,
        target_scope=proposal_model.target_scope,
        scope_key=scope_key,
        family_id=getattr(proposal_model, "family_id", None),
        proposal_id=proposal_model.proposal_id,
        promoted_at=promoted_at,
        promoted_by=promoted_by,
        proposed_rules=proposal_model.proposed_rules,
        proposal=proposal_model,
    )
    snapshot_payload = model_dump_json_ready(validate_rule_pack_version_payload(model_dump_json_ready(snapshot)))

    relative_snapshot_path = _snapshot_relative_path(proposal_model.target_kind, revision)
    snapshot_path = root / relative_snapshot_path
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(
        json.dumps(snapshot_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    _insert_promoted_rule_pack(
        root,
        target_kind=proposal_model.target_kind,
        revision=revision,
        proposal_id=proposal_model.proposal_id,
        target_scope=proposal_model.target_scope,
        scope_key=scope_key,
        family_id=getattr(proposal_model, "family_id", None),
        snapshot_path=relative_snapshot_path.as_posix(),
        promoted_at=promoted_at,
        promoted_by=promoted_by,
        proposed_rules=proposal_model.proposed_rules,
    )
    _set_proposal_promotion(
        root,
        proposal_id=proposal_id,
        promoted_at=promoted_at,
        promoted_by=promoted_by,
        promoted_revision=revision,
        snapshot_path=relative_snapshot_path.as_posix(),
    )
    _record_state_event(
        root,
        proposal_id=proposal_id,
        target_kind=proposal_model.target_kind,
        target_scope=proposal_model.target_scope,
        scope_key=scope_key,
        event_type="promoted",
        actor=promoted_by,
        payload={"revision": revision, "snapshot_path": relative_snapshot_path.as_posix()},
    )
    return get_learning_proposal(proposal_id, learning_root=root)


def activate_rule_pack(
    proposal_id: str,
    *,
    learning_root: Path | str | None = None,
    activated_by: str,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    proposal = get_learning_proposal(proposal_id, learning_root=root)
    if proposal["state"] != "promoted":
        raise ValueError("Proposal must be promoted before activation.")

    promoted = _get_promoted_rule_pack_by_proposal(root, proposal_id=proposal_id)
    current_alias = _get_active_rule_pack_alias(root, target_kind=promoted["target_kind"], scope_key=promoted["scope_key"])
    alias = _upsert_active_rule_pack_alias(
        root,
        target_kind=promoted["target_kind"],
        target_scope=promoted["target_scope"],
        scope_key=promoted["scope_key"],
        family_id=promoted["family_id"],
        active_revision=int(promoted["revision"]),
        previous_revision=current_alias["active_revision"] if current_alias else None,
        proposal_id=proposal_id,
        snapshot_path=str(promoted["snapshot_path"]),
        updated_by=activated_by,
    )
    _set_proposal_activation(
        root,
        proposal_id=proposal_id,
        activated_at=alias["updated_at"],
        activated_by=activated_by,
    )
    _record_state_event(
        root,
        proposal_id=proposal_id,
        target_kind=promoted["target_kind"],
        target_scope=promoted["target_scope"],
        scope_key=promoted["scope_key"],
        event_type="activated",
        actor=activated_by,
        payload={"active_revision": alias["active_revision"], "previous_revision": alias["previous_revision"]},
    )
    _write_active_alias_file(root, promoted["target_kind"])
    return alias


def rollback_rule_pack(
    *,
    target_kind: str,
    family_id: str,
    learning_root: Path | str | None = None,
    activated_by: str,
    to_revision: int | None = None,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    scope_key = "global" if family_id == "global" else proposal_scope_key(target_scope="family", family_id=family_id)
    current_alias = _get_active_rule_pack_alias(root, target_kind=target_kind, scope_key=scope_key)
    if current_alias is None:
        raise ValueError(f"No active alias found for {target_kind} {scope_key}.")

    target_revision = to_revision if to_revision is not None else current_alias["previous_revision"]
    if target_revision is None:
        raise ValueError("No previous revision is available for rollback.")

    target_pack = _get_promoted_rule_pack_by_revision(root, target_kind=target_kind, revision=int(target_revision))
    rolled_back_alias = _upsert_active_rule_pack_alias(
        root,
        target_kind=target_kind,
        target_scope=target_pack["target_scope"],
        scope_key=target_pack["scope_key"],
        family_id=target_pack["family_id"],
        active_revision=int(target_pack["revision"]),
        previous_revision=current_alias["active_revision"],
        proposal_id=target_pack["proposal_id"],
        snapshot_path=str(target_pack["snapshot_path"]),
        updated_by=activated_by,
    )
    _set_proposal_activation(
        root,
        proposal_id=target_pack["proposal_id"],
        activated_at=rolled_back_alias["updated_at"],
        activated_by=activated_by,
    )
    _record_state_event(
        root,
        proposal_id=target_pack["proposal_id"],
        target_kind=target_kind,
        target_scope=target_pack["target_scope"],
        scope_key=target_pack["scope_key"],
        event_type="rolled_back",
        actor=activated_by,
        payload={
            "from_revision": current_alias["active_revision"],
            "to_revision": rolled_back_alias["active_revision"],
        },
    )
    _write_active_alias_file(root, target_kind)
    return rolled_back_alias
