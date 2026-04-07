#!/usr/bin/env python3
"""Build a deterministic API config from analysis artifacts."""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any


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
) -> dict[str, Any]:
    analysis_body = _analysis_body(analysis_payload)
    selected_api = _selected_api(analysis_payload, analysis_body)

    method = _normalized_method(selected_api.get("method"))
    url = _normalized_url(selected_api.get("path") or analysis_body.get("scope", {}).get("url"))
    api_name = _api_name(selected_api, method, url)
    description = _api_description(selected_api, api_name, method, url)
    author = _author_name(project_config)
    today = date.today().isoformat()

    request_params = _build_param_rows(
        analysis_body.get("request_params", []),
        default_description_prefix="リクエストパラメーター",
    )
    response_params = _build_param_rows(
        analysis_body.get("response_params", []),
        default_description_prefix="レスポンス項目",
    )

    config: dict[str, Any] = {
        "cover": {
            "company": _get_nested(project_config, "company.name") or "",
            "project": _get_nested(project_config, "project.name") or "",
            "system": _get_nested(project_config, "project.system_name") or "",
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
        "request_params": request_params,
        "response_params": response_params,
        "overview": _build_overview(description),
        "sequence": _build_sequence(
            api_name=api_name,
            method=method,
            url=url,
            request_params=request_params,
            response_params=response_params,
        ),
        "processing_detail": _build_processing_detail(
            method=method,
            url=url,
            request_params=request_params,
            response_params=response_params,
        ),
    }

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
    return {
        "method": scope.get("method") or "POST",
        "path": scope.get("url") or "",
        "summary": payload.get("feature") or analysis_body.get("feature") or "",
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


def _build_param_rows(
    params: list[dict[str, Any]],
    *,
    default_description_prefix: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw_param in params:
        if not isinstance(raw_param, dict):
            continue
        name = str(raw_param.get("name") or raw_param.get("item_name") or "").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        rows.append(
            {
                "item_name": name,
                "required": "△",
                "data_type": "Array" if name.endswith("List") else "String",
                "data_length": "-",
                "description": f"{default_description_prefix}（{name}）",
                "example": "",
                "depth": 0,
            }
        )
    return rows


def _build_overview(description: str) -> dict[str, Any]:
    return {
        "summary": f"{description}ためのAPI。",
        "flow_steps": [
            {"label": "開始", "type": "terminal"},
            {"label": "リクエスト受信", "type": "process"},
            {"label": "パラメーター確認", "type": "process"},
            {"label": "内部処理実行", "type": "process"},
            {"label": "レスポンス返却", "type": "process"},
            {"label": "終了", "type": "terminal"},
        ],
    }


def _build_sequence(
    *,
    api_name: str,
    method: str,
    url: str,
    request_params: list[dict[str, Any]],
    response_params: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "client_component": "呼出元画面",
        "api_title": f"API処理（{api_name}）",
        "steps": [
            {
                "type": "request",
                "step_no": 1,
                "trigger": "API呼出",
                "communication": f"{method} {url}",
                "description": "入力された条件を受け取り、内部処理を開始する。",
                "params": [param["item_name"] for param in request_params],
                "details": [],
                "db_accesses": [],
            },
            {
                "type": "response",
                "trigger": "処理結果反映",
                "status": "httpレスポンス:200",
                "description": "処理結果を呼出元へ返却する。",
                "params": [param["item_name"] for param in response_params],
            },
        ],
    }


def _build_processing_detail(
    *,
    method: str,
    url: str,
    request_params: list[dict[str, Any]],
    response_params: list[dict[str, Any]],
) -> dict[str, Any]:
    request_names = ", ".join(param["item_name"] for param in request_params) or "なし"
    response_names = ", ".join(param["item_name"] for param in response_params) or "なし"
    return {
        "steps": [
            {
                "title": "リクエスト受付",
                "content": [
                    f"{method} {url} を受け付ける。",
                    f"入力項目: {request_names}",
                ],
            },
            {
                "title": "レスポンス生成",
                "content": [
                    "取得結果をAPIレスポンス形式へ整形する。",
                    f"返却項目: {response_names}",
                ],
            },
        ]
    }


def _api_id(url: str) -> str:
    if url.startswith("/api/"):
        return url[len("/api/") :]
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
    parser.add_argument("-o", "--output", required=True, help="Output api_config.json path")
    args = parser.parse_args()

    analysis_payload = load_json(Path(args.analysis_json))
    project_config = load_json(Path(args.project_config)) if args.project_config else {}
    api_config = build_api_config(analysis_payload, project_config)
    save_json(Path(args.output), api_config)
    print(f"[ok] api config saved: {args.output}")


if __name__ == "__main__":
    main()
