#!/usr/bin/env python3
"""Extract a reusable project glossary JSON from DB DDL and source comments."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.business_glossary import _extract_typescript_field_labels
from scripts.project_glossary import normalize_glossary_key


@dataclass(frozen=True)
class GlossaryEntry:
    key: str
    label: str
    source_type: str
    source_ref: str
    confidence: float


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="ignore")


def _add_entry(bucket: dict[str, list[GlossaryEntry]], key: str, label: str, *, source_type: str, source_ref: str, confidence: float) -> None:
    normalized_key = str(key or "").strip()
    normalized_label = str(label or "").strip()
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


def _choose_best_label(entries: list[GlossaryEntry]) -> GlossaryEntry:
    return sorted(
        entries,
        key=lambda item: (
            -item.confidence,
            len(item.label),
            item.label,
            item.source_ref,
        ),
    )[0]


def extract_ddl_glossary(db_root: Path) -> tuple[dict[str, list[GlossaryEntry]], dict[str, list[GlossaryEntry]]]:
    tables: dict[str, list[GlossaryEntry]] = defaultdict(list)
    columns: dict[str, list[GlossaryEntry]] = defaultdict(list)
    for folder_name in ("createtable", "createview"):
        folder = db_root / folder_name
        if not folder.exists():
            continue
        for sql_file in folder.glob("Crt_*.sql"):
            text = _read_text(sql_file)
            table_match = re.search(
                r"create\s+(?:table|view)\s+`?([A-Za-z_][A-Za-z0-9_]*)`?",
                text,
                re.IGNORECASE,
            )
            if not table_match:
                continue
            physical_name = table_match.group(1)
            logical_name = ""
            table_name_match = re.search(r"TableName:\s*(.+)", text, re.IGNORECASE)
            if table_name_match:
                logical_name = table_name_match.group(1).strip()
            if not logical_name:
                comment_match = re.search(r"COMMENT\s*=\s*'([^']+)'", text, re.IGNORECASE)
                if comment_match:
                    logical_name = comment_match.group(1).strip()
            _add_entry(
                tables,
                physical_name,
                logical_name,
                source_type=f"ddl_{folder_name}",
                source_ref=str(sql_file),
                confidence=1.0,
            )

            for column_name, comment in re.findall(
                r"`([A-Za-z_][A-Za-z0-9_]*)`[^,\n]*?\bCOMMENT\s+'([^']+)'",
                text,
                re.IGNORECASE,
            ):
                _add_entry(
                    columns,
                    f"{physical_name}.{column_name}",
                    comment.strip(),
                    source_type=f"ddl_{folder_name}",
                    source_ref=str(sql_file),
                    confidence=1.0,
                )
    return tables, columns


def _clean_comment_line(line: str) -> str:
    stripped = line.strip()
    if stripped.startswith("*"):
        stripped = stripped[1:].strip()
    return stripped


def extract_java_field_glossary(java_root: Path) -> dict[str, list[GlossaryEntry]]:
    fields: dict[str, list[GlossaryEntry]] = defaultdict(list)
    for java_file in java_root.rglob("*.java"):
        content = _read_text(java_file)
        pending_comment: list[str] = []
        in_comment = False
        for raw_line in content.splitlines():
            stripped = raw_line.strip()
            if stripped.startswith("/**"):
                in_comment = True
                pending_comment = []
                tail = stripped[3:]
                if "*/" in tail:
                    comment_part = tail.split("*/", 1)[0]
                    text = _clean_comment_line(comment_part)
                    if text:
                        pending_comment.append(text)
                    in_comment = False
                continue
            if in_comment:
                body = stripped
                if "*/" in body:
                    body = body.split("*/", 1)[0]
                    in_comment = False
                text = _clean_comment_line(body)
                if text and not text.startswith("@"):
                    pending_comment.append(text)
                continue

            field_match = re.match(r"private\s+[\w.<>[\], ?]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*;", stripped)
            if field_match and pending_comment:
                label = next((line for line in pending_comment if line), "")
                _add_entry(
                    fields,
                    field_match.group(1),
                    label,
                    source_type="java_field_comment",
                    source_ref=str(java_file),
                    confidence=0.9,
                )
                pending_comment = []
            elif stripped and not stripped.startswith("@"):
                pending_comment = []
    return fields


def extract_frontend_field_glossary(front_root: Path) -> dict[str, list[GlossaryEntry]]:
    fields: dict[str, list[GlossaryEntry]] = defaultdict(list)
    for path in list(front_root.rglob("*.ts")) + list(front_root.rglob("*.vue")):
        content = _read_text(path)
        for field_name, label in _extract_typescript_field_labels(content).items():
            _add_entry(
                fields,
                field_name,
                label,
                source_type="frontend_comment",
                source_ref=str(path),
                confidence=0.8,
            )
    return fields


def build_glossary_payload(
    *,
    back_root: Path,
    front_root: Path | None = None,
) -> dict[str, Any]:
    java_root = back_root.resolve()
    project_root = java_root
    if java_root.name == "java" and java_root.parent.name == "main" and java_root.parent.parent.name == "src":
        project_root = java_root.parent.parent.parent
    db_root = project_root / "db"

    table_entries, column_entries = extract_ddl_glossary(db_root)
    field_entries = extract_java_field_glossary(java_root)
    if front_root and front_root.exists():
        frontend_entries = extract_frontend_field_glossary(front_root.resolve())
        for key, entries in frontend_entries.items():
            field_entries[key].extend(entries)

    def _serialize_bucket(bucket: dict[str, list[GlossaryEntry]]) -> tuple[dict[str, Any], dict[str, str]]:
        serialized: dict[str, Any] = {}
        lookup: dict[str, str] = {}
        for key, entries in sorted(bucket.items()):
            winner = _choose_best_label(entries)
            serialized[key] = {
                "label": winner.label,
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

    tables, table_lookup = _serialize_bucket(table_entries)
    columns, column_lookup = _serialize_bucket(column_entries)
    fields, field_lookup = _serialize_bucket(field_entries)

    return {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "back_root": str(back_root.resolve()),
            "front_root": str(front_root.resolve()) if front_root else None,
            "db_root": str(db_root.resolve()),
            "sources": {
                "ddl": str(db_root.resolve()),
                "java": str(back_root.resolve()),
                "front": str(front_root.resolve()) if front_root else None,
            },
        },
        "tables": tables,
        "columns": columns,
        "fields": fields,
        "lookup": {
            "tables": table_lookup,
            "columns": column_lookup,
            "fields": field_lookup,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract project glossary JSON from DB DDL and source comments.")
    parser.add_argument("--back-root", required=True, help="Backend Java source root")
    parser.add_argument("--front-root", default=None, help="Frontend source root")
    parser.add_argument("-o", "--output", required=True, help="Output glossary JSON path")
    args = parser.parse_args()

    payload = build_glossary_payload(
        back_root=Path(args.back_root).expanduser().resolve(),
        front_root=Path(args.front_root).expanduser().resolve() if args.front_root else None,
    )
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] glossary saved: {output_path}")


if __name__ == "__main__":
    main()
