from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORK_ITEM_STATUS_CHOICES = {"ready", "in_progress", "completed", "blocked"}
ACTION_OWNER_MAP = {
    "update_writer_rules": ("writer", "writer_hardening"),
    "tighten_gate_rules": ("gate", "gate_hardening"),
    "add_regression_coverage": ("regression", "regression_coverage"),
    "repair_current_run_only": ("operator", "current_run_repair"),
}


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _slug(value: str) -> str:
    lowered = "".join(ch.lower() if ch.isalnum() else "-" for ch in value.strip())
    collapsed = "-".join(chunk for chunk in lowered.split("-") if chunk)
    return collapsed or "work-item"


def default_work_items_dir() -> Path:
    return (Path.cwd() / "feedback" / "work-items").resolve()


def iter_classifications(input_path: Path) -> list[tuple[Path, dict[str, Any]]]:
    if input_path.is_file():
        payload = load_json(input_path)
        if isinstance(payload.get("classifications"), list):
            return [
                (input_path, entry)
                for entry in payload["classifications"]
                if isinstance(entry, dict)
            ]
        return [(input_path, payload)]

    records: list[tuple[Path, dict[str, Any]]] = []
    for child in sorted(input_path.glob("*.json")):
        payload = load_json(child)
        if isinstance(payload.get("classifications"), list):
            records.extend(
                (child, entry)
                for entry in payload["classifications"]
                if isinstance(entry, dict)
            )
        else:
            records.append((child, payload))
    return records


def _source_feedback_record(classification: dict[str, Any]) -> dict[str, Any]:
    source = classification.get("source")
    if not source:
        return {}
    source_path = Path(str(source)).expanduser().resolve()
    if not source_path.exists():
        return {}
    try:
        return load_json(source_path)
    except Exception:
        return {}


def build_work_item(
    classification: dict[str, Any],
    *,
    source_path: Path,
    existing_path: Path | None = None,
) -> dict[str, Any]:
    feedback_id = str(classification.get("feedback_id") or "").strip()
    action = str(classification.get("recommended_action") or classification.get("action") or "").strip()
    if not feedback_id:
        raise ValueError("Classification payload is missing feedback_id.")
    if action not in ACTION_OWNER_MAP:
        raise ValueError(f"Unsupported recommended_action: {action}")

    owner, category = ACTION_OWNER_MAP[action]
    feedback_record = _source_feedback_record(classification)
    now = iso_timestamp()
    existing: dict[str, Any] = {}
    if existing_path and existing_path.exists():
        existing = load_json(existing_path)

    targets: list[str] = []
    if action == "update_writer_rules":
        targets = list(classification.get("writer_targets") or [])
    elif action == "tighten_gate_rules":
        targets = list(classification.get("gate_targets") or [])

    return {
        "work_item_id": existing.get("work_item_id") or f"{feedback_id}--{_slug(action)}",
        "feedback_id": feedback_id,
        "recommended_action": action,
        "category": category,
        "owner": owner,
        "status": existing.get("status") or "ready",
        "created_at": existing.get("created_at") or now,
        "updated_at": now,
        "source_classification_path": str(source_path),
        "source_feedback_path": classification.get("source"),
        "primary_owner": classification.get("primary_owner"),
        "targets": targets,
        "rationale": list(classification.get("rationale") or []),
        "scope": feedback_record.get("scope"),
        "severity": feedback_record.get("severity"),
        "issue_type": feedback_record.get("issue_type"),
        "run_dir": feedback_record.get("run_dir"),
        "artifact": feedback_record.get("artifact"),
        "sheet": feedback_record.get("sheet"),
        "cell": feedback_record.get("cell"),
        "summary": {
            "actual": feedback_record.get("actual"),
            "expected": feedback_record.get("expected"),
            "comment": feedback_record.get("comment"),
        },
    }


def create_work_items(input_path: Path, *, work_items_dir: Path) -> dict[str, Any]:
    created: list[dict[str, Any]] = []
    for source_path, classification in iter_classifications(input_path):
        actions = list(classification.get("recommended_actions") or [])
        if not actions:
            actions = ["repair_current_run_only"]
        for action in actions:
            enriched = dict(classification)
            enriched["recommended_action"] = action
            work_item_id = f"{classification.get('feedback_id')}--{_slug(action)}"
            target_path = work_items_dir / f"{work_item_id}.json"
            payload = build_work_item(enriched, source_path=source_path, existing_path=target_path)
            write_json(target_path, payload)
            created.append(payload)

    counts: dict[str, int] = {}
    for item in created:
        status = str(item.get("status") or "ready")
        counts[status] = counts.get(status, 0) + 1

    return {
        "input_path": str(input_path),
        "work_items_dir": str(work_items_dir),
        "count": len(created),
        "counts": counts,
        "items": created,
    }


