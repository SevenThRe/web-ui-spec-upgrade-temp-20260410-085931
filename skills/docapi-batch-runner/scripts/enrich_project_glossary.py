#!/usr/bin/env python3
"""Merge project glossary data with doc- and workbook-derived terminology."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from docapi_runtime_bridge import ensure_snapshot_on_path  # noqa: E402


SNAPSHOT_ROOT = ensure_snapshot_on_path()

from scripts.project_glossary import normalize_glossary_key  # noqa: E402


@dataclass(frozen=True)
class GlossaryEntry:
    key: str
    label: str
    source_type: str
    source_ref: str
    confidence: float


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().strip("　")


def add_entry(bucket: dict[str, list[GlossaryEntry]], key: str, label: str, *, source_type: str, source_ref: str, confidence: float) -> None:
    normalized_key = clean_text(key).lstrip("・")
    normalized_label = clean_text(label)
    if not normalized_key or not normalized_label:
        return
    bucket[normalized_key].append(
        GlossaryEntry(
            key=normalized_key,
            label=normalized_label,
            source_type=source_type,
            source_ref=source_ref,
            confidence=confidence,
        )
    )


def choose_best_label(entries: list[GlossaryEntry]) -> GlossaryEntry:
    return sorted(
        entries,
        key=lambda item: (-item.confidence, len(item.label), item.label, item.source_ref),
    )[0]


def parse_base_glossary(path: Path) -> tuple[dict[str, list[GlossaryEntry]], dict[str, list[GlossaryEntry]], dict[str, list[GlossaryEntry]]]:
    payload = load_json(path)
    tables: dict[str, list[GlossaryEntry]] = defaultdict(list)
    columns: dict[str, list[GlossaryEntry]] = defaultdict(list)
    fields: dict[str, list[GlossaryEntry]] = defaultdict(list)
    buckets = {"tables": tables, "columns": columns, "fields": fields}
    for kind, bucket in buckets.items():
        for key, item in (payload.get(kind) or {}).items():
            label = clean_text((item or {}).get("label"))
            sources = (item or {}).get("sources") or []
            if sources:
                for source in sources:
                    add_entry(
                        bucket,
                        key,
                        source.get("label") or label,
                        source_type=clean_text(source.get("source_type")) or "base_glossary",
                        source_ref=clean_text(source.get("source_ref")) or str(path),
                        confidence=float(source.get("confidence") or 1.0),
                    )
            else:
                add_entry(
                    bucket,
                    key,
                    label,
                    source_type="base_glossary",
                    source_ref=str(path),
                    confidence=1.0,
                )
    return tables, columns, fields


def detect_kind(explicit_kind: str | None, key: str) -> str:
    if explicit_kind in {"table", "tables"}:
        return "tables"
    if explicit_kind in {"column", "columns"}:
        return "columns"
    if explicit_kind in {"field", "fields"}:
        return "fields"
    if "." in key and key.split(".", 1)[0].islower():
        return "columns"
    return "fields"


def parse_doc_terms(path: Path) -> tuple[dict[str, list[GlossaryEntry]], dict[str, list[GlossaryEntry]], dict[str, list[GlossaryEntry]]]:
    tables: dict[str, list[GlossaryEntry]] = defaultdict(list)
    columns: dict[str, list[GlossaryEntry]] = defaultdict(list)
    fields: dict[str, list[GlossaryEntry]] = defaultdict(list)
    buckets = {"tables": tables, "columns": columns, "fields": fields}

    lines = path.read_text(encoding="utf-8").splitlines()
    header_map: dict[str, int] | None = None
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        if "|" in line:
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            normalized = [cell.lower() for cell in cells]
            if {"key", "label"} <= set(normalized):
                header_map = {name: idx for idx, name in enumerate(normalized)}
                continue
            if header_map and not all(set(cell) <= {"-", ":"} for cell in cells):
                key = cells[header_map["key"]] if "key" in header_map and header_map["key"] < len(cells) else ""
                label = cells[header_map["label"]] if "label" in header_map and header_map["label"] < len(cells) else ""
                kind = cells[header_map["kind"]] if "kind" in header_map and header_map["kind"] < len(cells) else ""
                bucket_name = detect_kind(kind.lower() if kind else None, key)
                add_entry(
                    buckets[bucket_name],
                    key,
                    label,
                    source_type="doc_table",
                    source_ref=str(path),
                    confidence=0.88,
                )
                continue

        match = re.match(
            r"^(?:-|\*)?\s*(?:(table|tables|column|columns|field|fields)\s*[:|]\s*)?([A-Za-z_][A-Za-z0-9_.]*)\s*(?:=|:|=>)\s*(.+?)\s*$",
            line,
        )
        if match:
            bucket_name = detect_kind(match.group(1).lower() if match.group(1) else None, match.group(2))
            add_entry(
                buckets[bucket_name],
                match.group(2),
                match.group(3),
                source_type="doc_mapping",
                source_ref=str(path),
                confidence=0.9,
            )
    return tables, columns, fields


def parse_workbook_terms(path: Path) -> tuple[dict[str, list[GlossaryEntry]], dict[str, list[GlossaryEntry]], dict[str, list[GlossaryEntry]]]:
    tables: dict[str, list[GlossaryEntry]] = defaultdict(list)
    columns: dict[str, list[GlossaryEntry]] = defaultdict(list)
    fields: dict[str, list[GlossaryEntry]] = defaultdict(list)

    wb = load_workbook(path, data_only=True)
    try:
        if "リクエストAPIパラメーター" in wb.sheetnames:
            ws = wb["リクエストAPIパラメーター"]
            for row in range(12, ws.max_row + 1):
                key = clean_text(ws[f"C{row}"].value)
                label = clean_text(ws[f"D{row}"].value)
                if key and label and key not in {"パラメータ名", "項目名"}:
                    add_entry(
                        fields,
                        key,
                        label,
                        source_type="workbook_request",
                        source_ref=f"{path}#リクエストAPIパラメーター!C{row}:D{row}",
                        confidence=0.92 if key != label else 0.78,
                    )

        if "レスポンスAPIパラメーター" in wb.sheetnames:
            ws = wb["レスポンスAPIパラメーター"]
            for row in range(12, ws.max_row + 1):
                key = clean_text(ws[f"D{row}"].value) or clean_text(ws[f"C{row}"].value)
                label = clean_text(ws[f"K{row}"].value) or clean_text(ws[f"D{row}"].value)
                if key and label and key not in {"パラメータ名/階層", "項目名"}:
                    add_entry(
                        fields,
                        key,
                        label,
                        source_type="workbook_response",
                        source_ref=f"{path}#レスポンスAPIパラメーター!{row}",
                        confidence=0.94 if key != label else 0.8,
                    )

        if "APIシーケンス&DFD" in wb.sheetnames:
            ws = wb["APIシーケンス&DFD"]
            for row in range(1, ws.max_row + 1):
                value = clean_text(ws[f"H{row}"].value)
                match = re.match(r"(.+?)\(([A-Za-z_][A-Za-z0-9_]*)\)$", value)
                if match:
                    add_entry(
                        tables,
                        match.group(2),
                        match.group(1),
                        source_type="workbook_sequence_table",
                        source_ref=f"{path}#APIシーケンス&DFD!H{row}",
                        confidence=0.9,
                    )
    finally:
        wb.close()
    return tables, columns, fields


def merge_buckets(target: dict[str, list[GlossaryEntry]], source: dict[str, list[GlossaryEntry]]) -> None:
    for key, entries in source.items():
        target[key].extend(entries)


def serialize_bucket(bucket: dict[str, list[GlossaryEntry]]) -> tuple[dict[str, Any], dict[str, str]]:
    serialized: dict[str, Any] = {}
    lookup: dict[str, str] = {}
    for key, entries in sorted(bucket.items()):
        winner = choose_best_label(entries)
        aliases = sorted({entry.label for entry in entries if entry.label != winner.label})
        serialized[key] = {
            "label": winner.label,
            "aliases": aliases,
            "sources": [
                {
                    "source_type": entry.source_type,
                    "source_ref": entry.source_ref,
                    "label": entry.label,
                    "confidence": entry.confidence,
                }
                for entry in entries
            ],
        }
        lookup[key] = winner.label
        lookup[normalize_glossary_key(key)] = winner.label
    return serialized, lookup


def build_enriched_glossary(
    *,
    base_glossary_path: Path | None,
    doc_paths: list[Path],
    workbook_paths: list[Path],
) -> dict[str, Any]:
    tables: dict[str, list[GlossaryEntry]] = defaultdict(list)
    columns: dict[str, list[GlossaryEntry]] = defaultdict(list)
    fields: dict[str, list[GlossaryEntry]] = defaultdict(list)

    source_families: set[str] = set()
    if base_glossary_path and base_glossary_path.exists():
        base_tables, base_columns, base_fields = parse_base_glossary(base_glossary_path)
        merge_buckets(tables, base_tables)
        merge_buckets(columns, base_columns)
        merge_buckets(fields, base_fields)
        source_families.add("base_glossary")

    for doc_path in doc_paths:
        doc_tables, doc_columns, doc_fields = parse_doc_terms(doc_path)
        merge_buckets(tables, doc_tables)
        merge_buckets(columns, doc_columns)
        merge_buckets(fields, doc_fields)
        source_families.add("docs")

    for workbook_path in workbook_paths:
        book_tables, book_columns, book_fields = parse_workbook_terms(workbook_path)
        merge_buckets(tables, book_tables)
        merge_buckets(columns, book_columns)
        merge_buckets(fields, book_fields)
        source_families.add("workbook")

    serialized_tables, table_lookup = serialize_bucket(tables)
    serialized_columns, column_lookup = serialize_bucket(columns)
    serialized_fields, field_lookup = serialize_bucket(fields)

    return {
        "schema_version": 1,
        "generated_at": iso_timestamp(),
        "metadata": {
            "base_glossary_path": str(base_glossary_path) if base_glossary_path else None,
            "doc_paths": [str(path) for path in doc_paths],
            "workbook_paths": [str(path) for path in workbook_paths],
            "source_families": sorted(source_families),
        },
        "tables": serialized_tables,
        "columns": serialized_columns,
        "fields": serialized_fields,
        "lookup": {
            "tables": table_lookup,
            "columns": column_lookup,
            "fields": field_lookup,
        },
    }


def default_output_path(base_glossary_path: Path | None, run_dirs: list[Path]) -> Path:
    if run_dirs:
        return run_dirs[0] / "project_glossary.enriched.json"
    if base_glossary_path:
        return base_glossary_path.with_name("project_glossary.enriched.json")
    return REPO_ROOT / "output" / "project_glossary.enriched.json"


def resolve_run_dir_inputs(run_dirs: list[Path], base_glossary_path: Path | None, workbook_paths: list[Path]) -> tuple[Path | None, list[Path]]:
    resolved_base = base_glossary_path
    resolved_workbooks = list(workbook_paths)
    for run_dir in run_dirs:
        candidate_glossary = run_dir / "project_glossary.json"
        if resolved_base is None and candidate_glossary.exists():
            resolved_base = candidate_glossary
        workbook_path = run_dir / "api_spec.xlsx"
        if workbook_path.exists() and workbook_path not in resolved_workbooks:
            resolved_workbooks.append(workbook_path)
    return resolved_base, resolved_workbooks


def print_text(payload: dict[str, Any], output_path: Path) -> None:
    metadata = payload.get("metadata") or {}
    print(f"tables: {len(payload.get('tables', {}))}")
    print(f"columns: {len(payload.get('columns', {}))}")
    print(f"fields: {len(payload.get('fields', {}))}")
    print(f"source_families: {', '.join(metadata.get('source_families', []))}")
    print(f"output: {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Enrich project glossary JSON with docs and workbook terminology.")
    parser.add_argument("--base-glossary", help="Base project_glossary.json path")
    parser.add_argument("--doc", action="append", default=[], help="Structured markdown/text terminology source")
    parser.add_argument("--workbook", action="append", default=[], help="Workbook path to mine terminology from")
    parser.add_argument("--run-dir", action="append", default=[], help="Run directory containing project_glossary.json and api_spec.xlsx")
    parser.add_argument("-o", "--output", help="Output enriched glossary JSON path")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    run_dirs = [Path(item).expanduser().resolve() for item in args.run_dir]
    base_glossary_path = Path(args.base_glossary).expanduser().resolve() if args.base_glossary else None
    doc_paths = [Path(item).expanduser().resolve() for item in args.doc]
    workbook_paths = [Path(item).expanduser().resolve() for item in args.workbook]
    base_glossary_path, workbook_paths = resolve_run_dir_inputs(run_dirs, base_glossary_path, workbook_paths)

    payload = build_enriched_glossary(
        base_glossary_path=base_glossary_path,
        doc_paths=doc_paths,
        workbook_paths=workbook_paths,
    )
    output_path = Path(args.output).expanduser().resolve() if args.output else default_output_path(base_glossary_path, run_dirs)
    write_json(output_path, payload)

    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print_text(payload, output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
