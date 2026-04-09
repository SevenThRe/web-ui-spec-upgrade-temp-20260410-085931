"""Compile raw UI-spec config into a stable doc contract with graph metadata."""

from __future__ import annotations

from copy import deepcopy
from datetime import date
from pathlib import Path


def compile_doc_contract(raw_config: dict) -> dict:
    contract = deepcopy(raw_config or {})
    today = date.today().isoformat()

    component_mode = ((contract.get("component_contract") or {}).get("mode") == "shared_component")
    cover = _normalize_cover(contract, today=today, component_mode=component_mode)
    contract["cover"] = cover

    if component_mode:
        contract["component_contract"] = _normalize_component_contract(contract)
    else:
        contract["processing"] = _normalize_processing(contract)

    contract["screens"] = _normalize_screens(contract, component_mode=component_mode)
    contract["screen_layouts"] = _normalize_screen_layouts(contract)
    contract["overview"] = _normalize_overview(contract, component_mode=component_mode)

    docgraph = _build_docgraph(contract, component_mode=component_mode)
    quality = _assess_contract_quality(contract, component_mode=component_mode)
    prompt_context = _build_prompt_context(contract, quality, component_mode=component_mode)

    contract["docgraph"] = docgraph
    contract["prompt_context"] = prompt_context
    contract["_meta"] = {
        "contract_version": "1.0",
        "component_mode": component_mode,
        "quality_findings": quality,
    }
    return contract


def _normalize_cover(contract: dict, *, today: str, component_mode: bool) -> dict:
    cover = dict(contract.get("cover") or {})
    component_contract = contract.get("component_contract") or {}
    processing = contract.get("processing") or {}
    screens = list(contract.get("screens") or [])

    function_name = (
        cover.get("function_name")
        or component_contract.get("component_name")
        or processing.get("component_name")
        or (screens[0].get("name") if screens else "")
        or "未命名機能"
    )
    function_id = (
        cover.get("function_id")
        or component_contract.get("component_id")
        or _derive_identifier(function_name, fallback="feature")
    )

    return {
        "company": cover.get("company", ""),
        "project": cover.get("project", ""),
        "system": cover.get("system", ""),
        "function_name": function_name,
        "function_id": Path(str(function_id)).stem,
        "author": cover.get("author") or "${username}",
        "create_date": cover.get("create_date") or today,
        "update_date": cover.get("update_date") or cover.get("create_date") or today,
        "update_author": cover.get("update_author") or cover.get("author") or "${username}",
        "mode": "shared_component" if component_mode else "ui_feature",
    }


def _normalize_processing(contract: dict) -> dict:
    processing = dict(contract.get("processing") or {})
    cover = contract.get("cover") or {}
    normalized_apis = []
    for index, api in enumerate(processing.get("apis") or []):
        normalized_apis.append(_normalize_api_block(api, index=index))

    return {
        "component_name": (
            processing.get("component_name")
            or cover.get("function_name")
            or "未命名コンポーネント"
        ),
        "apis": normalized_apis,
    }


def _normalize_api_block(api: dict, *, index: int) -> dict:
    api = dict(api or {})
    request_params = []
    for raw in api.get("request_params") or []:
        if isinstance(raw, dict):
            request_params.append(
                {
                    "name": raw.get("name", ""),
                    "description": raw.get("description", ""),
                }
            )
        elif raw:
            request_params.append({"name": str(raw), "description": ""})

    response_params = []
    for raw in api.get("response_params") or []:
        if isinstance(raw, dict):
            response_params.append(
                {
                    "screen_item": raw.get("screen_item", ""),
                    "response_param": raw.get("response_param", ""),
                    "note": raw.get("note", ""),
                }
            )
        elif raw:
            response_params.append({"screen_item": str(raw), "response_param": "", "note": ""})

    action_type = api.get("action_type") or ("初期表示" if index == 0 else f"操作{index}")
    action_number = api.get("action_number")
    if index > 0 and action_number in (None, ""):
        action_number = index

    return {
        "name": api.get("name", ""),
        "action_type": action_type,
        "action_number": action_number,
        "request_params": request_params,
        "response_description": api.get("response_description", ""),
        "display_mode": api.get("display_mode") or "■ブロック表示",
        "response_params": response_params,
        "notes": [str(note) for note in (api.get("notes") or []) if str(note).strip()],
    }


