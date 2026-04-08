#!/usr/bin/env python3
"""Execute a planned docapi batch and persist wave/target state."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


TERMINAL_TARGET_STATUSES = {"passed", "review", "failed", "skipped"}
FAILURE_STATUSES = {"fail", "failed", "error", "blocked"}
REVIEW_STATUSES = {"review"}


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def default_state_path(plan_path: Path, plan: dict[str, Any]) -> Path:
    output_dir = ((plan.get("defaults") or {}).get("output_dir")) if isinstance(plan.get("defaults"), dict) else None
    if output_dir:
        return Path(output_dir).expanduser().resolve() / "batch-execution-state.json"
    return plan_path.with_name(f"{plan_path.stem}.state.json")


def default_logs_dir(state_path: Path) -> Path:
    return state_path.parent / f"{state_path.stem}-logs"


def initial_state(plan_path: Path, plan: dict[str, Any]) -> dict[str, Any]:
    targets_by_index = {int(item["index"]): item for item in plan.get("targets", [])}
    waves_state = []
    for wave in plan.get("waves", []):
        target_states = []
        for target_ref in wave.get("targets", []):
            source = targets_by_index.get(int(target_ref["index"]), target_ref)
            target_states.append(
                {
                    "index": source.get("index"),
                    "mode": source.get("mode"),
                    "value": source.get("value"),
                    "label": source.get("label"),
                    "command": source.get("command"),
                    "status": "planned",
                    "started_at": None,
                    "completed_at": None,
                    "exit_code": None,
                    "run_dir": None,
                    "outcome": None,
                    "stdout_path": None,
                    "stderr_path": None,
                }
            )
        waves_state.append(
            {
                "wave": wave.get("wave"),
                "serial": bool(wave.get("serial", False)),
                "status": "planned",
                "started_at": None,
                "completed_at": None,
                "targets": target_states,
            }
        )

    return {
        "schema_version": 1,
        "plan_path": str(plan_path),
        "execution_root": plan.get("execution_root"),
        "status": "planned",
        "started_at": None,
        "completed_at": None,
        "updated_at": iso_timestamp(),
        "current_wave": None,
        "defaults": plan.get("defaults", {}),
        "waves": waves_state,
    }


def sanitize_for_filename(value: str) -> str:
    text = re.sub(r"[^0-9A-Za-z]+", "_", value).strip("_").lower()
    return text or "target"


def command_parts(target: dict[str, Any]) -> list[str]:
    raw_parts = target.get("command_parts")
    if isinstance(raw_parts, list) and raw_parts:
        return [str(part) for part in raw_parts]
    return shlex.split(str(target["command"]), posix=False)


def parse_run_dir(stdout: str) -> str | None:
    for line in stdout.splitlines():
        match = re.search(r"^(?:generate|run)(?:\s+run)?\s*:\s*(.+?)\s*$", line.strip())
        if match:
            return match.group(1)
    return None


def safe_json_status(path: Path, field: str = "status") -> str | None:
    if not path.exists():
        return None
    try:
        payload = load_json(path)
        value = payload.get(field)
        return str(value).strip() if value is not None and str(value).strip() else None
    except Exception:
        return "error"


def derive_outcome(run_dir: Path | None, exit_code: int) -> str:
    if exit_code != 0:
        return "failed"
    if run_dir is None or not run_dir.exists():
        return "review"

    manifest = run_dir / "manifest.json"
    if not manifest.exists():
        return "review"

    try:
        manifest_payload = load_json(manifest)
    except Exception:
        return "failed"

    pipeline = {
        str(item.get("name", "")).strip(): item.get("status")
        for item in manifest_payload.get("pipeline", [])
        if str(item.get("name", "")).strip()
    }

    review_status = safe_json_status(run_dir / "review_findings.json")
    statuses = [
        pipeline.get("approval_gate"),
        pipeline.get("postcheck_gate"),
        pipeline.get("workbook_validation"),
        review_status,
    ]

    normalized = {str(status).strip().lower() for status in statuses if status}
    if normalized & FAILURE_STATUSES:
        return "failed"
    if normalized & REVIEW_STATUSES:
        return "review"
    if pipeline.get("workbook_validation") is None:
        return "review"
    return "passed"


def target_log_paths(logs_dir: Path, wave_number: int, target: dict[str, Any]) -> tuple[Path, Path]:
    base = f"wave{wave_number:02d}-target{int(target['index']):02d}-{sanitize_for_filename(str(target['value']))}"
    return logs_dir / f"{base}.stdout.log", logs_dir / f"{base}.stderr.log"


def ensure_resumable_state(state: dict[str, Any]) -> None:
    for wave in state.get("waves", []):
        if wave.get("status") == "running":
            wave["status"] = "planned"
            wave["started_at"] = None
        for target in wave.get("targets", []):
            if target.get("status") == "running":
                target["status"] = "planned"
                target["started_at"] = None


def wave_status_from_targets(targets: list[dict[str, Any]]) -> str:
    statuses = {str(target.get("status", "")).strip().lower() for target in targets}
    if "failed" in statuses:
        return "failed"
    if "review" in statuses:
        return "review"
    if statuses and statuses.issubset({"passed", "skipped"}):
        return "passed"
    return "planned"


def overall_status(state: dict[str, Any]) -> str:
    wave_statuses = {str(wave.get("status", "")).strip().lower() for wave in state.get("waves", [])}
    if "failed" in wave_statuses:
        return "failed"
    if "review" in wave_statuses:
        return "review"
    if wave_statuses and wave_statuses.issubset({"passed", "skipped"}):
        return "completed"
    return "running"


def print_state_summary(state: dict[str, Any]) -> None:
    counts = {"passed": 0, "review": 0, "failed": 0, "skipped": 0, "planned": 0}
    for wave in state.get("waves", []):
        for target in wave.get("targets", []):
            status = str(target.get("status") or "planned").lower()
            counts[status] = counts.get(status, 0) + 1
    print(f"state_status: {state.get('status')}")
    print(
        "targets: "
        f"passed={counts.get('passed', 0)} "
        f"review={counts.get('review', 0)} "
        f"failed={counts.get('failed', 0)} "
        f"skipped={counts.get('skipped', 0)} "
        f"planned={counts.get('planned', 0)}"
    )


def execute_batch(plan_path: Path, state_path: Path, logs_dir: Path, *, resume: bool, stop_on_failure: bool) -> int:
    plan = load_json(plan_path)
    if state_path.exists() and resume:
        state = load_json(state_path)
        ensure_resumable_state(state)
    else:
        state = initial_state(plan_path, plan)

    execution_root = Path(str(plan["execution_root"])).expanduser().resolve()
    logs_dir.mkdir(parents=True, exist_ok=True)

    if state.get("started_at") is None:
        state["started_at"] = iso_timestamp()
    state["status"] = "running"
    state["updated_at"] = iso_timestamp()
    write_json(state_path, state)

    for wave in state.get("waves", []):
        wave_number = int(wave["wave"])
        remaining_targets = [
            target for target in wave.get("targets", [])
            if str(target.get("status", "")).lower() not in TERMINAL_TARGET_STATUSES
        ]
        if not remaining_targets:
            wave["status"] = wave_status_from_targets(wave.get("targets", []))
            continue

        wave["status"] = "running"
        wave["started_at"] = wave.get("started_at") or iso_timestamp()
        state["current_wave"] = wave_number
        state["updated_at"] = iso_timestamp()
        write_json(state_path, state)

        for target in wave.get("targets", []):
            if str(target.get("status", "")).lower() in TERMINAL_TARGET_STATUSES:
                continue

            stdout_path, stderr_path = target_log_paths(logs_dir, wave_number, target)
            parts = command_parts(target)

            target["status"] = "running"
            target["started_at"] = iso_timestamp()
            target["stdout_path"] = str(stdout_path)
            target["stderr_path"] = str(stderr_path)
            state["updated_at"] = iso_timestamp()
            write_json(state_path, state)

            result = subprocess.run(
                parts,
                cwd=execution_root,
                text=True,
                capture_output=True,
            )
            stdout_path.write_text(result.stdout or "", encoding="utf-8")
            stderr_path.write_text(result.stderr or "", encoding="utf-8")

            target["completed_at"] = iso_timestamp()
            target["exit_code"] = result.returncode
            detected_run_dir = parse_run_dir(result.stdout or "")
            if detected_run_dir:
                target["run_dir"] = detected_run_dir
            outcome = derive_outcome(Path(detected_run_dir).resolve() if detected_run_dir else None, result.returncode)
            target["outcome"] = outcome
            target["status"] = outcome
            state["updated_at"] = iso_timestamp()
            write_json(state_path, state)

            if outcome == "failed" and stop_on_failure:
                wave["status"] = "failed"
                wave["completed_at"] = iso_timestamp()
                state["status"] = "failed"
                state["completed_at"] = iso_timestamp()
                state["updated_at"] = iso_timestamp()
                write_json(state_path, state)
                print(f"stop_on_failure: wave {wave_number} target {target['index']} failed")
                print_state_summary(state)
                return 1

        wave["status"] = wave_status_from_targets(wave.get("targets", []))
        wave["completed_at"] = iso_timestamp()
        state["updated_at"] = iso_timestamp()
        write_json(state_path, state)

    state["status"] = overall_status(state)
    state["completed_at"] = iso_timestamp()
    state["updated_at"] = iso_timestamp()
    write_json(state_path, state)
    print_state_summary(state)
    return 1 if state["status"] == "failed" else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute a planned docapi batch and persist execution state.")
    parser.add_argument("plan_path", help="Path to batch-plan JSON")
    parser.add_argument("--state-path", help="Explicit execution state JSON path")
    parser.add_argument("--logs-dir", help="Directory for per-target stdout/stderr logs")
    parser.add_argument("--resume", action="store_true", help="Resume from an existing execution state file if present")
    parser.add_argument("--stop-on-failure", action="store_true", help="Stop after the first failed target")
    args = parser.parse_args()

    plan_path = Path(args.plan_path).expanduser().resolve()
    plan = load_json(plan_path)
    state_path = Path(args.state_path).expanduser().resolve() if args.state_path else default_state_path(plan_path, plan)
    logs_dir = Path(args.logs_dir).expanduser().resolve() if args.logs_dir else default_logs_dir(state_path)

    return execute_batch(plan_path, state_path, logs_dir, resume=args.resume, stop_on_failure=args.stop_on_failure)


if __name__ == "__main__":
    raise SystemExit(main())
