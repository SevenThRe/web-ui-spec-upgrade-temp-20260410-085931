#!/usr/bin/env python3
"""Classify structured docapi feedback into writer/gate/regression follow-up actions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


WRITER_HEAVY_TYPES = {
    "layout",
    "mapping",
    "hierarchy",
    "naming",
    "sequence",
    "processing_detail",
    "missing_content",
    "extra_content",
}
TRUST_HEAVY_TYPES = {
    "mapping",
    "hierarchy",
    "evidence_mismatch",
    "missing_content",
    "extra_content",
}
QUALITY_HEAVY_TYPES = {
    "layout",
    "naming",
    "sequence",
    "processing_detail",
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def likely_gate_miss(record: dict[str, Any]) -> bool:
    context = record.get("run_context", {}) or {}
    review_status = context.get("review_status")
    approval_gate = context.get("approval_gate")
    postcheck_gate = context.get("postcheck_gate")
    workbook_validation = context.get("workbook_validation")

    if review_status in {"review", "fail", "error"}:
        return False
    if approval_gate in {"review", "fail"}:
        return False
    if postcheck_gate in {"review", "fail"}:
        return False
    if workbook_validation in {"review", "fail", "error"}:
        return False
    return True


def recommend_writer_targets(issue_type: str) -> list[str]:
    if issue_type in {"mapping", "hierarchy", "missing_content", "extra_content"}:
        return ["builder_rules", "generator_rules"]
    if issue_type in {"naming", "processing_detail"}:
        return ["glossary_rules", "generator_rules"]
    if issue_type in {"layout", "sequence"}:
        return ["sheet_layout_rules", "generator_rules"]
    if issue_type == "evidence_mismatch":
        return ["builder_rules", "source_evidence_mapping"]
    return ["generator_rules"]


def recommend_gate_targets(issue_type: str) -> list[str]:
    if issue_type in TRUST_HEAVY_TYPES:
        return ["trust_gate", "workbook_validation"]
    if issue_type in QUALITY_HEAVY_TYPES:
        return ["quality_gate", "postcheck_gate"]
    return ["postcheck_gate"]


def classify_record(record: dict[str, Any]) -> dict[str, Any]:
    issue_type = str(record.get("issue_type") or "").strip()
    severity = str(record.get("severity") or "medium").strip()
    scope = str(record.get("scope") or "single").strip()
    gate_miss = likely_gate_miss(record)

    promote_writer = issue_type in WRITER_HEAVY_TYPES
    promote_gate = gate_miss and issue_type in WRITER_HEAVY_TYPES.union({"evidence_mismatch"})
    promote_regression = severity in {"high", "critical"} or scope in {"family", "global"} or promote_gate
    point_fix_only = not promote_writer and not promote_gate and not promote_regression

    if point_fix_only:
        primary_owner = "operator"
    elif promote_writer and promote_gate:
        primary_owner = "shared"
    elif promote_gate:
        primary_owner = "gate"
    else:
        primary_owner = "writer"

    rationale: list[str] = []
    if promote_writer:
        rationale.append("The issue is stable enough to improve deterministic generation logic.")
    if promote_gate:
        rationale.append("The current validation/gate flow likely did not surface the issue strongly enough.")
    if promote_regression:
        rationale.append("The issue is important enough to encode as regression coverage.")
    if point_fix_only:
        rationale.append("Treat this as a point fix unless similar reports recur.")

    recommended_actions = []
    if promote_writer:
        recommended_actions.append("update_writer_rules")
    if promote_gate:
        recommended_actions.append("tighten_gate_rules")
    if promote_regression:
        recommended_actions.append("add_regression_coverage")
    if not recommended_actions:
        recommended_actions.append("repair_current_run_only")

    return {
        "feedback_id": record.get("feedback_id"),
        "classification_version": 1,
        "primary_owner": primary_owner,
        "promote_writer_rule": promote_writer,
        "promote_gate_rule": promote_gate,
        "promote_regression": promote_regression,
        "point_fix_only": point_fix_only,
        "likely_gate_miss": gate_miss,
        "writer_targets": recommend_writer_targets(issue_type) if promote_writer else [],
        "gate_targets": recommend_gate_targets(issue_type) if promote_gate else [],
        "recommended_actions": recommended_actions,
        "rationale": rationale,
    }


def iter_input_records(path: Path) -> list[tuple[Path, dict[str, Any]]]:
    if path.is_file():
        return [(path, load_json(path))]
    records: list[tuple[Path, dict[str, Any]]] = []
    for child in sorted(path.glob("*.json")):
        records.append((child, load_json(child)))
    return records


def default_output_path(input_path: Path) -> Path:
    if input_path.is_file():
        return input_path.with_suffix(".classification.json")
    return input_path / "feedback-classification-summary.json"


def main() -> int:
    parser = argparse.ArgumentParser(description="Classify docapi feedback records into follow-up actions.")
    parser.add_argument("input_path", help="Feedback record JSON file or directory")
    parser.add_argument("--output", help="Optional output path")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    input_path = Path(args.input_path).expanduser().resolve()
    records = iter_input_records(input_path)

    classifications = []
    for source_path, record in records:
        entry = classify_record(record)
        entry["source"] = str(source_path)
        classifications.append(entry)

    payload: dict[str, Any]
    if input_path.is_file():
        payload = classifications[0]
    else:
        payload = {
            "input_path": str(input_path),
            "count": len(classifications),
            "classifications": classifications,
        }

    output_path = Path(args.output).expanduser().resolve() if args.output else default_output_path(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"output: {output_path}")
        if input_path.is_file():
            print(f"feedback_id: {payload.get('feedback_id')}")
            print(f"primary_owner: {payload.get('primary_owner')}")
            print(f"recommended_actions: {', '.join(payload.get('recommended_actions', []))}")
        else:
            print(f"classifications: {payload.get('count', 0)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
