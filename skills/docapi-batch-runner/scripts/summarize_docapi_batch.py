#!/usr/bin/env python3
"""Summarize docapi run directories under a shared output root."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def pipeline_map(manifest: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for item in manifest.get("pipeline", []):
        name = str(item.get("name", "")).strip()
        if name:
            result[name] = item.get("status")
    return result


def safe_review_status(run_dir: Path) -> str | None:
    path = run_dir / "review_findings.json"
    if not path.exists():
        return None
    try:
        return str(load_json(path).get("status") or "").strip() or None
    except Exception:
        return "error"


def safe_repair_count(run_dir: Path) -> int:
    path = run_dir / "repair_report.json"
    if not path.exists():
        return 0
    try:
        report = load_json(path)
        return len(report.get("applied_repairs", []))
    except Exception:
        return 0


def safe_published_output(run_dir: Path) -> str | None:
    path = run_dir / "export.json"
    if not path.exists():
        return None
    try:
        report = load_json(path)
        return report.get("published_output_path") or report.get("output_path")
    except Exception:
        return None


def derive_overall_status(
    *,
    approval_gate: str | None,
    postcheck_gate: str | None,
    workbook_validation: str | None,
    review_status: str | None,
) -> str:
    failure_statuses = {"fail", "error", "blocked"}
    review_statuses = {"review"}

    if approval_gate in failure_statuses:
        return "fail"
    if postcheck_gate in failure_statuses:
        return "fail"
    if workbook_validation in failure_statuses:
        return "fail"
    if review_status in failure_statuses:
        return "fail"

    if approval_gate in review_statuses:
        return "review"
    if postcheck_gate in review_statuses:
        return "review"
    if workbook_validation in review_statuses:
        return "review"
    if review_status in review_statuses:
        return "review"
    if workbook_validation is None:
        return "review"
    if postcheck_gate is None:
        return "review"
    return "pass"


def summarize_run(run_dir: Path) -> dict[str, Any]:
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        return {
            "run_dir": str(run_dir),
            "overall_status": "fail",
            "error": "manifest.json not found",
        }

    try:
        manifest = load_json(manifest_path)
    except Exception as exc:
        return {
            "run_dir": str(run_dir),
            "overall_status": "fail",
            "error": f"manifest.json unreadable: {exc}",
        }

    selected_api = manifest.get("selected_api", {}) or {}
    pipeline = pipeline_map(manifest)
    warnings = manifest.get("warnings", []) or []
    review_status = safe_review_status(run_dir)
    repair_count = safe_repair_count(run_dir)

    approval_gate = pipeline.get("approval_gate")
    postcheck_gate = pipeline.get("postcheck_gate")
    workbook_validation = pipeline.get("workbook_validation")
    overall_status = derive_overall_status(
        approval_gate=approval_gate if isinstance(approval_gate, str) else None,
        postcheck_gate=postcheck_gate if isinstance(postcheck_gate, str) else None,
        workbook_validation=workbook_validation if isinstance(workbook_validation, str) else None,
        review_status=review_status,
    )

    return {
        "run_dir": str(run_dir),
        "api_id": selected_api.get("id"),
        "api_path": selected_api.get("path"),
        "started_at": manifest.get("started_at"),
        "completed_at": manifest.get("completed_at"),
        "engine": manifest.get("engine"),
        "provider": (manifest.get("provider") or {}).get("name"),
        "published_output_path": safe_published_output(run_dir),
        "approval_gate": approval_gate,
        "postcheck_gate": postcheck_gate,
        "workbook_validation": workbook_validation,
        "review_status": review_status,
        "repair_count": repair_count,
        "warning_count": len(warnings),
        "overall_status": overall_status,
    }


def collect_runs(output_root: Path) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for child in sorted(output_root.iterdir()):
        if child.is_dir() and (
            (child / "manifest.json").exists()
            or (child / "export.json").exists()
            or (child / "scan.json").exists()
        ):
            runs.append(summarize_run(child))
    return runs


def build_summary(output_root: Path) -> dict[str, Any]:
    runs = collect_runs(output_root)
    counts = {"pass": 0, "review": 0, "fail": 0}
    for run in runs:
        status = str(run.get("overall_status") or "fail")
        counts[status] = counts.get(status, 0) + 1

    return {
        "output_root": str(output_root),
        "total_runs": len(runs),
        "counts": counts,
        "runs": runs,
    }


def merge_execution_state(summary: dict[str, Any], execution_state_path: Path) -> dict[str, Any]:
    state = load_json(execution_state_path)
    by_run_dir = {}
    unmatched_targets = []

    for wave in state.get("waves", []):
        wave_number = wave.get("wave")
        for target in wave.get("targets", []):
            target_info = {
                "batch_wave": wave_number,
                "batch_target_status": target.get("status"),
                "batch_target_outcome": target.get("outcome"),
                "batch_target_value": target.get("value"),
                "batch_target_mode": target.get("mode"),
                "batch_state_path": str(execution_state_path),
            }
            run_dir = target.get("run_dir")
            if run_dir:
                by_run_dir[str(Path(run_dir).resolve())] = target_info
            else:
                unmatched_targets.append(target_info)

    for run in summary.get("runs", []):
        info = by_run_dir.get(str(Path(run["run_dir"]).resolve()))
        if info:
            run.update(info)

    summary["execution_state"] = {
        "path": str(execution_state_path),
        "status": state.get("status"),
        "current_wave": state.get("current_wave"),
        "unmatched_targets": unmatched_targets,
    }
    return summary


def print_text(summary: dict[str, Any]) -> None:
    print(f"output_root: {summary['output_root']}")
    print(f"total_runs: {summary['total_runs']}")
    counts = summary["counts"]
    print(
        "counts: "
        f"pass={counts.get('pass', 0)} "
        f"review={counts.get('review', 0)} "
        f"fail={counts.get('fail', 0)}"
    )
    print("")
    for run in summary["runs"]:
        api_path = run.get("api_path") or run.get("api_id") or "-"
        print(
            f"[{run.get('overall_status', 'fail')}] "
            f"{api_path} | "
            f"validation={run.get('workbook_validation') or '-'} "
            f"approval={run.get('approval_gate') or '-'} "
            f"postcheck={run.get('postcheck_gate') or '-'} "
            f"review={run.get('review_status') or '-'} "
            f"repairs={run.get('repair_count', 0)}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize docapi run directories under an output root.")
    parser.add_argument("output_root", help="Directory containing docapi run folders")
    parser.add_argument("--output-json", help="Optional path to save the summary JSON")
    parser.add_argument("--execution-state", help="Optional execution state JSON to merge into the summary")
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Console output format",
    )
    args = parser.parse_args()

    output_root = Path(args.output_root).expanduser().resolve()
    if not output_root.exists() or not output_root.is_dir():
        print(f"output root not found: {output_root}", file=sys.stderr)
        return 1

    summary = build_summary(output_root)
    if args.execution_state:
        summary = merge_execution_state(summary, Path(args.execution_state).expanduser().resolve())

    if args.output_json:
        output_path = Path(args.output_json).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.format == "json":
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print_text(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