def _normalize_component_contract(contract: dict) -> dict:
    component = dict(contract.get("component_contract") or {})
    cover = contract.get("cover") or {}
    component_id = Path(str(component.get("component_id") or cover.get("function_id") or "component")).stem
    component_name = component.get("component_name") or cover.get("function_name") or component_id

    normalized_props = []
    for raw in component.get("props") or []:
        if isinstance(raw, dict):
            normalized_props.append(
                {
                    "name": raw.get("name", ""),
                    "type": raw.get("type"),
                    "default": raw.get("default"),
                    "description": raw.get("description", ""),
                }
            )
        elif raw:
            normalized_props.append({"name": str(raw), "type": None, "default": None, "description": ""})

    normalized_events = []
    for raw in component.get("events") or []:
        if not isinstance(raw, dict):
            normalized_events.append({"name": str(raw), "payload_labels": [], "notes": []})
            continue
        normalized_events.append(
            {
                "name": raw.get("name", ""),
                "payload_labels": list(raw.get("payload_labels") or []),
                "notes": [str(note) for note in (raw.get("notes") or []) if str(note).strip()],
            }
        )

    usage_example = dict(component.get("usage_example") or {})
    usage_lines = usage_example.get("lines") or []
    if not usage_lines:
        usage_lines = _build_component_usage_lines(component_id, normalized_props, normalized_events)
        usage_example["lines"] = usage_lines

    visual_rules = list(component.get("visual_rules") or [])
    summary = component.get("summary") or f"{component_name} の共有コンポーネント仕様を定義する"

    return {
        **component,
        "mode": "shared_component",
        "component_id": component_id,
        "component_name": component_name,
        "summary": summary,
        "props": normalized_props,
        "events": normalized_events,
        "usage_example": usage_example,
        "visual_rules": visual_rules,
        "drift_candidates": list(component.get("drift_candidates") or []),
    }


def _build_component_usage_lines(component_id: str, props: list[dict], events: list[dict]) -> list[str]:
    tag = component_id[0].lower() + component_id[1:] if component_id else "component"
    lines = [f"<{tag}"]
    for prop in props[:8]:
        if prop.get("name"):
            lines.append(f'  :{prop["name"]}="{prop["name"]}"')
    for event in events[:3]:
        if event.get("name"):
            lines.append(f'  @{event["name"]}="{event["name"]}"')
    lines.append("/>")
    return lines


def _normalize_screens(contract: dict, *, component_mode: bool) -> list[dict]:
    screens = [deepcopy(screen) for screen in (contract.get("screens") or [])]
    if screens:
        for index, screen in enumerate(screens, start=1):
            screen.setdefault("name", f"画面{index}")
            normalized_objects = []
            for object_index, obj in enumerate(screen.get("objects") or [], start=1):
                normalized_objects.append(
                    {
                        "no": obj.get("no", object_index),
                        "name": obj.get("name", f"オブジェクト{object_index}"),
                        "type": obj.get("type", "ラベル"),
                        "attributes": list(obj.get("attributes") or []),
                        "actions": list(obj.get("actions") or []),
                        "display_controls": list(obj.get("display_controls") or []),
                        "error_definitions": list(obj.get("error_definitions") or []),
                        "apis": _normalize_object_api_links(obj.get("apis"), obj.get("api")),
                    }
                )
            screen["objects"] = _map_object_apis_from_processing(
                normalized_objects,
                contract.get("processing", {}).get("apis") or [],
            )
        return screens

    if component_mode:
        return [_build_component_screen(contract)]
    return [_build_standard_screen_from_processing(contract)]


def _normalize_object_api_links(api_values, single_api) -> list:
    normalized = []
    raw_values = list(api_values or [])
    if not raw_values and single_api:
        raw_values = [single_api]
    for value in raw_values:
        if isinstance(value, dict):
            normalized.append({"name": value.get("name", ""), "id": value.get("id")})
        elif value:
            normalized.append({"name": str(value), "id": None})
    return normalized


def _map_object_apis_from_processing(objects: list[dict], processing_apis: list[dict]) -> list[dict]:
    if not processing_apis:
        return objects

    by_number = {
        str(api.get("action_number")): api
        for api in processing_apis
        if api.get("action_number") not in (None, "")
    }
    by_action_name = {
        str(api.get("action_type")): api
        for api in processing_apis
        if api.get("action_type")
    }

    for obj in objects:
        if obj.get("apis"):
            continue
        matched = by_number.get(str(obj.get("no"))) or by_action_name.get(str(obj.get("name")))
        if matched and matched.get("name"):
            obj["apis"] = [{"name": matched["name"], "id": matched.get("action_number")}]
    return objects