def list_work_items(
    work_items_dir: Path,
    *,
    status_filter: str | None = None,
    owner_filter: str | None = None,
) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    for child in sorted(work_items_dir.glob("*.json")):
        payload = load_json(child)
        status = str(payload.get("status") or "ready")
        owner = str(payload.get("owner") or "")
        if status_filter and status != status_filter:
            continue
        if owner_filter and owner != owner_filter:
            continue
        items.append(payload)

    counts: dict[str, int] = {}
    for item in items:
        status = str(item.get("status") or "ready")
        counts[status] = counts.get(status, 0) + 1

    return {
        "work_items_dir": str(work_items_dir),
        "count": len(items),
        "counts": counts,
        "items": items,
    }


def update_work_item_status(work_items_dir: Path, work_item_id: str, status: str) -> dict[str, Any]:
    if status not in WORK_ITEM_STATUS_CHOICES:
        raise ValueError(f"Unsupported status: {status}")
    item_path = work_items_dir / f"{work_item_id}.json"
    if not item_path.exists():
        raise ValueError(f"Work item not found: {work_item_id}")
    payload = load_json(item_path)
    payload["status"] = status
    payload["updated_at"] = iso_timestamp()
    write_json(item_path, payload)
    return payload


def print_text(payload: dict[str, Any], *, mode: str) -> None:
    if mode == "create":
        print(f"work_items_dir: {payload['work_items_dir']}")
        print(f"created: {payload['count']}")
        for item in payload.get("items", []):
            print(
                f"- [{item.get('status')}] {item.get('work_item_id')} "
                f"owner={item.get('owner')} action={item.get('recommended_action')}"
            )
        return
    if mode == "list":
        print(f"work_items_dir: {payload['work_items_dir']}")
        print(f"count: {payload['count']}")
        for item in payload.get("items", []):
            print(
                f"- [{item.get('status')}] {item.get('work_item_id')} "
                f"owner={item.get('owner')} issue={item.get('issue_type')}"
            )
        return
    print(
        f"updated: {payload.get('work_item_id')} "
        f"status={payload.get('status')} owner={payload.get('owner')}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Create and track deterministic hardening work items from classified feedback.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser("create", help="Create work items from classification JSON")
    create_parser.add_argument("input_path", help="Classification JSON file or directory")
    create_parser.add_argument("--work-items-dir", default=str(default_work_items_dir()), help="Directory for work item JSON files")
    create_parser.add_argument("--format", choices=["text", "json"], default="text")

    list_parser = subparsers.add_parser("list", help="List queued work items")
    list_parser.add_argument("--work-items-dir", default=str(default_work_items_dir()), help="Directory for work item JSON files")
    list_parser.add_argument("--status", choices=sorted(WORK_ITEM_STATUS_CHOICES))
    list_parser.add_argument("--owner", choices=["writer", "gate", "regression", "operator"])
    list_parser.add_argument("--format", choices=["text", "json"], default="text")

    update_parser = subparsers.add_parser("update-status", help="Update work item status")
    update_parser.add_argument("work_item_id", help="Work item ID")
    update_parser.add_argument("--status", required=True, choices=sorted(WORK_ITEM_STATUS_CHOICES))
    update_parser.add_argument("--work-items-dir", default=str(default_work_items_dir()), help="Directory for work item JSON files")
    update_parser.add_argument("--format", choices=["text", "json"], default="text")

    args = parser.parse_args()

    if args.command == "create":
        payload = create_work_items(
            Path(args.input_path).expanduser().resolve(),
            work_items_dir=Path(args.work_items_dir).expanduser().resolve(),
        )
        if args.format == "json":
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print_text(payload, mode="create")
        return 0

    if args.command == "list":
        payload = list_work_items(
            Path(args.work_items_dir).expanduser().resolve(),
            status_filter=args.status,
            owner_filter=args.owner,
        )
        if args.format == "json":
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print_text(payload, mode="list")
        return 0

    payload = update_work_item_status(
        Path(args.work_items_dir).expanduser().resolve(),
        args.work_item_id,
        args.status,
    )
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print_text(payload, mode="update")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
