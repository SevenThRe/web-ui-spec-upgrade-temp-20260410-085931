#!/usr/bin/env python3
"""Build a deterministic API config from analysis artifacts."""

from __future__ import annotations

import argparse
import json
import re
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

try:
    from scripts.api_config_profiles import resolve_api_fact_adapter
    from scripts.project_glossary import glossary_field_lookup, load_project_glossary
except ModuleNotFoundError:  # pragma: no cover - script execution fallback
    from api_config_profiles import resolve_api_fact_adapter
    from project_glossary import glossary_field_lookup, load_project_glossary


ALLOWED_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH"}
UNCERTAINTY_MARKERS = (
    "warning",
    "warnings",
    "uncertain",
    "uncertainty",
    "evidence",
    "confidence",
    "source",
    "判定不可",
    "是(疑似)",
)


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def build_api_config(
    analysis_payload: dict[str, Any],
    project_config: dict[str, Any],
    overrides: dict[str, Any] | None = None,
    project_glossary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    analysis_body = _analysis_body(analysis_payload)
    selected_api = _selected_api(analysis_payload, analysis_body)

    method = _normalized_method(selected_api.get("method"))
    url = _normalized_url(selected_api.get("path") or analysis_body.get("scope", {}).get("url"))
    api_name = _api_name(selected_api, method, url)
    description = _api_description(selected_api, api_name, method, url)
    author = _author_name(project_config)
    system_name = _cover_system_name(
        selected_api=selected_api,
        analysis_body=analysis_body,
        project_config=project_config,
    )
    today = date.today().isoformat()

    fact_adapter = resolve_api_fact_adapter(url)
    sections = fact_adapter.build(
        method=method,
        url=url,
        api_name=api_name,
        description=description,
        analysis_body=analysis_body,
        selected_api=selected_api,
        glossary_fields=glossary_field_lookup(project_glossary),
    )

    config: dict[str, Any] = {
        "cover": {
            "company": _get_nested(project_config, "company.name") or "",
            "project": _get_nested(project_config, "project.name") or "",
            "system": system_name,
            "api_name": api_name,
            "api_id": _api_id(url),
            "author": author,
            "create_date": today,
            "update_date": today,
            "update_author": author,
        },
        "api_info": {
            "method": method,
            "url": url,
            "description": description,
        },
    }
    config = _deep_merge(config, sections)

    if overrides:
        config = _deep_merge(config, overrides)

    return config


def _analysis_body(payload: dict[str, Any]) -> dict[str, Any]:
    nested = payload.get("analysis")
    if isinstance(nested, dict):
        return nested
    return payload


def _selected_api(payload: dict[str, Any], analysis_body: dict[str, Any]) -> dict[str, Any]:
    selected = payload.get("selected_api")
    if isinstance(selected, dict):
        return selected

    scope = analysis_body.get("scope", {})
    feature_hint = payload.get("feature") or analysis_body.get("feature") or ""
    path_hint = scope.get("url") or ""
    summary_hint = feature_hint
    if not path_hint and isinstance(feature_hint, str) and feature_hint.startswith("/"):
        path_hint = feature_hint
        summary_hint = ""

    return {
        "method": scope.get("method") or "POST",
        "path": path_hint,
        "summary": summary_hint,
    }


def _normalized_method(method: Any) -> str:
    normalized = str(method or "POST").upper()
    if normalized in ALLOWED_METHODS:
        return normalized
    return "POST"


def _normalized_url(url: Any) -> str:
    raw = str(url or "").strip()
    if not raw:
        return "/"
    if not raw.startswith("/"):
        raw = f"/{raw}"
    return raw


def _api_name(selected_api: dict[str, Any], method: str, url: str) -> str:
    summary = _sanitize_human_text(selected_api.get("summary"))
    if summary:
        return summary
    return f"{method} {url}"


def _api_description(selected_api: dict[str, Any], api_name: str, method: str, url: str) -> str:
    description = _sanitize_human_text(selected_api.get("summary"))
    if description:
        return description
    return f"{method} {url} の処理"


def _sanitize_human_text(value: Any) -> str:
    text = " ".join(str(value or "").strip().split())
    if not text:
        return ""

    lowered = text.lower()
    if "to confirm" in lowered:
        return text

    if any(marker in lowered for marker in UNCERTAINTY_MARKERS):
        return ""

    return text


def _author_name(project_config: dict[str, Any]) -> str:
    return _get_nested(project_config, "author.name") or ""


def _cover_system_name(
    *,
    selected_api: dict[str, Any],
    analysis_body: dict[str, Any],
    project_config: dict[str, Any],
) -> str:
    configured = str(_get_nested(project_config, "project.system_name") or "").strip()
    if configured:
        return configured

    header_meta = _source_header_metadata(selected_api=selected_api, analysis_body=analysis_body)
    product_name = str(header_meta.get("product") or "").strip()
    if product_name:
        return product_name

    system_name = str(header_meta.get("system") or "").strip()
    if system_name:
        return system_name
    return ""


def _source_header_metadata(
    *,
    selected_api: dict[str, Any],
    analysis_body: dict[str, Any],
) -> dict[str, str]:
    candidates: list[str] = []
    discovered = analysis_body.get("discovered_files", {})
    if isinstance(discovered, dict):
        for key in ("controllers", "services"):
            values = discovered.get(key, [])
            if isinstance(values, list):
                candidates.extend(str(value) for value in values if value)

    for candidate in candidates:
        header_meta = _read_java_header_metadata(candidate)
        if header_meta:
            return header_meta
    return {}


def _read_java_header_metadata(path_value: str) -> dict[str, str]:
    path = Path(path_value)
    if not path.exists() or not path.is_file():
        return {}
    try:
        head = path.read_text(encoding="utf-8")[:2000]
    except Exception:
        return {}

    comment_match = re.search(r"/\*\*(.*?)\*/", head, re.DOTALL)
    if not comment_match:
        return {}

    comment_body = comment_match.group(1)
    metadata: dict[str, str] = {}
    for label, key in (
        ("システム", "system"),
        ("製品", "product"),
        ("機能要約", "summary"),
    ):
        match = re.search(rf"{re.escape(label)}\s*[:：]\s*(.+)", comment_body)
        if match:
            metadata[key] = match.group(1).strip().rstrip("*").strip()
    return metadata


def _api_id(url: str) -> str:
    return url.lstrip("/")


def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _get_nested(data: dict[str, Any], path: str) -> Any:
    current: Any = data
    for part in path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
        if current is None:
            return None
    return current


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a deterministic api_config.json from analysis.json")
    parser.add_argument("analysis_json", help="analysis.json artifact path")
    parser.add_argument("-p", "--project-config", default=None, help="project_config.json path")
    parser.add_argument("--project-glossary", default=None, help="project_glossary.json path")
    parser.add_argument("-o", "--output", required=True, help="Output api_config.json path")
    args = parser.parse_args()

    analysis_payload = load_json(Path(args.analysis_json))
    project_config = load_json(Path(args.project_config)) if args.project_config else {}
    project_glossary = load_project_glossary(args.project_glossary)
    api_config = build_api_config(analysis_payload, project_config, project_glossary=project_glossary)
    save_json(Path(args.output), api_config)
    print(f"[ok] api config saved: {args.output}")


if __name__ == "__main__":
    main()
