#!/usr/bin/env python3
"""Normalize user feedback about generated docapi workbooks into a structured record."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ISSUE_TYPES = {
    "layout",
    "mapping",
    "hierarchy",
    "naming",
    "sequence",
    "processing_detail",
    "evidence_mismatch",
    "missing_content",
    "extra_content",
}
SEVERITIES = {"low", "medium", "high", "critical"}
SCOPES = {"single", "family", "global"}


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def slugify(value: str, *, fallback: str) -> str:
    lowered = value.strip().lower()
    lowered = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
    return lowered or fallback


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_manifest_context(run_dir: Path) -> dict[str, Any]:
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        return {}

    manifest = load_json(manifest_path)
    pipeline_map = {
        str(item.get("name", "")).strip(): item.get("status")
        for item in manifest.get("pipeline", [])
        if str(item.get("name", "")).strip()
    }
    selected_api = manifest.get("selected_api", {}) or {}
    return {
        "manifest_path": str(manifest_path),
        "api_id": selected_api.get("id"),
        "api_path": selected_api.get("path"),
        "engine": manifest.get("engine"),
        "provider": (manifest.get("provider") or {}).get("name"),
        "approval_gate": pipeline_map.get("approval_gate"),
        "postcheck_gate": pipeline_map.get("postcheck_gate"),
        "workbook_validation": pipeline_map.get("workbook_validation"),
        "review_status": _safe_report_status(run_dir / "review_findings.json"),
        "repair_count": _safe_repair_count(run_dir / "repair_report.json"),
    }


def _safe_report_status(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        return str(load_json(path).get("status") or "").strip() or None
    except Exception:
        return "error"


def _safe_repair_count(path: Path) -> int:
    if not path.exists():
        return 0
    try:
        return len(load_json(path).get("applied_repairs", []))
    except Exception:
        return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest structured user feedback for a generated docapi workbook.")
    parser.add_argument("--feedback-json", help="Optional JSON file to seed the feedback record")
    parser.add_argument("--run-dir", help="Existing docapi run directory")
    parser.add_argument("--artifact", default="api_spec.xlsx", help="Artifact name or path inside the run context")
    parser.add_argument("--sheet", help="Workbook sheet name")
    parser.add_argument("--cell", help="Workbook cell coordinate")
    parser.add_argument("--issue-type", choices=sorted(ISSUE_TYPES), required=False, help="Feedback category")
    parser.add_argument("--severity", choices=sorted(SEVERITIES), default="medium")
    parser.add_argument("--scope", choices=sorted(SCOPES), default="single")
    parser.add_argument("--actual", help="Actual generated value or behavior")
    parser.add_argument("--expected", help="Expected value or behavior")
    parser.add_argument("--comment", default="", help="Free-form user comment")
    parser.add_argument("--evidence-kind", default="user_review", help="Evidence kind label")
    parser.add_argument("--evidence-path", help="Supporting path if any")
    parser.add_argument("--evidence-note", default="", help="Evidence note")
    parser.add_argument("--output", help="Explicit output file path")
    parser.add_argument("--feedback-dir", default="feedback\\records", help="Directory used when --output is omitted")
    return parser.parse_args()


def build_record(args: argparse.Namespace) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if args.feedback_json:
        payload.update(load_json(Path(args.feedback_json).expanduser().resolve()))

    issue_type = args.issue_type or payload.get("issue_type")
    if issue_type not in ISSUE_TYPES:
        raise ValueError(f"issue_type must be one of: {', '.join(sorted(ISSUE_TYPES))}")

    created_at = iso_timestamp()
    run_dir = None
    run_context: dict[str, Any] = {}
    if args.run_dir or payload.get("run_dir"):
        run_dir = Path(args.run_dir or payload["run_dir"]).expanduser().resolve()
        run_context = load_manifest_context(run_dir)

    sheet = args.sheet or payload.get("sheet") or ""
    cell = args.cell or payload.get("cell") or ""
    feedback_id = payload.get("feedback_id")
    if not feedback_id:
        stem = slugify(f"{issue_type}-{sheet}-{cell}", fallback=issue_type)
        feedback_id = f"{created_at[:19].replace(':', '').replace('-', '')}_{stem}"

    record = {
        "feedback_id": feedback_id,
        "created_at": created_at,
        "run_dir": str(run_dir) if run_dir else payload.get("run_dir"),
        "artifact": args.artifact or payload.get("artifact") or "api_spec.xlsx",
        "sheet": sheet or None,
        "cell": cell or None,
        "issue_type": issue_type,
        "severity": args.severity or payload.get("severity") or "medium",
        "scope": args.scope or payload.get("scope") or "single",
        "actual": args.actual if args.actual is not None else payload.get("actual"),
        "expected": args.expected if args.expected is not None else payload.get("expected"),
        "comment": args.comment if args.comment is not None else payload.get("comment", ""),
        "evidence_source": {
            "kind": args.evidence_kind or payload.get("evidence_source", {}).get("kind") or "user_review",
            "path": args.evidence_path or payload.get("evidence_source", {}).get("path"),
            "note": args.evidence_note or payload.get("evidence_source", {}).get("note", ""),
        },
        "run_context": run_context or payload.get("run_context", {}),
    }
    return record


def resolve_output_path(args: argparse.Namespace, record: dict[str, Any]) -> Path:
    if args.output:
        return Path(args.output).expanduser().resolve()
    feedback_dir = Path(args.feedback_dir).expanduser().resolve()
    feedback_dir.mkdir(parents=True, exist_ok=True)
    return feedback_dir / f"{record['feedback_id']}.json"


def main() -> int:
    args = parse_args()
    record = build_record(args)
    output_path = resolve_output_path(args, record)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output_path), "feedback_id": record["feedback_id"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
