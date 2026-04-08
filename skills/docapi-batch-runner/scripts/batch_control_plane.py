#!/usr/bin/env python3
"""Build a shared control-plane view for a docapi batch."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


TERMINAL_EXECUTION_STATUSES = {"passed", "review", "failed", "skipped"}
FAILURE_STATUSES = {"fail", "failed", "error", "blocked"}
REVIEW_STATUSES = {"review"}


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pipeline_map(manifest: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for item in manifest.get("pipeline", []):
        name = str(item.get("name", "")).strip()
        if name:
            result[name] = item.get("status")
    return result


def default_output_root(plan_path: Path, plan: dict[str, Any]) -> Path:
    output_dir = ((plan.get("defaults") or {}).get("output_dir")) if isinstance(plan.get("defaults"), dict) else None
    if output_dir:
        return Path(output_dir).expanduser().resolve()
    return plan_path.parent


def default_execution_state_path(plan_path: Path, plan: dict[str, Any]) -> Path:
    return default_output_root(plan_path, plan) / "batch-execution-state.json"


def default_control_plane_path(plan_path: Path, plan: dict[str, Any]) -> Path:
    return default_output_root(plan_path, plan) / "batch-control-plane.json"


def safe_load(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return load_json(path)
    except Exception:
        return None


def safe_json_status(path: Path, field: str = "status") -> str | None:
    payload = safe_load(path)
    if not payload:
        return None
    value = payload.get(field)
    return str(value).strip() if value is not None and str(value).strip() else None


def parse_run_dir_from_stdout(stdout: str) -> str | None:
    for line in stdout.splitlines():
        match = re.search(r"^(?:generate|run)(?:\s+run)?\s*:\s*(.+?)\s*$", line.strip())
        if match:
            return match.group(1)
    return None


def safe_review_payload(run_dir: Path) -> dict[str, Any] | None:
    return safe_load(run_dir / "review_findings.json")


def safe_repair_payload(run_dir: Path) -> dict[str, Any] | None:
    return safe_load(run_dir / "repair_report.json")


def derive_overall_status(stage_statuses: dict[str, str]) -> str:
    values = {str(value).strip().lower() for value in stage_statuses.values() if value}
    if values & FAILURE_STATUSES:
        return "failed"
    if values & REVIEW_STATUSES:
        return "review"
    if "passed" in values or "completed" in values:
        return "passed"
    if "running" in values:
        return "running"
    if "ready" in values:
        return "ready"
    return "not_started"


def stage_payload(status: str, **extra: Any) -> dict[str, Any]:
    payload = {"status": status}
    for key, value in extra.items():
        if value is not None:
            payload[key] = value
    return payload


def manifest_stage(pipeline: dict[str, Any], name: str) -> dict[str, Any]:
    status = pipeline.get(name)
    if not status:
        return stage_payload("not_started")
    normalized = "failed" if str(status).strip().lower() in FAILURE_STATUSES else str(status).strip().lower()
    return stage_payload(normalized, pipeline_status=status)


def review_stage(run_dir: Path) -> dict[str, Any]:
    payload = safe_review_payload(run_dir)
    if not payload:
        return stage_payload("not_started")
    status = str(payload.get("status") or "completed").strip().lower() or "completed"
    findings = payload.get("findings") or []
    return stage_payload(status, findings_count=len(findings), report_path=str(run_dir / "review_findings.json"))


def repair_stage(run_dir: Path) -> dict[str, Any]:
    payload = safe_repair_payload(run_dir)
    if not payload:
        return stage_payload("not_started")
    applied = payload.get("applied_repairs") or []
    status = "completed" if payload else "not_started"
    if applied:
        status = "passed"
    return stage_payload(status, applied_repairs=len(applied), report_path=str(run_dir / "repair_report.json"))


def workbook_validation_stage(run_dir: Path) -> dict[str, Any]:
    report_path = run_dir / "workbook_validation.json"
    status = safe_json_status(report_path)
    if not status:
        return stage_payload("missing")
    normalized = "failed" if status in FAILURE_STATUSES else status.lower()
    return stage_payload(normalized, report_path=str(report_path))


def gate_stage(run_dir: Path, name: str) -> dict[str, Any]:
    report_path = run_dir / f"{name}.json"
    status = safe_json_status(report_path)
    if not status:
        return stage_payload("missing")
    normalized = "failed" if status in FAILURE_STATUSES else status.lower()
    return stage_payload(normalized, report_path=str(report_path))


def infer_run_dir_from_execution_target(execution_target: dict[str, Any] | None) -> Path | None:
    if not execution_target:
        return None
    run_dir = execution_target.get("run_dir")
    if run_dir:
        candidate = Path(str(run_dir)).expanduser().resolve()
        if candidate.exists():
            return candidate

    stdout_path = execution_target.get("stdout_path")
    if stdout_path:
        path = Path(str(stdout_path)).expanduser().resolve()
        if path.exists():
            parsed = parse_run_dir_from_stdout(path.read_text(encoding="utf-8", errors="ignore"))
            if parsed:
                candidate = Path(parsed).expanduser().resolve()
                if candidate.exists():
                    return candidate
    return None


def build_target_record(
    target: dict[str, Any],
    *,
    execution_target: dict[str, Any] | None,
    output_root: Path,
) -> dict[str, Any]:
    execution_status = "ready"
    run_dir_path: Path | None = None
    if execution_target:
        execution_status = str(execution_target.get("status") or "not_started").strip().lower() or "not_started"
        run_dir_path = infer_run_dir_from_execution_target(execution_target)

    planning = stage_payload("ready", command=target.get("command"))
    execution = stage_payload(
        execution_status,
        wave=execution_target.get("wave") if execution_target else None,
        exit_code=execution_target.get("exit_code") if execution_target else None,
        stdout_path=execution_target.get("stdout_path") if execution_target else None,
        stderr_path=execution_target.get("stderr_path") if execution_target else None,
    )

    manifest_payload = safe_load(run_dir_path / "manifest.json") if run_dir_path else None
    pipeline = pipeline_map(manifest_payload or {})
    selected_api = (manifest_payload or {}).get("selected_api", {}) or {}
    export_payload = safe_load(run_dir_path / "export.json") if run_dir_path else None

    if run_dir_path and run_dir_path.exists():
        workbook_validation = workbook_validation_stage(run_dir_path)
        approval_gate = gate_stage(run_dir_path, "approval_gate")
        postcheck_gate = gate_stage(run_dir_path, "postcheck_gate")
        review = review_stage(run_dir_path)
        repair = repair_stage(run_dir_path)
    else:
        workbook_validation = stage_payload("missing")
        approval_gate = stage_payload("missing")
        postcheck_gate = stage_payload("missing")
        review = stage_payload("not_started")
        repair = stage_payload("not_started")

    summary_ready_status = "not_started"
    if execution_status in TERMINAL_EXECUTION_STATUSES:
        if any(stage["status"] == "failed" for stage in (workbook_validation, approval_gate, postcheck_gate)):
            summary_ready_status = "failed"
        elif any(stage["status"] == "review" for stage in (workbook_validation, approval_gate, postcheck_gate, review)):
            summary_ready_status = "review"
        elif run_dir_path and run_dir_path.exists():
            summary_ready_status = "passed"
        else:
            summary_ready_status = "missing"
    elif execution_status == "running":
        summary_ready_status = "running"
    elif execution_status in {"ready", "planned", "not_started"}:
        summary_ready_status = "not_started"

    stages = {
        "scan": manifest_stage(pipeline, "scan"),
        "analysis": manifest_stage(pipeline, "analysis"),
        "draft": manifest_stage(pipeline, "draft"),
        "export": manifest_stage(pipeline, "export"),
        "planning": planning,
        "execution": execution,
        "workbook_validation": workbook_validation,
        "approval_gate": approval_gate,
        "postcheck_gate": postcheck_gate,
        "review": review,
        "repair": repair,
        "summary_ready": stage_payload(summary_ready_status),
    }

    overall_status = derive_overall_status({name: payload["status"] for name, payload in stages.items()})
    if summary_ready_status in {"review", "failed"}:
        overall_status = summary_ready_status

    return {
        "index": target.get("index"),
        "mode": target.get("mode"),
        "value": target.get("value"),
        "label": target.get("label"),
        "run_dir": str(run_dir_path) if run_dir_path else None,
        "api_id": selected_api.get("id"),
        "api_path": selected_api.get("path"),
        "published_output_path": (
            (export_payload or {}).get("published_output_path")
            or (export_payload or {}).get("output_path")
        ),
        "overall_status": overall_status,
        "pipeline": pipeline,
        "stages": stages,
    }


def execution_index(execution_state: dict[str, Any] | None) -> dict[int, dict[str, Any]]:
    if not execution_state:
        return {}
    indexed: dict[int, dict[str, Any]] = {}
    for wave in execution_state.get("waves", []):
        wave_number = wave.get("wave")
        for target in wave.get("targets", []):
            cloned = dict(target)
            cloned["wave"] = wave_number
            indexed[int(target["index"])] = cloned
    return indexed


def build_control_plane(plan_path: Path, *, execution_state_path: Path | None, output_root: Path | None) -> dict[str, Any]:
    plan = load_json(plan_path)
    resolved_output_root = output_root or default_output_root(plan_path, plan)
    resolved_execution_state = execution_state_path or default_execution_state_path(plan_path, plan)
    execution_state = safe_load(resolved_execution_state)
    indexed_execution = execution_index(execution_state)

    targets = [
        build_target_record(
            target,
            execution_target=indexed_execution.get(int(target["index"])),
            output_root=resolved_output_root,
        )
        for target in plan.get("targets", [])
    ]

    counts = {"not_started": 0, "ready": 0, "running": 0, "passed": 0, "review": 0, "failed": 0}
    for target in targets:
        status = str(target.get("overall_status") or "not_started").lower()
        counts[status] = counts.get(status, 0) + 1

    batch_status = "not_started"
    if counts.get("failed", 0):
        batch_status = "failed"
    elif counts.get("review", 0):
        batch_status = "review"
    elif counts.get("running", 0):
        batch_status = "running"
    elif counts.get("passed", 0) == len(targets) and targets:
        batch_status = "passed"
    elif counts.get("ready", 0) or counts.get("not_started", 0):
        batch_status = "ready"

    return {
        "schema_version": 1,
        "generated_at": iso_timestamp(),
        "plan_path": str(plan_path),
        "execution_state_path": str(resolved_execution_state),
        "output_root": str(resolved_output_root),
        "batch_status": batch_status,
        "counts": counts,
        "targets": targets,
    }


def print_text(control_plane: dict[str, Any]) -> None:
    print(f"batch_status: {control_plane['batch_status']}")
    print(f"targets: {len(control_plane.get('targets', []))}")
    counts = control_plane.get("counts", {})
    print(
        "counts: "
        f"passed={counts.get('passed', 0)} "
        f"review={counts.get('review', 0)} "
        f"failed={counts.get('failed', 0)} "
        f"running={counts.get('running', 0)} "
        f"ready={counts.get('ready', 0)}"
    )
    print("")
    for target in control_plane.get("targets", []):
        stages = target.get("stages", {})
        print(
            f"[{target.get('overall_status', 'not_started')}] "
            f"{target.get('value')} | "
            f"scan={stages.get('scan', {}).get('status', '-')} "
            f"draft={stages.get('draft', {}).get('status', '-')} "
            f"exec={stages.get('execution', {}).get('status', '-')} "
            f"validation={stages.get('workbook_validation', {}).get('status', '-')} "
            f"approval={stages.get('approval_gate', {}).get('status', '-')} "
            f"postcheck={stages.get('postcheck_gate', {}).get('status', '-')} "
            f"review={stages.get('review', {}).get('status', '-')} "
            f"repair={stages.get('repair', {}).get('status', '-')}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a shared control-plane view for a docapi batch.")
    parser.add_argument("plan_path", help="Path to batch-plan JSON")
    parser.add_argument("--execution-state", help="Optional execution state JSON path")
    parser.add_argument("--output-root", help="Optional output root for run directories")
    parser.add_argument("--output-json", help="Optional output path for batch-control-plane.json")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    plan_path = Path(args.plan_path).expanduser().resolve()
    if not plan_path.exists():
        print(f"plan not found: {plan_path}", file=sys.stderr)
        return 1

    plan = load_json(plan_path)
    control_plane = build_control_plane(
        plan_path,
        execution_state_path=Path(args.execution_state).expanduser().resolve() if args.execution_state else None,
        output_root=Path(args.output_root).expanduser().resolve() if args.output_root else None,
    )

    output_path = (
        Path(args.output_json).expanduser().resolve()
        if args.output_json
        else default_control_plane_path(plan_path, plan)
    )
    write_json(output_path, control_plane)

    if args.format == "json":
        print(json.dumps(control_plane, ensure_ascii=False, indent=2))
    else:
        print_text(control_plane)
        print(f"control_plane_path: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