def _build_component_screen(contract: dict) -> dict:
    component = contract.get("component_contract") or {}
    screen_name = component.get("component_name") or contract.get("cover", {}).get("function_name") or "共有コンポーネント"
    objects = [
        {
            "no": 1,
            "name": "コンポーネント概要",
            "type": "ラベル",
            "attributes": [],
            "actions": [component.get("summary", "")],
            "display_controls": ["常時表示する"],
            "error_definitions": [],
            "apis": [],
        }
    ]
    for index, event in enumerate(component.get("events") or [], start=2):
        notes = list(event.get("notes") or [])
        if not notes:
            notes = [f'{event.get("name", "")} を親コンポーネントへ通知する']
        objects.append(
            {
                "no": index,
                "name": event.get("name", f"イベント{index - 1}"),
                "type": "ボタン",
                "attributes": [],
                "actions": notes,
                "display_controls": ["利用可能な場合に表示する"],
                "error_definitions": [],
                "apis": [],
            }
        )
    return {"name": screen_name, "objects": objects}


def _build_standard_screen_from_processing(contract: dict) -> dict:
    processing = contract.get("processing") or {}
    component_name = processing.get("component_name") or contract.get("cover", {}).get("function_name") or "画面"
    objects = []
    for index, api in enumerate(processing.get("apis") or [], start=1):
        if api.get("action_type") == "初期表示":
            continue
        actions = [api.get("response_description")] if api.get("response_description") else [f'{api.get("name", "")} を呼び出す']
        objects.append(
            {
                "no": api.get("action_number", index),
                "name": api.get("action_type", f"操作{index}"),
                "type": "ボタン",
                "attributes": [],
                "actions": [action for action in actions if action],
                "display_controls": ["常時表示する"],
                "error_definitions": [],
                "apis": [{"name": api.get("name", ""), "id": api.get("action_number")}],
            }
        )
    if not objects:
        objects.append(
            {
                "no": 1,
                "name": component_name,
                "type": "パネル",
                "attributes": [],
                "actions": ["初期表示データを画面へ反映する"],
                "display_controls": ["常時表示する"],
                "error_definitions": [],
                "apis": [],
            }
        )
    return {"name": component_name, "objects": objects}


def _normalize_screen_layouts(contract: dict) -> list[dict]:
    screen_layouts = [deepcopy(item) for item in (contract.get("screen_layouts") or [])]
    screens = list(contract.get("screens") or [])
    if not screen_layouts:
        for screen in screens:
            screen_name = str(screen.get("name") or "画面").strip()
            screen_layouts.append(
                {
                    "template_sheet": "外部-画面レイアウト-現職エリア",
                    "output_name": f"外部-画面レイアウト-{screen_name}",
                }
            )
        return screen_layouts

    for index, layout in enumerate(screen_layouts):
        if not layout.get("output_name"):
            if index < len(screens):
                layout["output_name"] = f'外部-画面レイアウト-{screens[index].get("name", f"画面{index + 1}")}'
            else:
                layout["output_name"] = layout.get("template_sheet") or f"外部-画面レイアウト-画面{index + 1}"
        layout.setdefault("template_sheet", "外部-画面レイアウト-現職エリア")
    return screen_layouts


def _normalize_overview(contract: dict, *, component_mode: bool) -> dict:
    overview = dict(contract.get("overview") or {})
    screens = list(contract.get("screens") or [])
    cover = contract.get("cover") or {}

    if not overview.get("description"):
        overview["description"] = _derive_overview_description(contract, component_mode=component_mode)

    if not overview.get("screens"):
        overview["screens"] = [
            {
                "name": screen.get("name", f"画面{index}"),
                "descriptions": _derive_screen_descriptions(screen, contract, component_mode=component_mode),
            }
            for index, screen in enumerate(screens, start=1)
        ]

    if not overview.get("flow_description"):
        overview["flow_description"] = _derive_flow_description(contract, component_mode=component_mode)

    if not overview.get("screens"):
        overview["screens"] = [{"name": cover.get("function_name", "画面"), "descriptions": []}]

    return overview


