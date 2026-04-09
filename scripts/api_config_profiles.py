"""Route fact adapters for the canonical common API spec standard.

The writer quality standard is shared.
Adapters only decide how a route family feeds facts into that standard.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

try:
    from scripts.api_config_profiles_gaibu import (
        _build_gaibudata_config_load_overrides,
        _build_gaibudata_error_check_overrides,
        _build_gaibudata_show_overrides,
        _parse_gaibudata_config_load_context,
        _parse_gaibudata_error_check_context,
        _parse_gaibudata_show_context,
    )
    from scripts.project_glossary import normalize_glossary_key
except ModuleNotFoundError:  # pragma: no cover - script execution fallback
    from api_config_profiles_gaibu import (
        _build_gaibudata_config_load_overrides,
        _build_gaibudata_error_check_overrides,
        _build_gaibudata_show_overrides,
        _parse_gaibudata_config_load_context,
        _parse_gaibudata_error_check_context,
        _parse_gaibudata_show_context,
    )
    from project_glossary import normalize_glossary_key


CANONICAL_COMMON_API_SPEC_STANDARD = "canonical_common_api_spec"

ProfileBuilder = Callable[..., dict[str, Any]]
ProfileResolver = Callable[[str], dict[str, Any] | None]


@dataclass(frozen=True)
class ApiFactAdapter:
    name: str
    resolve_context: ProfileResolver
    builder: ProfileBuilder
    standard: str = CANONICAL_COMMON_API_SPEC_STANDARD

    def build(self, **kwargs: Any) -> dict[str, Any]:
        context = self.resolve_context(kwargs["url"])
        return self.builder(context=context, **kwargs)


def resolve_api_fact_adapter(url: str) -> ApiFactAdapter:
    for adapter in API_CONFIG_FACT_ADAPTERS:
        context = adapter.resolve_context(url)
        if context is not None:
            return adapter

    raise ValueError(
        "generic fallback は廃止しました。"
        f"共通標準 writer に接続された facts adapter 未対応の API です: {url}"
    )


def resolve_api_config_profile(url: str) -> ApiFactAdapter:
    """Backward-compatible alias kept while callers migrate naming."""
    return resolve_api_fact_adapter(url)


def _exact_path(path: str) -> ProfileResolver:
    def _resolver(url: str) -> dict[str, Any] | None:
        if url == path:
            return {"path": path}
        return None

    return _resolver


def _build_aplaprlist_show_profile(
    *,
    method: str,
    url: str,
    api_name: str,
    description: str,
    analysis_body: dict[str, Any],
    glossary_fields: dict[str, str],
    context: dict[str, Any] | None = None,
    **_: Any,
) -> dict[str, Any]:
    request_params = _build_flat_param_rows(
        analysis_body.get("request_params", []),
        default_description_prefix="リクエストパラメーター",
        glossary_fields=glossary_fields,
    )
    response_params = _build_flat_param_rows(
        analysis_body.get("response_params", []),
        default_description_prefix="レスポンス項目",
        glossary_fields=glossary_fields,
    )
    return {
        "request_params": request_params,
        "response_params": response_params,
        "overview": _build_standard_overview(description),
        "sequence": _build_standard_sequence(
            api_name=api_name,
            method=method,
            url=url,
            request_params=request_params,
            response_params=response_params,
        ),
        "processing_detail": _build_standard_processing_detail(
            method=method,
            url=url,
            request_params=request_params,
            response_params=response_params,
        ),
    }


def _build_aplaprlist_status_profile(
    *,
    method: str,
    url: str,
    api_name: str,
    description: str,
    analysis_body: dict[str, Any],
    glossary_fields: dict[str, str],
    context: dict[str, Any] | None = None,
    **_: Any,
) -> dict[str, Any]:
    request_params = _build_flat_param_rows(
        analysis_body.get("request_params", []),
        default_description_prefix="リクエストパラメーター",
        glossary_fields=glossary_fields,
    )
    response_params = _build_flat_param_rows(
        analysis_body.get("response_params", []),
        default_description_prefix="レスポンス項目",
        glossary_fields=glossary_fields,
    )
    return {
        "request_params": request_params,
        "response_params": response_params,
        "overview": _build_standard_overview(description),
        "sequence": _build_standard_sequence(
            api_name=api_name,
            method=method,
            url=url,
            request_params=request_params,
            response_params=response_params,
        ),
        "processing_detail": _build_standard_processing_detail(
            method=method,
            url=url,
            request_params=request_params,
            response_params=response_params,
        ),
    }


def _build_gaibudata_show_profile(
    *,
    method: str,
    url: str,
    context: dict[str, Any] | None = None,
    **_: Any,
) -> dict[str, Any]:
    return _build_gaibudata_show_overrides(
        method=method,
        url=url,
        show_context=context,
    )


def _build_gaibudata_config_load_profile(
    *,
    method: str,
    url: str,
    context: dict[str, Any] | None = None,
    **_: Any,
) -> dict[str, Any]:
    return _build_gaibudata_config_load_overrides(
        method=method,
        url=url,
        config_context=context,
    )


def _build_gaibudata_error_check_profile(
    *,
    method: str,
    url: str,
    context: dict[str, Any] | None = None,
    **_: Any,
) -> dict[str, Any]:
    return _build_gaibudata_error_check_overrides(
        method=method,
        url=url,
        error_check_context=context,
    )


def _build_flat_param_rows(
    params: list[dict[str, Any]],
    *,
    default_description_prefix: str,
    glossary_fields: dict[str, str],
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


def _build_standard_overview(description: str) -> dict[str, Any]:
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


def _build_standard_sequence(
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


def _build_standard_processing_detail(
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


API_CONFIG_FACT_ADAPTERS = (
    ApiFactAdapter(
        name="aplAprList.show",
        resolve_context=_exact_path("/api/aplAprList/show"),
        builder=_build_aplaprlist_show_profile,
    ),
    ApiFactAdapter(
        name="aplAprList.status",
        resolve_context=_exact_path("/api/aplAprList/status"),
        builder=_build_aplaprlist_status_profile,
    ),
    ApiFactAdapter(
        name="gaibuDataTorikomi.show",
        resolve_context=_parse_gaibudata_show_context,
        builder=_build_gaibudata_show_profile,
    ),
    ApiFactAdapter(
        name="gaibuDataTorikomi.config.load",
        resolve_context=_parse_gaibudata_config_load_context,
        builder=_build_gaibudata_config_load_profile,
    ),
    ApiFactAdapter(
        name="gaibuDataTorikomi.errorCheck",
        resolve_context=_parse_gaibudata_error_check_context,
        builder=_build_gaibudata_error_check_profile,
    ),
)

API_CONFIG_PROFILES = API_CONFIG_FACT_ADAPTERS
