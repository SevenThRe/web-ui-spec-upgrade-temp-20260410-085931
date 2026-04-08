#!/usr/bin/env python3
"""Route batch targets to stage owners using the control-plane view."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_STAGE_OWNERS = {
    "scan": "inventory_scope",
    "analysis": "inventory_scope",
    "draft": "writer",
    "export": "writer",
    "workbook_validation": "quality_gate",
    "approval_gate": "trust_gate",
    "postcheck_gate": "quality_gate",
    "review": "reviewer",
    "repair": "repairer",
}


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stage_status(target: dict[str, Any], stage: str) -> str:
    return str(((target.get("stages") or {}).get(stage) or {}).get("status") or "not_started").strip().lower()


def stage_owner_map(assignments_path: Path | None) -> dict[str, str]:
    owners = dict(DEFAULT_STAGE_OWNERS)
    if not assignments_path:
        return owners
    payload = load_json(assignments_path)
    for key, value in payload.items():
        if value:
            owners[str(key).strip()] = str(value).strip()
    return owners


def handoff_artifacts(target: dict[str, Any]) -> list[str]:
    artifacts: list[str] = []
    run_dir = target.get("run_dir")
    if run_dir:
        run_dir_path = Path(str(run_dir)).expanduser().resolve()
        for name in (
            "manifest.json",
            "workbook_validation.json",
            "approval_gate.json",
            "postcheck_gate.json",
            "review_findings.json",
            "repair_report.json",
        ):
            path = run_dir_path / name
            if path.exists():
                artifacts.append(str(path))
    if target.get("published_output_path"):
        artifacts.append(str(target["published_output_path"]))
    return artifacts


def current_stage(target: dict[str, Any]) -> str:
    execution = stage_status(target, "execution")
    scan = stage_status(target, "scan")
    analysis = stage_status(target, "analysis")
    draft = stage_status(target, "draft")
    review = stage_status(target, "review")
    repair = stage_status(target, "repair")
    workbook_validation = stage_status(target, "workbook_validation")
    approval_gate = stage_status(target, "approval_gate")
    postcheck_gate = stage_status(target, "postcheck_gate")

    if execution in {"ready", "not_started"} and scan == "not_started":
        return "scan"
    if execution in {"ready", "not_started"} and scan in {"passed", "completed"} and analysis == "not_started":
        return "analysis"
    if execution in {"ready", "not_started"} and analysis in {"passed", "completed"} and draft == "not_started":
        return "draft"

    if review in {"review", "failed"}:
        return "repair"
    if approval_gate in {"review", "failed"} or postcheck_gate in {"review", "failed"} or workbook_validation in {"review", "failed"}:
        return "review"

    if repair in {"passed", "completed"}:
        return "review"

    if target.get("overall_status") == "passed":
        return "complete"
    if execution == "running":
        return "execution"
    return "monitor"


def next_stage_for(current: str) -> str | None:
    transitions = {
        "scan": "analysis",
        "analysis": "draft",
        "draft": "review",
        "review": "repair",
        "repair": "review",
    }
    return transitions.get(current)


def build_workflow(control_plane: dict[str, Any], *, owners: dict[str, str]) -> dict[str, Any]:
    targets = []
    owner_queues: dict[str, list[dict[str, Any]]] = {}

    for target in control_plane.get("targets", []):
        current = current_stage(target)
        owner = owners.get(current)
        next_stage = next_stage_for(current)
        next_owner = owners.get(next_stage) if next_stage else None
        actionable = current not in {"complete", "monitor", "execution"}
        record = {
            "index": target.get("index"),
            "label": target.get("label"),
            "mode": target.get("mode"),
            "value": target.get("value"),
            "api_id": target.get("api_id"),
            "api_path": target.get("api_path"),
            "run_dir": target.get("run_dir"),
            "overall_status": target.get("overall_status"),
            "current_stage": current,
            "current_owner": owner,
            "next_stage": next_stage,
            "next_owner": next_owner,
            "actionable": actionable,
            "handoff_artifacts": handoff_artifacts(target),
        }
        targets.append(record)

        if actionable and owner:
            owner_queues.setdefault(owner, []).append(
                {
                    "index": target.get("index"),
                    "value": target.get("value"),
                    "api_path": target.get("api_path"),
                    "current_stage": current,
                    "overall_status": target.get("overall_status"),
                }
            )

    return {
        "schema_version": 1,
        "generated_at": iso_timestamp(),
        "control_plane_path": control_plane.get("control_plane_path"),
        "batch_status": control_plane.get("batch_status"),
        "stage_owners": owners,
        "owner_queues": owner_queues,
        "targets": targets,
    }


def print_text(workflow: dict[str, Any]) -> None:
    print(f"batch_status: {workflow.get('batch_status')}")
    print("")
    for owner, queue in sorted((workflow.get("owner_queues") or {}).items()):
        print(f"{owner}: {len(queue)} target(s)")
        for item in queue:
            print(
                f"  - [{item.get('current_stage')}] "
                f"{item.get('api_path') or item.get('value')} | "
                f"status={item.get('overall_status')}"
            )
        print("")


def main() -> int:
    parser = argparse.ArgumentParser(description="Route batch targets to stage owners using the control-plane view.")
    parser.add_argument("control_plane_path", help="Path to batch-control-plane.json")
    parser.add_argument("--assignments-json", help="Optional JSON file overriding default stage owners")
    parser.add_argument("--output-json", help="Optional path to save batch-stage-workflow.json")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    control_plane_path = Path(args.control_plane_path).expanduser().resolve()
    control_plane = load_json(control_plane_path)
    control_plane["control_plane_path"] = str(control_plane_path)
    owners = stage_owner_map(Path(args.assignments_json).expanduser().resolve() if args.assignments_json else None)
    workflow = build_workflow(control_plane, owners=owners)

    output_path = (
        Path(args.output_json).expanduser().resolve()
        if args.output_json
        else control_plane_path.with_name("batch-stage-workflow.json")
    )
    write_json(output_path, workflow)

    if args.format == "json":
        print(json.dumps(workflow, ensure_ascii=False, indent=2))
    else:
        print_text(workflow)
        print(f"stage_workflow_path: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