def _derive_overview_description(contract: dict, *, component_mode: bool) -> str:
    cover = contract.get("cover") or {}
    if component_mode:
        component = contract.get("component_contract") or {}
        event_names = [event.get("name") for event in (component.get("events") or []) if event.get("name")]
        if event_names:
            return (
                f'{cover.get("function_name", "共有コンポーネント")}の仕様を定義する。\n'
                f'・主な連携イベント: {", ".join(event_names)}'
            )
        return f'{cover.get("function_name", "共有コンポーネント")}の仕様を定義する。'

    processing = contract.get("processing") or {}
    api_names = [api.get("name") for api in (processing.get("apis") or []) if api.get("name")]
    if api_names:
        return (
            f'{cover.get("function_name", "機能")}のUI仕様を定義する。\n'
            f'・関連API: {", ".join(api_names[:3])}'
        )
    return f'{cover.get("function_name", "機能")}のUI仕様を定義する。'


def _derive_screen_descriptions(screen: dict, contract: dict, *, component_mode: bool) -> list[str]:
    objects = list(screen.get("objects") or [])
    if component_mode:
        event_names = [obj.get("name") for obj in objects[1:4] if obj.get("name")]
        if event_names:
            return [f'主要な操作イベント {", ".join(event_names)} を提供する']
        return ["共有コンポーネントの表示仕様を定義する"]

    api_names = []
    for obj in objects:
        for api in obj.get("apis") or []:
            name = api.get("name") if isinstance(api, dict) else str(api)
            if name and name not in api_names:
                api_names.append(name)
    if api_names:
        return [f'関連API {", ".join(api_names[:3])} を利用して画面表示を制御する']
    if objects:
        return [f'{len(objects)}件のUIオブジェクトの表示・操作仕様を定義する']
    return ["画面仕様を定義する"]


def _derive_flow_description(contract: dict, *, component_mode: bool) -> str:
    if component_mode:
        component = contract.get("component_contract") or {}
        lines = [
            "・共有コンポーネント利用の流れを以下に示す。",
            "1. 親コンポーネントから props を受け取る",
        ]
        if component.get("events"):
            lines.append("2. ユーザー操作に応じてイベントを emit する")
            lines.append("3. 呼出元がイベントを受けて状態を更新する")
        else:
            lines.append("2. 受け取った props に応じて表示を切り替える")
        return "\n".join(lines)

    processing = contract.get("processing") or {}
    lines = ["・処理フローを以下に示す。"]
    apis = list(processing.get("apis") or [])
    if apis:
        first = apis[0]
        lines.append(f'1. {first.get("action_type", "初期表示")}で {first.get("name", "API")} を呼び出す')
        for index, api in enumerate(apis[1:], start=2):
            lines.append(f'{index}. {api.get("action_type", f"操作{index - 1}")}で {api.get("name", "API")} を呼び出す')
        lines.append(f'{len(apis) + 1}. レスポンスを画面へ反映する')
    else:
        lines.append("1. 画面を初期表示する")
    return "\n".join(lines)


