from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.learning_models import (
    FamilyLearningProposalEnvelope,
    GlobalLearningProposalEnvelope,
    load_learning_proposal_path,
    model_dump_json_ready,
    proposal_scope_key,
    write_learning_schema_files,
)


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def resolve_learning_root(learning_root: Path | str | None = None) -> Path:
    if learning_root is None:
        return Path.cwd().resolve()
    return Path(learning_root).expanduser().resolve()


def _db_path(learning_root: Path) -> Path:
    return learning_root / "learning" / "registry.sqlite3"


def _rule_pack_dir_name(target_kind: str) -> str:
    return "writer" if target_kind == "writer_rule_pack" else "gate"


def _default_active_payload(target_kind: str) -> dict[str, Any]:
    return {
        "target_kind": target_kind,
        "active_aliases": {},
    }


def _ensure_learning_storage_layout(learning_root: Path) -> None:
    for target_kind in ("writer_rule_pack", "gate_rule_pack"):
        pack_dir = learning_root / "rule-packs" / _rule_pack_dir_name(target_kind)
        versions_dir = pack_dir / "versions"
        versions_dir.mkdir(parents=True, exist_ok=True)
        active_path = pack_dir / "active.json"
        if not active_path.exists():
            active_path.write_text(
                json.dumps(_default_active_payload(target_kind), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
    (learning_root / "learning").mkdir(parents=True, exist_ok=True)


def _connect(learning_root: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(_db_path(learning_root))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def initialize_learning_registry(learning_root: Path | str | None = None) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    write_learning_schema_files()
    _ensure_learning_storage_layout(root)
    with _connect(root) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS proposals (
                proposal_id TEXT PRIMARY KEY,
                target_kind TEXT NOT NULL,
                target_scope TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                family_id TEXT,
                state TEXT NOT NULL,
                submitted_at TEXT NOT NULL,
                submitted_by TEXT NOT NULL,
                operator_note TEXT NOT NULL,
                global_rationale TEXT,
                current_active_revision INTEGER,
                payload_json TEXT NOT NULL,
                validated_at TEXT,
                validated_by TEXT,
                approved_at TEXT,
                approved_by TEXT,
                promoted_at TEXT,
                promoted_by TEXT,
                promoted_revision INTEGER,
                snapshot_path TEXT,
                activated_at TEXT,
                activated_by TEXT
            );
            CREATE INDEX IF NOT EXISTS proposals_scope_idx
                ON proposals (target_kind, scope_key, state);

            CREATE TABLE IF NOT EXISTS proposal_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                proposal_id TEXT,
                target_kind TEXT NOT NULL,
                target_scope TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                event_type TEXT NOT NULL,
                actor TEXT,
                event_at TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS promoted_rule_packs (
                target_kind TEXT NOT NULL,
                revision INTEGER NOT NULL,
                proposal_id TEXT NOT NULL UNIQUE,
                target_scope TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                family_id TEXT,
                snapshot_path TEXT NOT NULL,
                promoted_at TEXT NOT NULL,
                promoted_by TEXT NOT NULL,
                proposed_rules_json TEXT NOT NULL,
                PRIMARY KEY (target_kind, revision)
            );

            CREATE TABLE IF NOT EXISTS active_rule_pack_aliases (
                target_kind TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                target_scope TEXT NOT NULL,
                family_id TEXT,
                active_revision INTEGER NOT NULL,
                previous_revision INTEGER,
                proposal_id TEXT NOT NULL,
                snapshot_path TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                updated_by TEXT NOT NULL,
                PRIMARY KEY (target_kind, scope_key)
            );
            """
        )
    return {
        "learning_root": str(root),
        "db_path": str(_db_path(root)),
    }


def _proposal_from_row(row: sqlite3.Row) -> dict[str, Any]:
    payload = json.loads(row["payload_json"])
    payload.update(
        {
            "scope_key": row["scope_key"],
            "state": row["state"],
            "submitted_at": row["submitted_at"],
            "validated_at": row["validated_at"],
            "validated_by": row["validated_by"],
            "approved_at": row["approved_at"],
            "approved_by": row["approved_by"],
            "promoted_at": row["promoted_at"],
            "promoted_by": row["promoted_by"],
            "promoted_revision": row["promoted_revision"],
            "snapshot_path": row["snapshot_path"],
            "activated_at": row["activated_at"],
            "activated_by": row["activated_by"],
        }
    )
    return payload


def _event_payload_from_row(row: sqlite3.Row) -> dict[str, Any]:
    payload = json.loads(row["payload_json"])
    payload.update(
        {
            "event_id": row["event_id"],
            "proposal_id": row["proposal_id"],
            "target_kind": row["target_kind"],
            "target_scope": row["target_scope"],
            "scope_key": row["scope_key"],
            "event_type": row["event_type"],
            "actor": row["actor"],
            "event_at": row["event_at"],
        }
    )
    return payload


def _active_alias_from_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "target_kind": row["target_kind"],
        "target_scope": row["target_scope"],
        "scope_key": row["scope_key"],
        "family_id": row["family_id"],
        "active_revision": row["active_revision"],
        "previous_revision": row["previous_revision"],
        "proposal_id": row["proposal_id"],
        "snapshot_path": row["snapshot_path"],
        "updated_at": row["updated_at"],
        "updated_by": row["updated_by"],
    }


def _record_event(
    conn: sqlite3.Connection,
    *,
    proposal_id: str | None,
    target_kind: str,
    target_scope: str,
    scope_key: str,
    event_type: str,
    actor: str | None,
    payload: dict[str, Any],
) -> None:
    conn.execute(
        """
        INSERT INTO proposal_events (
            proposal_id,
            target_kind,
            target_scope,
            scope_key,
            event_type,
            actor,
            event_at,
            payload_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            proposal_id,
            target_kind,
            target_scope,
            scope_key,
            event_type,
            actor,
            iso_timestamp(),
            json.dumps(payload, ensure_ascii=False, indent=2),
        ),
    )


def _proposal_model_from_payload(payload: dict[str, Any]) -> FamilyLearningProposalEnvelope | GlobalLearningProposalEnvelope:
    normalized = {
        "proposal_id": payload["proposal_id"],
        "target_kind": payload["target_kind"],
        "target_scope": payload["target_scope"],
        "family_id": payload.get("family_id"),
        "source_feedback_ids": payload.get("source_feedback_ids") or [],
        "source_work_item_ids": payload.get("source_work_item_ids") or [],
        "current_active_revision": payload.get("current_active_revision"),
        "proposed_rules": payload.get("proposed_rules") or {},
        "submitted_by": payload.get("submitted_by") or "",
        "operator_note": payload.get("operator_note") or "",
        "global_rationale": payload.get("global_rationale"),
    }
    if normalized["target_scope"] == "family":
        return FamilyLearningProposalEnvelope.model_validate(normalized)
    return GlobalLearningProposalEnvelope.model_validate(normalized)


def submit_learning_proposal(proposal_path: Path | str, *, learning_root: Path | str | None = None) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    proposal = load_learning_proposal_path(Path(proposal_path).expanduser().resolve())
    payload = model_dump_json_ready(proposal)
    scope_key = proposal_scope_key(target_scope=proposal.target_scope, family_id=getattr(proposal, "family_id", None))

    with _connect(root) as conn:
        existing = conn.execute(
            "SELECT proposal_id FROM proposals WHERE proposal_id = ?",
            (proposal.proposal_id,),
        ).fetchone()
        if existing is not None:
            raise ValueError(f"Proposal already exists: {proposal.proposal_id}")
        conn.execute(
            """
            INSERT INTO proposals (
                proposal_id,
                target_kind,
                target_scope,
                scope_key,
                family_id,
                state,
                submitted_at,
                submitted_by,
                operator_note,
                global_rationale,
                current_active_revision,
                payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                proposal.proposal_id,
                proposal.target_kind,
                proposal.target_scope,
                scope_key,
                getattr(proposal, "family_id", None),
                "submitted",
                iso_timestamp(),
                proposal.submitted_by,
                proposal.operator_note,
                getattr(proposal, "global_rationale", None),
                proposal.current_active_revision,
                json.dumps(payload, ensure_ascii=False, indent=2),
            ),
        )
        _record_event(
            conn,
            proposal_id=proposal.proposal_id,
            target_kind=proposal.target_kind,
            target_scope=proposal.target_scope,
            scope_key=scope_key,
            event_type="submitted",
            actor=proposal.submitted_by,
            payload={"proposal_path": str(Path(proposal_path).expanduser().resolve())},
        )
    return get_learning_proposal(proposal.proposal_id, learning_root=root)


def get_learning_proposal(proposal_id: str, learning_root: Path | str | None = None) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    with _connect(root) as conn:
        row = conn.execute(
            "SELECT * FROM proposals WHERE proposal_id = ?",
            (proposal_id,),
        ).fetchone()
    if row is None:
        raise ValueError(f"Unknown proposal_id: {proposal_id}")
    return _proposal_from_row(row)


def list_learning_proposals(
    learning_root: Path | str | None = None,
    *,
    state_filter: str | None = None,
    target_kind: str | None = None,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    clauses: list[str] = []
    params: list[Any] = []
    if state_filter:
        clauses.append("state = ?")
        params.append(state_filter)
    if target_kind:
        clauses.append("target_kind = ?")
        params.append(target_kind)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT * FROM proposals {where} ORDER BY submitted_at, proposal_id"
    with _connect(root) as conn:
        rows = conn.execute(query, params).fetchall()
    items = [_proposal_from_row(row) for row in rows]
    return {
        "learning_root": str(root),
        "count": len(items),
        "items": items,
    }


def list_proposal_events(learning_root: Path | str | None = None, *, proposal_id: str | None = None) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    if proposal_id:
        query = "SELECT * FROM proposal_events WHERE proposal_id = ? ORDER BY event_id"
        params: tuple[Any, ...] = (proposal_id,)
    else:
        query = "SELECT * FROM proposal_events ORDER BY event_id"
        params = ()
    with _connect(root) as conn:
        rows = conn.execute(query, params).fetchall()
    items = [_event_payload_from_row(row) for row in rows]
    return {
        "learning_root": str(root),
        "count": len(items),
        "items": items,
    }


def list_active_rule_packs(
    learning_root: Path | str | None = None,
    *,
    target_kind: str | None = None,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    initialize_learning_registry(root)
    if target_kind:
        query = "SELECT * FROM active_rule_pack_aliases WHERE target_kind = ? ORDER BY target_kind, scope_key"
        params: tuple[Any, ...] = (target_kind,)
    else:
        query = "SELECT * FROM active_rule_pack_aliases ORDER BY target_kind, scope_key"
        params = ()
    with _connect(root) as conn:
        rows = conn.execute(query, params).fetchall()
    items = [_active_alias_from_row(row) for row in rows]
    return {
        "learning_root": str(root),
        "count": len(items),
        "items": items,
    }


def validate_learning_proposal(
    proposal_id: str,
    *,
    learning_root: Path | str | None = None,
    validated_by: str = "validator",
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    proposal = get_learning_proposal(proposal_id, learning_root=root)
    if proposal["state"] != "submitted":
        raise ValueError("Proposal must be in submitted state before validation.")
    proposal_model = _proposal_model_from_payload(proposal)
    scope_key = proposal_scope_key(target_scope=proposal_model.target_scope, family_id=getattr(proposal_model, "family_id", None))
    with _connect(root) as conn:
        conn.execute(
            """
            UPDATE proposals
            SET state = ?, validated_at = ?, validated_by = ?
            WHERE proposal_id = ?
            """,
            ("validated", iso_timestamp(), validated_by, proposal_id),
        )
        _record_event(
            conn,
            proposal_id=proposal_id,
            target_kind=proposal_model.target_kind,
            target_scope=proposal_model.target_scope,
            scope_key=scope_key,
            event_type="validated",
            actor=validated_by,
            payload={},
        )
    return get_learning_proposal(proposal_id, learning_root=root)


def approve_learning_proposal(
    proposal_id: str,
    *,
    learning_root: Path | str | None = None,
    approved_by: str,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    proposal = get_learning_proposal(proposal_id, learning_root=root)
    if proposal["state"] != "validated":
        raise ValueError("Proposal must be validated before approval.")
    proposal_model = _proposal_model_from_payload(proposal)
    scope_key = proposal_scope_key(target_scope=proposal_model.target_scope, family_id=getattr(proposal_model, "family_id", None))
    with _connect(root) as conn:
        conn.execute(
            """
            UPDATE proposals
            SET state = ?, approved_at = ?, approved_by = ?
            WHERE proposal_id = ?
            """,
            ("approved", iso_timestamp(), approved_by, proposal_id),
        )
        _record_event(
            conn,
            proposal_id=proposal_id,
            target_kind=proposal_model.target_kind,
            target_scope=proposal_model.target_scope,
            scope_key=scope_key,
            event_type="approved",
            actor=approved_by,
            payload={},
        )
    return get_learning_proposal(proposal_id, learning_root=root)


def _next_revision(learning_root: Path, *, target_kind: str) -> int:
    with _connect(learning_root) as conn:
        row = conn.execute(
            "SELECT COALESCE(MAX(revision), 0) AS max_revision FROM promoted_rule_packs WHERE target_kind = ?",
            (target_kind,),
        ).fetchone()
    return int(row["max_revision"]) + 1


def _insert_promoted_rule_pack(
    learning_root: Path,
    *,
    target_kind: str,
    revision: int,
    proposal_id: str,
    target_scope: str,
    scope_key: str,
    family_id: str | None,
    snapshot_path: str,
    promoted_at: str,
    promoted_by: str,
    proposed_rules: dict[str, Any],
) -> None:
    with _connect(learning_root) as conn:
        conn.execute(
            """
            INSERT INTO promoted_rule_packs (
                target_kind,
                revision,
                proposal_id,
                target_scope,
                scope_key,
                family_id,
                snapshot_path,
                promoted_at,
                promoted_by,
                proposed_rules_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                target_kind,
                revision,
                proposal_id,
                target_scope,
                scope_key,
                family_id,
                snapshot_path,
                promoted_at,
                promoted_by,
                json.dumps(proposed_rules, ensure_ascii=False, indent=2),
            ),
        )


def _get_promoted_rule_pack_by_proposal(learning_root: Path, *, proposal_id: str) -> dict[str, Any]:
    with _connect(learning_root) as conn:
        row = conn.execute(
            "SELECT * FROM promoted_rule_packs WHERE proposal_id = ?",
            (proposal_id,),
        ).fetchone()
    if row is None:
        raise ValueError(f"Proposal has not been promoted: {proposal_id}")
    return dict(row)


def _get_promoted_rule_pack_by_revision(
    learning_root: Path,
    *,
    target_kind: str,
    revision: int,
) -> dict[str, Any]:
    with _connect(learning_root) as conn:
        row = conn.execute(
            "SELECT * FROM promoted_rule_packs WHERE target_kind = ? AND revision = ?",
            (target_kind, revision),
        ).fetchone()
    if row is None:
        raise ValueError(f"Unknown promoted revision: {target_kind} r{revision}")
    return dict(row)


def _set_proposal_promotion(
    learning_root: Path,
    *,
    proposal_id: str,
    promoted_at: str,
    promoted_by: str,
    promoted_revision: int,
    snapshot_path: str,
) -> None:
    with _connect(learning_root) as conn:
        conn.execute(
            """
            UPDATE proposals
            SET state = ?, promoted_at = ?, promoted_by = ?, promoted_revision = ?, snapshot_path = ?
            WHERE proposal_id = ?
            """,
            ("promoted", promoted_at, promoted_by, promoted_revision, snapshot_path, proposal_id),
        )


def _set_proposal_activation(
    learning_root: Path,
    *,
    proposal_id: str,
    activated_at: str,
    activated_by: str,
) -> None:
    with _connect(learning_root) as conn:
        conn.execute(
            """
            UPDATE proposals
            SET state = ?, activated_at = ?, activated_by = ?
            WHERE proposal_id = ?
            """,
            ("activated", activated_at, activated_by, proposal_id),
        )


def _get_active_rule_pack_alias(
    learning_root: Path,
    *,
    target_kind: str,
    scope_key: str,
) -> dict[str, Any] | None:
    with _connect(learning_root) as conn:
        row = conn.execute(
            """
            SELECT * FROM active_rule_pack_aliases
            WHERE target_kind = ? AND scope_key = ?
            """,
            (target_kind, scope_key),
        ).fetchone()
    return _active_alias_from_row(row) if row is not None else None


def _upsert_active_rule_pack_alias(
    learning_root: Path,
    *,
    target_kind: str,
    target_scope: str,
    scope_key: str,
    family_id: str | None,
    active_revision: int,
    previous_revision: int | None,
    proposal_id: str,
    snapshot_path: str,
    updated_by: str,
) -> dict[str, Any]:
    updated_at = iso_timestamp()
    with _connect(learning_root) as conn:
        conn.execute(
            """
            INSERT INTO active_rule_pack_aliases (
                target_kind,
                scope_key,
                target_scope,
                family_id,
                active_revision,
                previous_revision,
                proposal_id,
                snapshot_path,
                updated_at,
                updated_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(target_kind, scope_key) DO UPDATE SET
                target_scope = excluded.target_scope,
                family_id = excluded.family_id,
                active_revision = excluded.active_revision,
                previous_revision = excluded.previous_revision,
                proposal_id = excluded.proposal_id,
                snapshot_path = excluded.snapshot_path,
                updated_at = excluded.updated_at,
                updated_by = excluded.updated_by
            """,
            (
                target_kind,
                scope_key,
                target_scope,
                family_id,
                active_revision,
                previous_revision,
                proposal_id,
                snapshot_path,
                updated_at,
                updated_by,
            ),
        )
    alias = _get_active_rule_pack_alias(learning_root, target_kind=target_kind, scope_key=scope_key)
    if alias is None:
        raise ValueError("Failed to persist active alias metadata.")
    return alias


def _record_state_event(
    learning_root: Path,
    *,
    proposal_id: str | None,
    target_kind: str,
    target_scope: str,
    scope_key: str,
    event_type: str,
    actor: str | None,
    payload: dict[str, Any],
) -> None:
    with _connect(learning_root) as conn:
        _record_event(
            conn,
            proposal_id=proposal_id,
            target_kind=target_kind,
            target_scope=target_scope,
            scope_key=scope_key,
            event_type=event_type,
            actor=actor,
            payload=payload,
        )


__all__ = [
    "approve_learning_proposal",
    "get_learning_proposal",
    "initialize_learning_registry",
    "list_active_rule_packs",
    "list_learning_proposals",
    "list_proposal_events",
    "resolve_learning_root",
    "submit_learning_proposal",
    "validate_learning_proposal",
    "_get_active_rule_pack_alias",
    "_get_promoted_rule_pack_by_proposal",
    "_get_promoted_rule_pack_by_revision",
    "_insert_promoted_rule_pack",
    "_next_revision",
    "_proposal_model_from_payload",
    "_record_state_event",
    "_set_proposal_activation",
    "_set_proposal_promotion",
    "_upsert_active_rule_pack_alias",
]
