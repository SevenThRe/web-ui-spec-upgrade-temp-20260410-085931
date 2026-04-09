from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def normalize_glossary_key(value: str) -> str:
    return "".join(ch for ch in str(value or "").lower() if ch.isalnum())


def load_project_glossary(path: str | Path | None) -> dict[str, Any]:
    if not path:
        return {}
    glossary_path = Path(path).expanduser().resolve()
    if not glossary_path.exists():
        return {}
    return json.loads(glossary_path.read_text(encoding="utf-8"))


def glossary_field_lookup(glossary: dict[str, Any] | None) -> dict[str, str]:
    if not glossary:
        return {}
    lookup = glossary.get("lookup", {})
    fields = lookup.get("fields", {})
    return {
        normalize_glossary_key(key): str(value)
        for key, value in fields.items()
        if key and value
    }


def glossary_table_lookup(glossary: dict[str, Any] | None) -> dict[str, str]:
    if not glossary:
        return {}
    lookup = glossary.get("lookup", {})
    tables = lookup.get("tables", {})
    return {
        str(key).strip(): str(value).strip()
        for key, value in tables.items()
        if key and value
    }
