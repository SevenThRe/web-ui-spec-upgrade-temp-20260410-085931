#!/usr/bin/env python3
"""Gaibudata route fact adapters for the canonical common API spec standard.

This module is not a second document style.
It is the first fully tuned fact-adapter set feeding the shared writer standard.
"""

from __future__ import annotations

import argparse
import json
import re
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

try:
    from scripts.project_glossary import glossary_field_lookup, load_project_glossary, normalize_glossary_key
except ModuleNotFoundError:  # pragma: no cover - script execution fallback
    from project_glossary import glossary_field_lookup, load_project_glossary, normalize_glossary_key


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

GAIBUDATA_SHOW_PATH_RE = re.compile(r"^/api/(?P<function_id>[^/]+)/show$", re.IGNORECASE)
GAIBUDATA_CONFIG_LOAD_PATH_RE = re.compile(r"^/api/(?P<function_id>[^/]+)/config/load$", re.IGNORECASE)
GAIBUDATA_ERROR_CHECK_PATH_RE = re.compile(r"^/api/(?P<function_id>[^/]+)/errorCheck$", re.IGNORECASE)
GAIBUDATA_SHOW_CONTEXTS: dict[str, dict[str, str]] = {
    "gaibudatatorikomi": {
        "function_id": "gaiBuDataTorikomi",
        "feature_name": "外部データ取込",
        "operation_name": "表示",
        "branch": "generic",
    },
    "gaibudatatorikomipayment": {
        "function_id": "gaibuDataTorikomiPayment",
        "feature_name": "外部データ取込(支給データ)",
        "operation_name": "表示",
        "branch": "payment",
    },
    "gaibudatatorikomisyugyokinmu": {
        "function_id": "gaibuDataTorikomiSyugyoKinmu",
        "feature_name": "外部データ取込(就業勤務データ)",
        "operation_name": "表示",
        "branch": "syugyo",
    },
    "gaibudatatorikomisyainkoumoku": {
        "function_id": "gaibuDataTorikomiSyainKoumoku",
        "feature_name": "外部データ取込(社員項目)",
        "operation_name": "表示",
        "branch": "syain",
    },
}
GAIBUDATA_CONFIG_CONTEXTS = GAIBUDATA_SHOW_CONTEXTS
GAIBUDATA_ERROR_CHECK_CONTEXTS = GAIBUDATA_SHOW_CONTEXTS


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
    glossary_fields = glossary_field_lookup(project_glossary)

    request_params = _build_param_rows(
        analysis_body.get("request_params", []),
        default_description_prefix="リクエストパラメーター",
        glossary_fields=glossary_fields,
    )
    response_params = _build_param_rows(
        analysis_body.get("response_params", []),
        default_description_prefix="レスポンス項目",
        glossary_fields=glossary_fields,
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

    specialized = _specialized_overrides(
        selected_api=selected_api,
        analysis_body=analysis_body,
        method=method,
        url=url,
    )
    if specialized:
        config = _deep_merge(config, specialized)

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


def _build_param_rows(
    params: list[dict[str, Any]],
    *,
    default_description_prefix: str,
    glossary_fields: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    glossary_fields = glossary_fields or {}
    for raw_param in params:
        if not isinstance(raw_param, dict):
            continue
        name = str(raw_param.get("name") or raw_param.get("item_name") or "").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        item_name = glossary_fields.get(normalize_glossary_key(name), name)
        rows.append(
            {
                "item_name": item_name,
                "required": "△",
                "data_type": "Array" if name.endswith("List") else "String",
                "data_length": "-",
                "description": f"{default_description_prefix}（{item_name}）",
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
    return url.lstrip("/")


def _specialized_overrides(
    *,
    selected_api: dict[str, Any],
    analysis_body: dict[str, Any],
    method: str,
    url: str,
) -> dict[str, Any] | None:
    gaibudata_show_context = _parse_gaibudata_show_context(url)
    if gaibudata_show_context:
        return _build_gaibudata_show_overrides(
            method=method,
            url=url,
            show_context=gaibudata_show_context,
        )
    gaibudata_config_load_context = _parse_gaibudata_config_load_context(url)
    if gaibudata_config_load_context:
        return _build_gaibudata_config_load_overrides(
            method=method,
            url=url,
            config_context=gaibudata_config_load_context,
        )
    gaibudata_error_check_context = _parse_gaibudata_error_check_context(url)
    if gaibudata_error_check_context:
        return _build_gaibudata_error_check_overrides(
            method=method,
            url=url,
            error_check_context=gaibudata_error_check_context,
        )
    return None


def _is_gaibudata_show_api(url: str) -> bool:
    return _parse_gaibudata_show_context(url) is not None


def _parse_gaibudata_show_context(url: str) -> dict[str, str] | None:
    raw_url = _normalized_url(url)
    match = GAIBUDATA_SHOW_PATH_RE.match(raw_url)
    if not match:
        return None

    raw_function_id = match.group("function_id")
    normalized_key = raw_function_id.lower()
    context = GAIBUDATA_SHOW_CONTEXTS.get(normalized_key)
    if context:
        return dict(context)

    if normalized_key.startswith("gaibudatatorikomi"):
        raise ValueError(
            "gaibuDataTorikomi 系の show API は generic fallback を禁止しています: "
            f"{raw_function_id}"
        )
    return None


def _parse_gaibudata_config_load_context(url: str) -> dict[str, str] | None:
    raw_url = _normalized_url(url)
    match = GAIBUDATA_CONFIG_LOAD_PATH_RE.match(raw_url)
    if not match:
        return None

    raw_function_id = match.group("function_id")
    normalized_key = raw_function_id.lower()
    context = GAIBUDATA_CONFIG_CONTEXTS.get(normalized_key)
    if context:
        return dict(context)

    if normalized_key.startswith("gaibudatatorikomi"):
        raise ValueError(
            "gaibuDataTorikomi 系の config/load API は generic fallback を禁止しています: "
            f"{raw_function_id}"
        )
    return None


def _parse_gaibudata_error_check_context(url: str) -> dict[str, str] | None:
    raw_url = _normalized_url(url)
    match = GAIBUDATA_ERROR_CHECK_PATH_RE.match(raw_url)
    if not match:
        return None

    raw_function_id = match.group("function_id")
    normalized_key = raw_function_id.lower()
    context = GAIBUDATA_ERROR_CHECK_CONTEXTS.get(normalized_key)
    if context:
        return dict(context)

    if normalized_key.startswith("gaibudatatorikomi"):
        raise ValueError(
            "gaibuDataTorikomi 系の errorCheck API は generic fallback を禁止しています: "
            f"{raw_function_id}"
        )
    return None


def _build_gaibudata_show_overrides(
    *,
    method: str,
    url: str,
    show_context: dict[str, str] | None = None,
) -> dict[str, Any]:
    request_params = [
        _param_row(
            "functionId",
            "機能ID",
            description="外部データ取込の対象機能IDを指定する。",
            required="○",
        ),
    ]
    response_params = [
        _object_param_row(
            "data",
            "レスポンスデータ",
            description="successResponse で包まれた業務データ本体。",
            required="○",
            children=[
                _object_param_row(
                    "kinoPermissionMap",
                    "機能権限マップ",
                    description="画面で利用する機能権限情報の一覧。",
                    data_type="Map<String,Boolean>",
                    required="○",
                ),
                _param_row(
                    "itemStyleJson",
                    "日付入力部品用スタイルJSON",
                    description="日付入力部品の表示形式設定。",
                    data_type="String",
                    required="○",
                ),
                _object_param_row(
                    "filePropertyNarrowRange",
                    "取込詳細設定の範囲",
                    description="取込詳細設定の選択肢定義。",
                    required="○",
                    children=[
                        _object_param_row(
                            "updateCondition",
                            "更新条件の選択肢",
                            description="空白更新条件の選択肢定義。",
                            required="○",
                            children=[
                                _param_row("TEXT", "値あり項目のみ更新", description="値あり項目のみ更新する条件コード。", data_type="Integer", required="○"),
                                _param_row("EMPTY", "空白項目も更新", description="空白項目も更新対象に含める条件コード。", data_type="Integer", required="○"),
                            ],
                        ),
                        _object_param_row(
                            "duplicateOrder",
                            "重複時処理順の選択肢",
                            description="重複データ処理順の選択肢定義。",
                            required="○",
                            children=[
                                _param_row("LAST", "最後のデータ優先", description="最後のデータを優先する条件コード。", data_type="Integer", required="○"),
                                _param_row("FIRST", "最初のデータ優先", description="最初のデータを優先する条件コード。", data_type="Integer", required="○"),
                                _param_row("ERROR", "重複時エラー", description="重複時にエラーとする条件コード。", data_type="Integer", required="○"),
                            ],
                        ),
                        _object_param_row(
                            "optionMatch",
                            "選択項目照合方法の選択肢",
                            description="選択項目照合方法の選択肢定義。",
                            required="○",
                            children=[
                                _param_row("CODE", "コード一致", description="コード一致で照合する条件コード。", data_type="Integer", required="○"),
                                _param_row("NAME", "名称一致", description="名称一致で照合する条件コード。", data_type="Integer", required="○"),
                                _param_row("ABBR", "略称一致", description="略称一致で照合する条件コード。", data_type="Integer", required="○"),
                                _param_row("ORDER", "並び順一致", description="並び順一致で照合する条件コード。", data_type="Integer", required="○"),
                            ],
                        ),
                        _object_param_row(
                            "errorCheck",
                            "エラーチェック方式の選択肢",
                            description="エラーチェック方式の選択肢定義。",
                            required="○",
                            children=[
                                _param_row("FIRST", "先頭行基準", description="先頭行を基準にエラーチェックする条件コード。", data_type="Integer", required="○"),
                                _param_row("EACH", "各行基準", description="各行ごとにエラーチェックする条件コード。", data_type="Integer", required="○"),
                            ],
                        ),
                        _object_param_row(
                            "dataEndType",
                            "データ終端判定方式の選択肢",
                            description="データ終端判定方式の選択肢定義。",
                            required="○",
                        ),
                    ],
                ),
                _object_param_row(
                    "filePropertyDefaults",
                    "取込詳細設定の既定値",
                    description="取込詳細設定の既定値。",
                    required="○",
                    children=[
                        _param_row("fileCharset", "既定の文字コード", description="ファイル文字コードの既定値。", data_type="Integer", required="○"),
                        _param_row("charsetMode", "文字コード判定モード", description="文字コード判定モードの既定値。", data_type="String", data_length="16", required="○"),
                        _param_row("dataEndType", "データ終端判定方式", description="データ終端判定方式の既定値。", data_type="Integer", required="○"),
                        _param_row("dataRowEndNumber", "終端行番号", description="終端行番号の既定値。", data_type="String", data_length="10", required="○"),
                        _param_row("excludeColumns", "除外列有効フラグ", description="列除外を有効化するかどうかの既定値。", data_type="Boolean", required="○"),
                        _param_row("excludeColumnsPrefix", "除外列プレフィックス", description="除外列判定に使用する接頭辞の既定値。", data_type="String", data_length="16", required="○"),
                        _param_row("hasNullUpdateString", "NULL更新文字列使用有無", description="NULL更新文字列を使用するかどうかの既定値。", data_type="Boolean", required="○"),
                        _param_row("nullUpdateString", "NULL更新文字列", description="NULL更新文字列の既定値。", data_type="String", data_length="32", required="○"),
                        _param_row("updateEmpty", "空値更新フラグ", description="空値更新フラグの既定値。", data_type="Integer", required="○"),
                        _param_row("updateCondition", "更新条件", description="更新条件の既定値。", data_type="Integer", required="○"),
                        _param_row("dataOverwrite", "既存データ上書きフラグ", description="既存データ上書きフラグの既定値。", data_type="Integer", required="○"),
                        _param_row("duplicateOrder", "重複行処理順", description="重複行処理順の既定値。", data_type="Integer", required="○"),
                        _param_row("optionMatch", "選択項目照合方法", description="選択項目照合方法の既定値。", data_type="Integer", required="○"),
                        _param_row("duplicateAssign", "重複割当フラグ", description="反映先項目の重複割当可否の既定値。", data_type="Integer", required="○"),
                        _param_row("errorCheck", "エラーチェック方式", description="エラーチェック方式の既定値。", data_type="Integer", required="○"),
                        _param_row("errorStop", "エラー停止フラグ", description="エラー検出時に中断するかどうかの既定値。", data_type="Integer", required="○"),
                        _param_row("normalUpdate", "通常更新フラグ", description="正常値更新可否の既定値。", data_type="Integer", required="○"),
                    ],
                ),
                _array_param_row(
                    "taikeiList",
                    "支給データ取込用の体系列表",
                    description="支給データ取込時に利用する体系列表。",
                    required="△",
                    note="functionId = gaibuDataTorikomiPayment の場合のみ返却",
                    children=[
                        _param_row("paymentType", "支給区分", description="支給区分。", data_type="Integer", required="△"),
                        _param_row("taikeiCode", "体系コード", description="体系コード。", data_type="String", data_length="64", required="△"),
                        _param_row("taikeiName", "体系名称", description="体系名称。", data_type="String", data_length="256", required="△"),
                    ],
                ),
                _array_param_row(
                    "taikeiItemList",
                    "支給データ取込用の体系項目一覧",
                    description="支給データ取込時に利用する体系項目一覧。",
                    required="△",
                    note="functionId = gaibuDataTorikomiPayment の場合のみ返却",
                    children=[
                        _param_row("paymentType", "支給区分", description="支給区分。", data_type="Integer", required="△"),
                        _param_row("taikeiCode", "体系コード", description="体系コード。", data_type="String", data_length="64", required="△"),
                        _param_row("taikeiItemCode", "体系項目コード", description="体系項目コード。", data_type="String", data_length="64", required="△"),
                        _param_row("itemName", "体系項目名称", description="体系項目名称。", data_type="String", data_length="256", required="△"),
                        _param_row("itemShortname", "体系項目略称", description="体系項目略称。", data_type="String", data_length="256", required="△"),
                        _param_row("dataType", "データ型区分", description="データ型区分。", data_type="Integer", required="△"),
                        _param_row("dataTypeStoreJson", "項目型設定格納値JSON", description="項目型設定格納値のJSON。", data_type="String", required="△"),
                        _param_row("dataseq", "データ連番", description="データ連番。", data_type="Integer", required="△"),
                        _param_row("required", "必須フラグ", description="必須フラグ。", data_type="Integer", required="△"),
                    ],
                ),
                _array_param_row(
                    "kyuyoPaymentNengetsuList",
                    "給与支給年月一覧",
                    description="給与支給年月一覧。",
                    required="△",
                    note="functionId = gaibuDataTorikomiPayment の場合のみ返却",
                    children=[
                        _param_row("year", "年", description="支給年。", data_type="String", data_length="4", required="△"),
                        _param_row("month", "月", description="支給月。", data_type="String", data_length="2", required="△"),
                        _param_row("shimeDay", "締日", description="締日。", data_type="String", data_length="2", required="△"),
                        _param_row("paymentMonthType", "支給月区分", description="支給月区分。", data_type="String", data_length="4", required="△"),
                        _param_row("paymentMonthName", "支給月名称", description="支給月名称。", data_type="String", data_length="64", required="△"),
                        _param_row("paymentDate", "支給年月日", description="支給年月日。", data_type="String", data_length="10", required="△"),
                        _param_row("shimeDate", "締年月日", description="締年月日。", data_type="String", data_length="10", required="△"),
                    ],
                ),
                _array_param_row(
                    "rinjiPaymentNengetsuList",
                    "臨時給与支給年月一覧",
                    description="臨時給与支給年月一覧。",
                    required="△",
                    note="functionId = gaibuDataTorikomiPayment の場合のみ返却",
                    children=[
                        _param_row("year", "年", description="支給年。", data_type="String", data_length="4", required="△"),
                        _param_row("month", "月", description="支給月。", data_type="String", data_length="2", required="△"),
                        _param_row("shimeDay", "締日", description="締日。", data_type="String", data_length="2", required="△"),
                        _param_row("paymentMonthType", "支給月区分", description="支給月区分。", data_type="String", data_length="4", required="△"),
                        _param_row("paymentMonthName", "支給月名称", description="支給月名称。", data_type="String", data_length="64", required="△"),
                        _param_row("paymentDate", "支給年月日", description="支給年月日。", data_type="String", data_length="10", required="△"),
                        _param_row("shimeDate", "締年月日", description="締年月日。", data_type="String", data_length="10", required="△"),
                    ],
                ),
                _array_param_row(
                    "syoyoPaymentNengetsuList",
                    "賞与支給年月一覧",
                    description="賞与支給年月一覧。",
                    required="△",
                    note="functionId = gaibuDataTorikomiPayment の場合のみ返却",
                    children=[
                        _param_row("year", "年", description="支給年。", data_type="String", data_length="4", required="△"),
                        _param_row("month", "月", description="支給月。", data_type="String", data_length="2", required="△"),
                        _param_row("shimeDay", "締日", description="締日。", data_type="String", data_length="2", required="△"),
                        _param_row("paymentMonthType", "支給月区分", description="支給月区分。", data_type="String", data_length="4", required="△"),
                        _param_row("paymentMonthName", "支給月名称", description="支給月名称。", data_type="String", data_length="64", required="△"),
                        _param_row("paymentDate", "支給年月日", description="支給年月日。", data_type="String", data_length="10", required="△"),
                        _param_row("shimeDate", "締年月日", description="締年月日。", data_type="String", data_length="10", required="△"),
                    ],
                ),
                _object_param_row(
                    "condition",
                    "就業勤務モード用条件データ",
                    description="就業勤務取込時に利用する条件情報。",
                    required="△",
                    note="functionId = gaibuDataTorikomiSyugyoKinmu の場合のみ返却",
                    children=[
                        _array_param_row(
                            "taikeiMasterList",
                            "就業体系列表",
                            description="就業勤務取込で利用する体系列表。",
                            required="△",
                            children=[
                                _param_row("taikeiCode", "体系コード", description="体系コード。", data_type="String", data_length="64", required="△"),
                                _param_row("taikeiName", "体系名称", description="体系名称。", data_type="String", data_length="256", required="△"),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ]
    detail_labels = _processing_detail_label_map(response_params)

    config = {
        "cover": {
            "api_name": "外部データ取込画面を表示する",
            "feature_name": "外部データ取込",
            "operation_name": "表示",
        },
        "api_info": {
            "description": "外部データ取込画面の初期表示に必要な権限情報、ファイル設定、機能別の初期データを取得する。",
            "response_note": "successResponse 形式で返却する",
        },
        "request_params": request_params,
        "response_params": response_params,
        "overview": {
            "summary": "外部データ取込画面の初期表示に必要な共通設定と機能別初期データを取得するAPI。",
            "flow_steps": [
                {"label": "開始", "type": "terminal"},
                {"label": "初期表示リクエスト受信", "type": "process"},
                {"label": "権限・共通設定取得", "type": "process"},
                {"label": "機能別初期データ取得", "type": "process"},
                {"label": "初期表示データ返却", "type": "process"},
                {"label": "終了", "type": "terminal"},
            ],
        },
        "sequence": {
            "client_component": "外部データ取込画面",
            "api_title": "外部データ取込初期表示取得API",
            "steps": [
                {
                    "type": "request",
                    "step_no": 1,
                    "trigger": "画面初期表示",
                    "communication": "gaiBuDataTorikomi/show",
                    "description": "functionId を指定して初期表示 API を呼び出す",
                    "params": ["functionId"],
                    "details": [],
                    "db_accesses": [],
                },
                {
                    "type": "backend",
                    "step_no": 2,
                    "description": "ログイン情報から会社コード・アカウントID・基準日を補完し、共通設定を取得する",
                    "db_accesses": [
                        {"op": "r", "table": "subfunctions"},
                        {"op": "r", "table": "role_functions"},
                        {"op": "r", "table": "account_roles"},
                        {"op": "r", "table": "role_groups"},
                        {"op": "r", "table": "functions"},
                    ],
                    "details": [],
                },
                {
                    "type": "backend",
                    "step_no": 3,
                    "description": "functionId が支給データ取込の場合、体系一覧・体系項目一覧・支給年月一覧を取得する",
                    "db_accesses": [
                        {"op": "r", "table": "taikei"},
                        {"op": "r", "table": "taikei_item"},
                        {"op": "r", "table": "kyuyo_select"},
                        {"op": "r", "table": "system_codes"},
                        {"op": "r", "table": "rinji_select"},
                        {"op": "r", "table": "syoyo_select"},
                    ],
                    "details": [],
                },
                {
                    "type": "backend",
                    "step_no": 4,
                    "description": "functionId が就業勤務データ取込の場合、就業体系列表を取得する",
                    "db_accesses": [
                        {"op": "r", "table": "taikei_master"},
                    ],
                    "details": [],
                },
                {
                    "type": "response",
                    "step_no": 5,
                    "trigger": "初期表示データ反映",
                    "status": "httpレスポンス:200",
                    "description": "初期表示データを返却する",
                    "params": ["data"],
                },
            ],
        },
        "processing_detail": {
            "steps": [
                {
                    "title": "初期表示リクエストを受信する",
                    "content": [
                        "リクエストボディから functionId を取得する。",
                    ],
                },
                {
                    "title": "共通コンテキストを補完する",
                    "content": [
                        "ログイン情報から kaisyaCd と accountId を取得し、基準日 baseDate を設定する。",
                        {
                            "type": "mybatis_sql",
                            "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\common\service\DbCommonMapper.xml",
                            "statement_id": "getRoleFunctionDetails",
                            "table_labels": {
                                "subfunctions": "サブ機能",
                                "role_functions": "ロール機能権限",
                                "account_roles": "アカウントロール",
                                "functions": "機能",
                                "role_groups": "ロールグループ",
                            },
                            "column_labels": {
                                "functionid": "機能ID",
                                "subfunction_id": "サブ機能ID",
                                "permissionid": "権限ID",
                                "permission_type": "権限種類区分",
                                "permission": "起動可否",
                                "ipaddress_groupid": "IPアドレスグループID",
                                "strong_permissionid": "強権限ID",
                                "permissioncd_store": "権限コード格納値",
                                "groupid": "グループID",
                                "accountid": "アカウントID",
                                "fromymd": "有効開始日",
                                "toymd": "有効終了日",
                            },
                            "param_labels": {
                                "functionId": "機能ID",
                                "subFunctionId": "サブ機能ID",
                                "permissionIdList": "権限ID一覧",
                                "accountId": "アカウントID",
                                "baseDate": "基準日",
                            },
                        },
                        "Redis の defaultItemStyleJson から日付入力用 itemStyleJson を取得する。",
                        "取込詳細設定の narrow range と default 値を resultMap に格納する。",
                    ],
                },
                {
                    "title": "functionId 別の初期データを取得する",
                    "children": [
                        {
                            "title": "gaibuDataTorikomiPayment の場合",
                            "content": [
                                f"{detail_labels['taikeiList']}を取得する。",
                                {
                                    "type": "mybatis_sql",
                                    "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\kyuyo\kakuninoutput\mapper\KakuninOutputMapper.xml",
                                    "statement_id": "selectPaymentTypeAndTaikeiList",
                                    "table_labels": {
                                        "taikei": "体系",
                                    },
                                    "column_labels": {
                                        "payment_type": "支給区分",
                                        "taikei_code": "体系コード",
                                        "taikei_name": "体系名称",
                                        "kaisyacd": "会社コード",
                                        "hidden": "非表示フラグ",
                                        "fromymd": "有効開始日",
                                        "toymd": "有効終了日",
                                    },
                                    "param_labels": {
                                        "kaisyaCd": "会社コード",
                                        "baseDate": "基準日",
                                    },
                                },
                                f"{detail_labels['taikeiItemList']}を取得する。",
                                {
                                    "type": "mybatis_sql",
                                    "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\kyuyo\gaibudatatorikomi\mapper\GaiBuDataTorikomiMapper.xml",
                                    "statement_id": "selectTaikeiFieldItems",
                                    "table_labels": {
                                        "taikei_item": "体系項目",
                                    },
                                    "column_labels": {
                                        "kaisyacd": "会社コード",
                                        "payment_type": "支給区分",
                                        "payment_deduction_type": "支給控除区分",
                                        "taikei_code": "体系コード",
                                        "taikei_item_code": "体系項目コード",
                                        "item_name": "項目名称",
                                        "item_shortname": "項目略称",
                                        "data_type": "データ型区分",
                                        "data_type_store_json": "データ型設定JSON",
                                        "dataseq": "データ連番",
                                        "hidden": "非表示フラグ",
                                        "kijyunbi": "基準日",
                                    },
                                    "param_labels": {
                                        "kaisyaCd": "会社コード",
                                        "hidden": "非表示フラグ",
                                        "paymentType": "支給区分",
                                        "kijyunbi": "基準日",
                                    },
                                },
                                f"{detail_labels['kyuyoPaymentNengetsuList']}、{detail_labels['rinjiPaymentNengetsuList']}、{detail_labels['syoyoPaymentNengetsuList']}を取得する。",
                                {
                                    "type": "mybatis_sql",
                                    "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\kyuyo\kakuninoutput\mapper\KakuninOutputMapper.xml",
                                    "statement_ids": [
                                        "selectKyuyoPaymentList",
                                        "selectRinjiPaymentList",
                                        "selectSyoyoPaymentList",
                                    ],
                                    "table_labels": {
                                        "kyuyo_select": "給与支給年月",
                                        "rinji_select": "臨時給与支給年月",
                                        "syoyo_select": "賞与支給年月",
                                        "system_codes": "システムコード",
                                    },
                                    "column_labels": {
                                        "year": "年",
                                        "month": "月",
                                        "shime_day": "締日",
                                        "payment_month_type": "支給月区分",
                                        "payment_date": "支給年月日",
                                        "shime_date": "締年月日",
                                        "confirm_type": "確定区分",
                                        "code_itemid": "コード項目ID",
                                        "code": "コード",
                                        "name": "名称",
                                    },
                                    "param_labels": {
                                        "kaisyacd": "会社コード",
                                    },
                                },
                            ],
                        },
                        {
                            "title": "gaibuDataTorikomiSyugyoKinmu の場合",
                            "content": [
                                f"{detail_labels['condition.taikeiMasterList']}を取得する。",
                                {
                                    "type": "mybatis_sql",
                                    "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\kyuyo\gaibudatatorikomi\mapper\GaiBuDataTorikomiMapper.xml",
                                    "statement_id": "selectTaikeiMasterList",
                                    "table_labels": {
                                        "taikei_master": "体系マスタ",
                                    },
                                    "column_labels": {
                                        "taikei_code": "体系コード",
                                        "taikei_name": "体系名称",
                                        "kaisyacd": "会社コード",
                                        "hidden": "非表示フラグ",
                                        "kijyunbi": "基準日",
                                        "sort_order": "並び順",
                                        "fromymd": "有効開始日",
                                        "toymd": "有効終了日",
                                    },
                                    "param_labels": {
                                        "kaisyaCd": "会社コード",
                                        "hidden": "非表示フラグ",
                                        "kijyunbi": "基準日",
                                    },
                                },
                            ],
                        },
                        {
                            "title": "gaibuDataTorikomiSyainKoumoku の場合",
                            "content": [
                                "社員項目取込の基本テンプレートを初期化する。",
                            ],
                        },
                    ],
                },
                {
                    "title": "レスポンスを返却する",
                    "content": [
                        "生成した resultMap を successResponse で包装して返却する。",
                    ],
                }
            ]
        },
    }
    return _specialize_gaibudata_show_config(config, show_context=show_context)


def _specialize_gaibudata_show_config(
    config: dict[str, Any],
    *,
    show_context: dict[str, str] | None = None,
) -> dict[str, Any]:
    context = dict(show_context or {})
    branch = context.get("branch", "generic")
    feature_name = context.get("feature_name") or "外部データ取込"
    operation_name = context.get("operation_name") or "表示"

    cover = config.setdefault("cover", {})
    cover["api_name"] = f"{feature_name}画面を表示する"
    cover["feature_name"] = feature_name
    cover["operation_name"] = operation_name

    api_info = config.setdefault("api_info", {})
    overview = config.setdefault("overview", {})
    sequence = config.setdefault("sequence", {})
    processing_detail = config.setdefault("processing_detail", {})

    if branch == "payment":
        api_info["description"] = (
            f"{feature_name}画面の初期表示に必要な権限情報、ファイル設定、"
            "体系・体系項目・支給年月などの初期データを取得する。"
        )
        overview["summary"] = f"{feature_name}画面の初期表示に必要な共通設定と支給データ向け初期データを取得するAPI。"
    elif branch == "syugyo":
        api_info["description"] = (
            f"{feature_name}画面の初期表示に必要な権限情報、ファイル設定、"
            "就業体系の初期データを取得する。"
        )
        overview["summary"] = f"{feature_name}画面の初期表示に必要な共通設定と就業勤務向け初期データを取得するAPI。"
    elif branch == "syain":
        api_info["description"] = (
            f"{feature_name}画面の初期表示に必要な権限情報とファイル設定を取得し、"
            "社員基本テンプレートを初期化する。"
        )
        overview["summary"] = f"{feature_name}画面の初期表示に必要な共通設定を取得し、社員基本テンプレートを準備するAPI。"

    sequence["client_component"] = f"{feature_name}画面"
    sequence["api_title"] = f"{feature_name}初期表示取得API"

    steps = list(sequence.get("steps") or [])
    if steps:
        steps[0]["communication"] = "show"
        if branch == "payment" and len(steps) >= 5:
            steps = [steps[0], steps[1], steps[2], steps[4]]
        elif branch == "syugyo" and len(steps) >= 5:
            steps = [steps[0], steps[1], steps[3], steps[4]]
        elif branch == "syain" and len(steps) >= 5:
            steps = [
                steps[0],
                steps[1],
                {
                    "type": "backend",
                    "description": "社員項目取込向けに社員基本テンプレートを初期化する",
                    "db_accesses": [],
                    "details": [],
                },
                steps[4],
            ]
        for step_no, step in enumerate(steps, start=1):
            step["step_no"] = step_no
        sequence["steps"] = steps

    response_params = config.get("response_params") or []
    if response_params:
        data_row = response_params[0]
        children = list(data_row.get("children") or [])
        common_names = {
            "kinoPermissionMap",
            "itemStyleJson",
            "filePropertyNarrowRange",
            "filePropertyDefaults",
        }
        payment_names = {
            "taikeiList",
            "taikeiItemList",
            "kyuyoPaymentNengetsuList",
            "rinjiPaymentNengetsuList",
            "syoyoPaymentNengetsuList",
        }
        syugyo_names = {"condition"}
        if branch == "payment":
            keep_names = common_names | payment_names
        elif branch == "syugyo":
            keep_names = common_names | syugyo_names
        elif branch == "syain":
            keep_names = common_names
        else:
            keep_names = common_names | payment_names | syugyo_names
        data_row["children"] = [
            child for child in children
            if str(child.get("param_name") or "") in keep_names
        ]

    detail_steps = list(processing_detail.get("steps") or [])
    if len(detail_steps) >= 4:
        branch_step = detail_steps[2]
        if branch == "payment" and branch_step.get("children"):
            payment_child = deepcopy(branch_step["children"][0])
            payment_child["title"] = "支給データ取込向け初期データを取得する"
            detail_steps[2] = payment_child
        elif branch == "syugyo" and branch_step.get("children"):
            syugyo_child = deepcopy(branch_step["children"][1])
            syugyo_child["title"] = "就業勤務データ取込向け初期データを取得する"
            detail_steps[2] = syugyo_child
        elif branch == "syain":
            detail_steps[2] = {
                "title": "社員項目取込向け初期データを準備する",
                "content": ["社員基本テンプレートを初期化する。"],
            }
        else:
            children = list(branch_step.get("children") or [])
            if len(children) >= 3 and children[2].get("content"):
                children[2]["content"][0] = "社員基本テンプレートを初期化する。"
        processing_detail["steps"] = detail_steps

    return config


def _build_gaibudata_error_check_overrides(
    *,
    method: str,
    url: str,
    error_check_context: dict[str, str] | None = None,
) -> dict[str, Any]:
    context = dict(error_check_context or {})
    feature_name = context.get("feature_name") or "外部データ取込"
    function_id = context.get("function_id") or ""
    branch = context.get("branch", "generic")

    request_params = [
        _param_row(
            "functionId",
            "機能ID",
            description="外部データ取込の対象機能IDを指定する。",
            data_type="String",
            data_length="255",
            required="○",
            example=function_id,
        ),
        _param_row(
            "subfunctionId",
            "取込種類ID",
            description="現在選択中の取込種類IDを指定する。",
            data_type="Integer",
            required="○",
            example="1",
        ),
        _param_row(
            "childSubfunctionId",
            "子取込種類ID",
            description="子取込種類を持つ機能で使用するID。",
            data_type="Integer",
            required="△",
        ),
        _param_row(
            "syugyoTaikei",
            "就業体系コード",
            description="就業勤務データ取込で参照する就業体系コード。",
            data_type="String",
            data_length="64",
            required="△",
            note="functionId = gaibuDataTorikomiSyugyoKinmu の場合に使用する",
        ),
        _param_row(
            "syugyoTani",
            "就業単位",
            description="就業勤務データ取込で使用する単位。",
            data_type="String",
            data_length="16",
            required="△",
            note="functionId = gaibuDataTorikomiSyugyoKinmu の場合に使用する",
        ),
        _param_row(
            "syuukeiTani",
            "集計単位",
            description="就業勤務データ取込で使用する集計単位。",
            data_type="String",
            data_length="16",
            required="△",
            note="functionId = gaibuDataTorikomiSyugyoKinmu の場合に使用する",
        ),
        _array_param_row(
            "itemAssignment",
            "項目割当一覧",
            description="取込列と反映先項目の対応一覧。",
            required="○",
            children=[
                _param_row("col", "取込列番号", description="取込ファイル上の列番号。", data_type="Integer", required="○"),
                _param_row("colName", "取込列名", description="取込ファイル上の列見出し。", data_type="String", required="○"),
                _param_row("key", "反映先項目キー", description="反映先項目を識別するキー。", data_type="String", data_length="255", required="○"),
                _param_row("isKey", "キー項目フラグ", description="重複判定キー列かどうか。", data_type="Boolean", required="△"),
                _param_row("targetItemName", "反映先項目名", description="画面表示用の反映先項目名。", data_type="String", data_length="255", required="△"),
                _param_row("dataTypeStoreJson", "項目型設定格納値JSON", description="必須・桁数・選択肢定義を持つ data_type_store_json。", data_type="String", required="△"),
            ],
        ),
        _object_param_row(
            "fileProperty",
            "ファイルプロパティ",
            description="取込ファイル解析とエラーチェックに使用する設定。",
            required="○",
            children=[
                _param_row("fileCharset", "ファイル文字コード", description="取込ファイルの文字コード。", data_type="Integer", required="○"),
                _param_row("charsetMode", "文字コード選択モード", description="文字コードの判定モード。", data_type="String", data_length="16", required="○"),
                _param_row("excludeColumns", "列除外有無", description="列除外を有効にするかどうか。", data_type="Boolean", required="△"),
                _param_row("excludeColumnsPrefix", "列除外接頭辞", description="除外対象列の接頭辞。", data_type="String", data_length="16", required="△"),
                _param_row("hasNullUpdateString", "NULL更新文字列有無", description="NULL更新文字列を利用するかどうか。", data_type="Boolean", required="△"),
                _param_row("nullUpdateString", "NULL更新文字列", description="NULL更新文字列。", data_type="String", data_length="32", required="△"),
                _param_row("updateEmpty", "項目値を空白に更新", description="空白値更新を許可するかどうか。", data_type="Integer", required="○"),
                _param_row("updateCondition", "空白更新の条件", description="空白更新時の条件コード。", data_type="Integer", required="△"),
                _param_row("dataOverwrite", "データの上書き", description="既存値を上書きするかどうか。", data_type="Integer", required="△"),
                _param_row("duplicateOrder", "重複データの更新順", description="重複行を処理する優先順。", data_type="Integer", required="△"),
                _param_row("optionMatch", "選択肢の照合", description="選択肢値の照合方式。", data_type="Integer", required="△"),
                _param_row("duplicateAssign", "反映先項目の重複割当", description="同一項目への重複割当を許可するかどうか。", data_type="Integer", required="△"),
                _param_row("errorCheck", "エラーチェック方式", description="先頭行基準か各行基準かを示す方式。", data_type="Integer", required="○"),
                _param_row("errorStop", "エラー検出時に中断", description="エラー検出時に取込開始を止めるかどうか。", data_type="Integer", required="△"),
                _param_row("normalUpdate", "正常値の更新", description="正常行のみ更新対象とするかどうか。", data_type="Integer", required="△"),
            ],
        ),
        _array_param_row(
            "torikomiRows",
            "取込行データ一覧",
            description="プレビュー済み取込データを直接渡す場合の行データ一覧。",
            required="△",
            note="fileId または previewCacheKey を指定しない場合に使用する",
            children=[
                _param_row("rowNum", "取込行番号", description="取込ファイル上の行番号。", data_type="Integer", required="△"),
                _param_row("001〜999", "列値", description="3桁列番号をキーにしたセル値。", data_type="String", required="△"),
            ],
        ),
        _param_row("fileId", "ファイルID", description="files.fileid。S3 上の取込元ファイルを特定する。", data_type="Long", required="△"),
        _param_row("objectKey", "S3オブジェクトキー", description="既存互換用の S3 オブジェクトキー。fileId を優先して使用する。", data_type="String", required="△"),
        _param_row("previewCacheKey", "プレビューキャッシュキー", description="プレビュー済み取込行キャッシュのキー。", data_type="String", data_length="255", required="△"),
        _object_param_row(
            "torikomiCondition",
            "取込条件",
            description="申請事由や項目割当を含む取込条件ブロック。",
            required="△",
            children=[
                _param_row("itemAssignment", "項目割当一覧", description="torikomiCondition 内に保持した項目割当一覧。", data_type="Array", required="△"),
                _param_row("syainKoumoku", "社員項目条件", description="社員項目取込の更新条件。", data_type="Object", required="△"),
                _param_row("koteiKoumoku", "固定項目条件", description="固定項目取込の更新条件。", data_type="Object", required="△"),
            ],
        ),
        _array_param_row(
            "targets",
            "チェック対象セル一覧",
            description="セル単位で直接検証対象を指定する一覧。",
            required="△",
            children=[
                _param_row("rowNumber", "取込行番号", description="取込ファイル上の行番号。", data_type="Integer", required="○"),
                _param_row("positionKey", "セル位置キー", description="行番号と列番号を表すセル位置キー。", data_type="String", data_length="32", required="○"),
                _param_row("multiTitle", "複数選択補助表示名", description="マルチタイトルなどの補助表示名。", data_type="String", data_length="255", required="△"),
                _param_row("itemName", "項目名称", description="検証対象の項目名称。", data_type="String", data_length="255", required="△"),
                _param_row("itemKey", "反映先項目キー", description="保存済み key または targetItemKey。", data_type="String", data_length="255", required="○"),
                _param_row("dataTypeStore", "項目型設定格納値JSON", description="data_type_store の JSON 文字列。", data_type="String", required="△"),
                _param_row("updValue", "更新値", description="検証対象セルの入力値。", data_type="Object", required="△"),
                _param_row("reflectHidden", "反映項未設定非表示フラグ", description="選択肢の未設定行を非表示にするフラグ。", data_type="String", data_length="1", required="△"),
            ],
        ),
    ]
    response_params = [
        _object_param_row(
            "data",
            "レスポンスデータ",
            description="successResponse で包まれたエラーチェック結果。",
            required="○",
            children=[
                _param_row("errorCheckProcessId", "エラーチェック処理ID", description="永続化した errorCheck の処理ID。", data_type="Long", required="○"),
                _param_row("processId", "処理ID", description="処理結果参照に使用する processId 文字列。", data_type="String", data_length="20", required="○"),
                _param_row("processStatusClass", "処理状態種別", description="0:処理中 1:正常 2:警告 3:エラー。", data_type="Integer", required="○"),
                _param_row("downloadable", "ダウンロード可否", description="結果ダウンロードが可能かどうか。", data_type="Boolean", required="○"),
                _param_row("successCount", "正常件数", description="正常判定となった行数。", data_type="Integer", required="○"),
                _param_row("warningCount", "警告件数", description="警告判定となった行数。", data_type="Integer", required="○"),
                _param_row("failCount", "エラー件数", description="エラー判定となった行数。", data_type="Integer", required="○"),
                _array_param_row(
                    "headerRow",
                    "ヘッダ行",
                    description="結果一覧の列ヘッダ row_store。",
                    required="○",
                    children=[
                        _param_row("status", "セル状態", description="ヘッダ行では null 固定。", data_type="Integer", required="○"),
                        _param_row("value", "セル値", description="列名。", data_type="String", required="○"),
                        _param_row("messagecd", "メッセージコード", description="ヘッダ行では null 固定。", data_type="String", required="○"),
                    ],
                ),
                _array_param_row(
                    "rowResults",
                    "行別チェック結果一覧",
                    description="永続化済みの行別チェック結果。",
                    required="○",
                    children=[
                        _param_row("lineNo", "取込行番号", description="取込ファイル上の行番号。", data_type="Integer", required="○"),
                        _param_row("importStatusClass", "取込状態区分", description="1:正常 2:警告 3:エラー。", data_type="Integer", required="○"),
                        _param_row("errorMessage", "行エラーメッセージ", description="行全体に対するエラーメッセージ。", data_type="String", required="△"),
                        _array_param_row(
                            "rowStore",
                            "セル結果一覧",
                            description="列順固定の row_store 配列。",
                            required="○",
                            children=[
                                _param_row("status", "セル状態", description="0:処理中 1:正常 2:警告 3:エラー。", data_type="Integer", required="○"),
                                _param_row("value", "セル値", description="セル値。", data_type="String", required="○"),
                                _param_row("messagecd", "メッセージコード", description="MSG_XXXXX または MSG_XXXXX,表示文言。", data_type="String", required="△"),
                            ],
                        ),
                    ],
                ),
                _param_row("totalCount", "総件数", description="フィルタなしの全行件数。", data_type="Long", required="○"),
                _param_row("currentPage", "現在ページ", description="現在ページ番号。", data_type="Integer", required="○"),
                _param_row("pageSize", "ページサイズ", description="返却した行件数。", data_type="Integer", required="○"),
                _param_row("ownerValidated", "オーナー検証済みフラグ", description="結果所有者の検証が完了したかどうか。", data_type="Boolean", required="○"),
            ],
        ),
    ]

    validation_description = "取込対象データの共通エラーチェックを実行する"
    validation_detail = "ValidationEngine.validate(request) を実行して共通バリデーションを行う。"
    if branch == "payment":
        validation_description = "支給データ取込の重複・選択肢・社員存在チェックを実行する"
        validation_detail = "ValidationEngine.validate(request) を実行し、支給体系・支給年月・社員存在の整合を検証する。"
    elif branch == "syugyo":
        validation_description = "就業勤務データ取込の日付・勤務体系・社員存在チェックを実行する"
        validation_detail = "ValidationEngine.validate(request) を実行し、就業体系・勤務日・社員存在の整合を検証する。"
    elif branch == "syain":
        validation_description = "社員項目取込の履歴・代表項目・申請条件チェックを実行する"
        validation_detail = "ValidationEngine.validate(request) を実行し、社員項目の履歴整合・代表項目・申請条件を検証する。"

    return {
        "cover": {
            "api_name": f"{feature_name}取込前エラーチェックを実行する",
            "feature_name": feature_name,
            "operation_name": "エラーチェック",
        },
        "api_info": {
            "description": f"{feature_name}の取込開始前に入力データと項目割当を検証し、永続化済みのチェック結果を返却する。",
            "response_note": "successResponse 形式で返却する",
        },
        "request_params": request_params,
        "response_params": response_params,
        "overview": {
            "summary": f"{feature_name}の取込開始前に共通バリデーションを実行し、行別チェック結果を永続化して返却するAPI。",
            "flow_steps": [
                {"label": "開始", "type": "terminal"},
                {"label": "エラーチェック要求受信", "type": "process"},
                {"label": "対象セル・取込行を正規化", "type": "process"},
                {"label": "共通バリデーション実行", "type": "process"},
                {"label": "結果後処理・永続化", "type": "process"},
                {"label": "永続化済み結果返却", "type": "process"},
                {"label": "終了", "type": "terminal"},
            ],
        },
        "sequence": {
            "client_component": f"{feature_name}画面",
            "api_title": f"{feature_name}エラーチェックAPI",
            "steps": [
                {
                    "type": "request",
                    "step_no": 1,
                    "trigger": "エラーチェック実行",
                    "communication": "errorCheck",
                    "description": "項目割当、ファイル設定、取込データを指定してエラーチェックAPIを呼び出す",
                    "params": ["functionId", "subfunctionId", "itemAssignment", "fileProperty", "torikomiRows", "targets"],
                    "details": [],
                    "db_accesses": [],
                },
                {
                    "type": "backend",
                    "step_no": 2,
                    "description": "normalizeRequest を実行し、targets 未設定時は取込行からチェック対象セルを構築する",
                    "db_accesses": [],
                    "details": [],
                },
                {
                    "type": "backend",
                    "step_no": 3,
                    "description": validation_description,
                    "db_accesses": [],
                    "details": [],
                },
                {
                    "type": "backend",
                    "step_no": 4,
                    "description": "updateEmpty 設定に応じて警告降格を適用し、rowStore を補完する",
                    "db_accesses": [],
                    "details": [],
                },
                {
                    "type": "backend",
                    "step_no": 5,
                    "description": "errorCheck 結果を process_results / process_results_details へ永続化し、集計済み結果を再読込する",
                    "db_accesses": [
                        {"op": "w", "table": "process_results"},
                        {"op": "w", "table": "process_results_details"},
                        {"op": "r", "table": "process_results"},
                        {"op": "r", "table": "process_results_details"},
                    ],
                    "details": [],
                },
                {
                    "type": "response",
                    "step_no": 6,
                    "trigger": "チェック結果反映",
                    "status": "httpレスポンス:200",
                    "description": "永続化済みのエラーチェック結果を返却する",
                    "params": ["data"],
                },
            ],
        },
        "processing_detail": {
            "steps": [
                {
                    "title": "エラーチェックリクエストを受信する",
                    "content": [
                        f"{method} {url} を受け付ける。",
                        "リクエストボディから functionId、subfunctionId、itemAssignment、fileProperty を取得する。",
                    ],
                },
                {
                    "title": "検証対象を正規化する",
                    "content": [
                        "commonService.normalizeRequest(functionId, request) を実行する。",
                        "targets が未設定の場合、buildErrorCheckTargetsFromRequest で itemAssignment と取込行からチェック対象セルを構築する。",
                        "torikomiRows が未設定の場合、fileId または previewCacheKey から取込行を復元する。",
                    ],
                },
                {
                    "title": "共通バリデーションを実行する",
                    "content": [
                        validation_detail,
                        "SubfunctionValidationRule の分岐ごとに業務チェックを適用する。",
                    ],
                },
                {
                    "title": "検証結果を後処理する",
                    "content": [
                        "fileProperty.updateEmpty = 0 の場合、空白セル必須エラーを警告へ降格する。",
                        "hydrateRowStoreFromTargets により rowStore を全列固定構造へ補完する。",
                    ],
                },
                {
                    "title": "エラーチェック結果を永続化する",
                    "content": [
                        "persistErrorCheckProcessTransactionally を実行する。",
                        {
                            "type": "mybatis_sql",
                            "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\kyuyo\gaibudatatorikomi\result\mapper\GaibuProcessResultsMapper.xml",
                            "statement_ids": [
                                "insert",
                                "updateStatusClass",
                                "selectByProcessId",
                            ],
                            "table_labels": {
                                "process_results": "処理結果",
                            },
                            "column_labels": {
                                "processid": "処理ID",
                                "accountid": "アカウントID",
                                "process_type": "処理種別",
                                "title": "タイトル",
                                "functionid": "機能ID",
                                "process_status_class": "処理状態種別",
                                "process_detail": "処理詳細JSON",
                                "created_at": "作成日時",
                                "updated_at": "更新日時",
                            },
                            "param_labels": {
                                "processid": "処理ID",
                                "processStatusClass": "処理状態種別",
                                "functionId": "機能ID",
                                "accountId": "アカウントID",
                            },
                        },
                        {
                            "type": "mybatis_sql",
                            "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\kyuyo\gaibudatatorikomi\result\mapper\GaibuProcessResultsDetailsMapper.xml",
                            "statement_ids": [
                                "batchInsert",
                                "countByStatus",
                                "selectHeaderRow",
                                "selectDataPageByProcessId",
                            ],
                            "table_labels": {
                                "process_results_details": "処理結果明細",
                            },
                            "column_labels": {
                                "processdetailsid": "処理結果明細ID",
                                "processid": "処理ID",
                                "line_no": "行番号",
                                "import_status_class": "取込状態区分",
                                "error_message": "行エラーメッセージ",
                                "row_store": "行明細JSON",
                                "created_at": "作成日時",
                                "updated_at": "更新日時",
                            },
                            "param_labels": {
                                "processid": "処理ID",
                                "importStatusClass": "取込状態区分",
                                "rows": "永続化対象行一覧",
                            },
                        },
                    ],
                },
                {
                    "title": "永続化済み結果を返却する",
                    "content": [
                        "loadPersistedErrorCheckResult(processId) で集計済み結果を再読込する。",
                        "取得した結果を successResponse で包装して返却する。",
                    ],
                },
            ]
        },
    }


def _build_gaibudata_config_load_overrides(
    *,
    method: str,
    url: str,
    config_context: dict[str, str] | None = None,
) -> dict[str, Any]:
    context = dict(config_context or {})
    feature_name = context.get("feature_name") or "外部データ取込"
    function_id = context.get("function_id") or ""

    request_params = [
        _param_row(
            "functionId",
            "機能ID",
            description="外部データ取込の対象機能IDを指定する。",
            data_type="String",
            data_length="255",
            required="○",
            example=function_id,
        ),
        _param_row(
            "subfunctionId",
            "取込種類ID",
            description="現在選択中の取込種類IDを指定する。",
            data_type="Integer",
            required="△",
            example="1",
        ),
        _param_row(
            "conditionId",
            "取込条件ID",
            description="読み込み対象の保存済み取込条件IDを指定する。",
            data_type="Long",
            required="○",
            example="101",
        ),
    ]
    response_params = [
        _object_param_row(
            "data",
            "レスポンスデータ",
            description="successResponse で包まれた取込条件詳細データ。",
            required="○",
            children=[
                _param_row("conditionId", "取込条件ID", description="保存済み取込条件ID。", data_type="Long", required="○"),
                _param_row("kaisyaCd", "会社コード", description="ログイン中会社コード。", data_type="String", data_length="10", required="○"),
                _param_row("functionId", "機能ID", description="対象機能ID。", data_type="String", data_length="255", required="○"),
                _param_row("subfunctionId", "取込種類ID", description="保存時の取込種類ID。", data_type="Integer", required="○"),
                _param_row("sharingType", "共有区分", description="共有区分。", data_type="Integer", required="○"),
                _param_row("title", "タイトル", description="取込条件タイトル。", data_type="String", data_length="255", required="○"),
                _param_row("alt1Title", "外国語名称1", description="外国語名称1。", data_type="String", data_length="255", required="△"),
                _param_row("alt2Title", "外国語名称2", description="外国語名称2。", data_type="String", data_length="255", required="△"),
                _param_row(
                    "processingConditionStore",
                    "処理条件JSON",
                    description="画面復元に使用する正規化済み取込条件JSON。",
                    data_type="String",
                    required="△",
                ),
                _param_row("notes", "備考", description="備考。", data_type="String", data_length="255", required="△"),
                _param_row("updatedAt", "更新日時", description="最終更新日時。", data_type="String", required="△"),
                _param_row("updatedBy", "更新者", description="最終更新者名称。", data_type="String", required="△"),
            ],
        ),
    ]

    return {
        "cover": {
            "api_name": f"{feature_name}条件詳細を読み込む",
            "feature_name": feature_name,
            "operation_name": "条件詳細読込",
        },
        "api_info": {
            "description": (
                f"{feature_name}の項目関連付け設定で選択した保存済み取込条件を1件読み込み、"
                "画面復元用の設定JSONを返却する。"
            ),
            "response_note": "successResponse 形式で返却する",
        },
        "request_params": request_params,
        "response_params": response_params,
        "overview": {
            "summary": f"{feature_name}の保存済み取込条件を1件取得し、画面復元用データを返却するAPI。",
            "flow_steps": [
                {"label": "開始", "type": "terminal"},
                {"label": "条件読込要求受信", "type": "process"},
                {"label": "会社・基準日を補完", "type": "process"},
                {"label": "取込条件詳細を取得", "type": "process"},
                {"label": "処理条件JSONを正規化", "type": "process"},
                {"label": "読込結果返却", "type": "process"},
                {"label": "終了", "type": "terminal"},
            ],
        },
        "sequence": {
            "client_component": f"{feature_name}画面",
            "api_title": f"{feature_name}条件詳細読込API",
            "steps": [
                {
                    "type": "request",
                    "step_no": 1,
                    "trigger": "設定読込",
                    "communication": "config/load",
                    "description": "選択した取込条件IDを指定して条件詳細読込APIを呼び出す",
                    "params": ["functionId", "subfunctionId", "conditionId"],
                    "details": [],
                    "db_accesses": [],
                },
                {
                    "type": "backend",
                    "step_no": 2,
                    "description": "会社コード・基準日・社員氏名計算SQLを補完し、検索条件を正規化する",
                    "db_accesses": [],
                    "details": [],
                },
                {
                    "type": "backend",
                    "step_no": 3,
                    "description": "取込条件詳細と更新者情報を取得する",
                    "db_accesses": [
                        {"op": "r", "table": "processing_conditions"},
                        {"op": "r", "table": "accounts"},
                        {"op": "r", "table": "syain"},
                    ],
                    "details": [],
                },
                {
                    "type": "backend",
                    "step_no": 4,
                    "description": "processingConditionStore を正規化して返却用データを整形する",
                    "db_accesses": [],
                    "details": [],
                },
                {
                    "type": "response",
                    "step_no": 5,
                    "trigger": "読込結果反映",
                    "status": "httpレスポンス:200",
                    "description": "取込条件詳細を返却する",
                    "params": ["data"],
                },
            ],
        },
        "processing_detail": {
            "steps": [
                {
                    "title": "条件読込リクエストを受信する",
                    "content": [
                        "リクエストボディから functionId、subfunctionId、conditionId を取得する。",
                    ],
                },
                {
                    "title": "検索条件を正規化する",
                    "content": [
                        "normalizeRequest(functionId, queryModel) を実行する。",
                        "Redis から会社コード kaisyaCd と基準日 baseDate を補完する。",
                        "社員氏名表示用の calcSelectSql、calcTableSql を内部補完する。",
                    ],
                },
                {
                    "title": "取込条件詳細を取得する",
                    "content": [
                        "GaiBuDataTorikomiMapper.selectConditionById を実行する。",
                        {
                            "type": "mybatis_sql",
                            "mapper_xml": r"E:\WorkSpace\socia2026\back\back\src\main\java\jp\co\fminc\socia\kyuyo\gaibudatatorikomi\mapper\GaiBuDataTorikomiMapper.xml",
                            "statement_id": "selectConditionById",
                            "table_labels": {
                                "processing_conditions": "取込条件",
                                "accounts": "アカウント",
                                "syain": "社員",
                            },
                            "column_labels": {
                                "conditionid": "取込条件ID",
                                "kaisyacd": "会社コード",
                                "functionid": "機能ID",
                                "subfunction_id": "取込種類ID",
                                "sharing_type": "共有区分",
                                "title": "タイトル",
                                "alt1_title": "外国語名称1",
                                "alt2_title": "外国語名称2",
                                "processing_condition_store": "処理条件JSON",
                                "notes": "備考",
                                "updated_at": "更新日時",
                                "updated_by": "更新者",
                                "syainseq": "社員連番",
                                "fromymd": "有効開始日",
                                "toymd": "有効終了日",
                            },
                            "param_labels": {
                                "conditionId": "取込条件ID",
                                "kaisyaCd": "会社コード",
                                "functionId": "機能ID",
                                "baseDate": "基準日",
                                "calcSelectSql": "社員氏名計算SQL(SELECT句)",
                                "calcTableSql": "社員氏名計算SQL(JOIN句)",
                            },
                        },
                    ],
                },
                {
                    "title": "処理条件JSONを正規化する",
                    "content": [
                        "processingConditionStore が空でない場合、normalizeStoredTorikomiSettingCondition で正規化する。",
                        "正規化結果を processingConditionStore に再設定する。",
                    ],
                },
                {
                    "title": "レスポンスを返却する",
                    "content": [
                        "取得した取込条件詳細を successResponse で包装して返却する。",
                    ],
                },
            ]
        },
    }


def _param_row(
    param_name: str,
    item_name: str,
    *,
    description: str,
    data_type: str = "String",
    data_length: str = "-",
    required: str = "△",
    note: str = "",
    example: str = "",
    children: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    row = {
        "param_name": param_name,
        "item_name": item_name,
        "required": required,
        "data_type": data_type,
        "data_length": data_length,
        "description": description,
        "example": example,
        "note": note,
        "depth": 0,
    }
    if children:
        row["children"] = children
    return row


def _object_param_row(
    param_name: str,
    item_name: str,
    *,
    description: str,
    data_type: str = "Object",
    required: str = "△",
    note: str = "",
    children: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return _param_row(
        param_name,
        item_name,
        description=description,
        data_type=data_type,
        required=required,
        note=note,
        children=children,
    )


def _array_param_row(
    param_name: str,
    item_name: str,
    *,
    description: str,
    required: str = "△",
    note: str = "",
    children: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return _param_row(
        param_name,
        item_name,
        description=description,
        data_type="Array",
        required=required,
        note=note,
        children=children,
    )


def _collect_param_item_names(
    params: list[dict[str, Any]],
    *,
    parent_path: str = "",
) -> dict[str, str]:
    labels: dict[str, str] = {}
    for param in params:
        param_name = str(param.get("param_name") or "").strip()
        item_name = str(param.get("item_name") or "").strip()
        if not param_name:
            continue

        path = f"{parent_path}.{param_name}" if parent_path else param_name
        if item_name:
            labels[path] = item_name
            labels.setdefault(param_name, item_name)
            if path.startswith("data."):
                labels.setdefault(path.removeprefix("data."), item_name)
            parts = path.split(".")
            if len(parts) >= 2:
                labels.setdefault(".".join(parts[-2:]), item_name)

        children = param.get("children")
        if isinstance(children, list):
            labels.update(_collect_param_item_names(children, parent_path=path))
    return labels


def _processing_detail_label_map(response_params: list[dict[str, Any]]) -> dict[str, str]:
    raw_labels = _collect_param_item_names(response_params)
    return {
        path: _normalize_processing_detail_label(label)
        for path, label in raw_labels.items()
    }


def _normalize_processing_detail_label(label: str) -> str:
    normalized = str(label or "").strip().rstrip("。")
    normalized = re.sub(r"^(支給データ取込用の)", "", normalized)
    normalized = re.sub(r"^(就業勤務モード用)", "", normalized)
    normalized = re.sub(r"^(就業勤務取込(?:で利用する)?の?)", "", normalized)
    normalized = re.sub(r"^(画面で利用する)", "", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized or str(label or "").strip()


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