def _build_docgraph(contract: dict, *, component_mode: bool) -> dict:
    nodes = []
    edges = []
    seen_nodes = set()
    seen_edges = set()

    def add_node(node_id: str, node_type: str, label: str, **extra) -> None:
        key = (node_id, node_type)
        if key in seen_nodes:
            return
        seen_nodes.add(key)
        payload = {"id": node_id, "type": node_type, "label": label}
        payload.update(extra)
        nodes.append(payload)

    def add_edge(source: str, target: str, edge_type: str, **extra) -> None:
        key = (source, target, edge_type)
        if key in seen_edges:
            return
        seen_edges.add(key)
        payload = {"from": source, "to": target, "type": edge_type}
        payload.update(extra)
        edges.append(payload)

    feature_id = contract.get("cover", {}).get("function_id", "feature")
    feature_node = f"feature:{feature_id}"
    add_node(feature_node, "feature", contract.get("cover", {}).get("function_name", feature_id))

    for index, screen in enumerate(contract.get("screens") or [], start=1):
        screen_node = f"screen:{index}"
        add_node(screen_node, "screen", screen.get("name", f"画面{index}"))
        add_edge(feature_node, screen_node, "contains_screen")
        for obj in screen.get("objects") or []:
            obj_node = f"screen:{index}:object:{obj.get('no')}"
            add_node(obj_node, "ui_object", obj.get("name", f"オブジェクト{obj.get('no')}"))
            add_edge(screen_node, obj_node, "contains_object")
            for api in obj.get("apis") or []:
                api_name = api.get("name") if isinstance(api, dict) else str(api)
                if not api_name:
                    continue
                api_node = f"api:{api_name}"
                add_node(api_node, "processing_api", api_name)
                add_edge(obj_node, api_node, "maps_to_api")

    if component_mode:
        component = contract.get("component_contract") or {}
        component_node = f"component:{component.get('component_id', 'component')}"
        add_node(component_node, "component", component.get("component_name", "component"))
        add_edge(feature_node, component_node, "contains_component")
        for prop in component.get("props") or []:
            prop_name = prop.get("name", "")
            if not prop_name:
                continue
            prop_node = f"component_prop:{prop_name}"
            add_node(prop_node, "component_prop", prop_name)
            add_edge(component_node, prop_node, "declares_prop")
        for event in component.get("events") or []:
            event_name = event.get("name", "")
            if not event_name:
                continue
            event_node = f"component_event:{event_name}"
            add_node(event_node, "component_event", event_name)
            add_edge(component_node, event_node, "declares_event")
    else:
        for api in (contract.get("processing") or {}).get("apis") or []:
            api_name = api.get("name", "")
            if not api_name:
                continue
            api_node = f"api:{api_name}"
            add_node(api_node, "processing_api", api_name)
            for request_param in api.get("request_params") or []:
                name = request_param.get("name", "")
                if name:
                    param_node = f"request_param:{name}"
                    add_node(param_node, "request_param", name)
                    add_edge(api_node, param_node, "requires_request_param")
            for response_param in api.get("response_params") or []:
                name = response_param.get("response_param", "")
                if name:
                    param_node = f"response_param:{name}"
                    add_node(param_node, "response_param", name)
                    add_edge(api_node, param_node, "returns_response_param")

    by_type = {}
    for node in nodes:
        by_type[node["type"]] = by_type.get(node["type"], 0) + 1

    return {
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "by_type": by_type,
        },
    }


def _assess_contract_quality(contract: dict, *, component_mode: bool) -> list[dict]:
    findings = []
    if not contract.get("overview", {}).get("description"):
        findings.append({"severity": "warning", "code": "overview_description_missing", "message": "overview.description was inferred as empty"})
    if not contract.get("screen_layouts"):
        findings.append({"severity": "error", "code": "screen_layouts_missing", "message": "No screen layouts are available"})
    if component_mode:
        component = contract.get("component_contract") or {}
        if not component.get("props"):
            findings.append({"severity": "warning", "code": "component_props_missing", "message": "No component props were provided"})
        if not component.get("events"):
            findings.append({"severity": "warning", "code": "component_events_missing", "message": "No component events were provided"})
    else:
        processing = contract.get("processing") or {}
        if not processing.get("apis"):
            findings.append({"severity": "warning", "code": "processing_apis_missing", "message": "No processing API blocks were provided"})
        for screen in contract.get("screens") or []:
            for obj in screen.get("objects") or []:
                if not obj.get("apis"):
                    findings.append(
                        {
                            "severity": "warning",
                            "code": "layout_object_api_unmapped",
                            "message": f'Object {obj.get("name")} has no mapped API',
                        }
                    )
    return findings


def _build_prompt_context(contract: dict, quality_findings: list[dict], *, component_mode: bool) -> dict:
    overview = contract.get("overview") or {}
    context = {
        "feature_name": contract.get("cover", {}).get("function_name", ""),
        "feature_id": contract.get("cover", {}).get("function_id", ""),
        "mode": "shared_component" if component_mode else "ui_feature",
        "overview_description": overview.get("description", ""),
        "screen_names": [screen.get("name", "") for screen in (contract.get("screens") or [])],
        "quality_focus": [item["message"] for item in quality_findings if item.get("severity") != "info"],
    }
    if component_mode:
        component = contract.get("component_contract") or {}
        context["component_props"] = [prop.get("name", "") for prop in component.get("props") or []]
        context["component_events"] = [event.get("name", "") for event in component.get("events") or []]
    else:
        processing = contract.get("processing") or {}
        context["processing_actions"] = [
            {
                "action_type": api.get("action_type", ""),
                "api_name": api.get("name", ""),
                "request_param_count": len(api.get("request_params") or []),
                "response_param_count": len(api.get("response_params") or []),
            }
            for api in processing.get("apis") or []
        ]
    return context


def _derive_identifier(value: str, *, fallback: str) -> str:
    normalized = []
    for char in str(value):
        if char.isalnum():
            normalized.append(char.lower())
        else:
            normalized.append("_")
    result = "_".join(part for part in "".join(normalized).split("_") if part)
    return result or fallback
