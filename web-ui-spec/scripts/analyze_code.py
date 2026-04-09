#!/usr/bin/env python3
"""Spring Boot + Vue analysis helper for UI-spec generation."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


FRONTEND_DIRS = [
    "src/views", "src/pages", "src/components", "src/features",
    "src/composables", "src/api", "src/services", "src/stores",
    "frontend/src", "web/src", "client/src",
]
BACKEND_DIRS = ["src/main/java", "backend/src/main/java", "server/src/main/java"]
MYBATIS_DIRS = [
    "src/main/resources/mapper",
    "src/main/resources/mybatis",
    "src/main/resources",
    "backend/src/main/resources/mapper",
]
API_CALL_PATTERNS = [
    r'(?:axios|api|http|client|request)\s*\.\s*(get|post|put|delete|patch)\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
    r'fetch\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
    r'\$http\s*\.\s*(get|post|put|delete)\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
    r'\w*[Aa]pi\w*\s*\.\s*(get|post|put|delete)\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
]
MAP_GET_PATTERN = re.compile(r'(?:map|param|params|req|request|data|result)\s*\.get\s*\(\s*["\']([^"\']+)["\']\s*\)', re.IGNORECASE)
MAP_PUT_PATTERN = re.compile(r'(?:map|result|resp|response|data)\s*\.put\s*\(\s*["\']([^"\']+)["\']\s*,', re.IGNORECASE)
MYBATIS_PARAM_PATTERN = re.compile(r'#\{([^}]+)\}')
VUE_BINDING_PATTERNS = [
    re.compile(r'v-model\s*=\s*["\'](?:\w+\.)*(\w+)["\']'),
    re.compile(r':\w+\s*=\s*["\'](?:\w+\.)*(\w+)["\']'),
    re.compile(r'\{\{\s*(?:\w+\.)*(\w+)\s*\}\}'),
    re.compile(r'v-if\s*=\s*["\'][^"\']*?\.(\w+)[^"\']*?["\']'),
]
DOCBLOCK_PROPERTY_PATTERN = re.compile(r'@property\s+(\w+)\s+(.+)')
COMPONENT_NAME_PATTERN = re.compile(r'name\s*:\s*["\']([^"\']+)["\']')
HEADER_SUMMARY_PATTERN = re.compile(r'機能要約\s*:\s*(.+)')
EMIT_USAGE_PATTERN = re.compile(r'emit\s*\(\s*["\']([^"\']+)["\']\s*(?:,\s*(.*?))?\)', re.DOTALL)
USAGE_PROP_PATTERN = re.compile(r':([A-Za-z_]\w*)\s*=')
USAGE_EVENT_PATTERN = re.compile(r'@([A-Za-z_]\w*)\s*=')
KNOWN_COMPONENT_HELPERS = {
    "getItemBgType": "項目グループ区分・マルチ項目・タイル区分に応じた背景色種別を決定する",
    "widthBoxes": "12分割の配置状態を算出し、利用可否と色分けを決定する",
    "widthSetting": "幅設定クリック時に配置状態を更新し、widthSetting イベントを emit する",
    "sortOrderChange": "昇順・降順の切替時に sortOrderClick を emit する",
    "checkBoxOnChange": "チェックボックス変更を checkBoxOnChange イベントへ中継する",
}


def find_project_root(start_path: str) -> Path:
    path = Path(start_path).resolve()
    for parent in [path] + list(path.parents):
        if (parent / "pom.xml").exists() or (parent / "package.json").exists():
            return parent
    return path


def find_vue_components(project_root: Path, feature_terms: List[str]) -> List[Path]:
    results = []
    lowered = [term.lower() for term in feature_terms]
    for directory in FRONTEND_DIRS:
        search_dir = project_root / directory
        if not search_dir.exists():
            continue
        for file_path in search_dir.rglob("*.vue"):
            stem = file_path.stem.lower()
            if any(term in stem for term in lowered):
                results.append(file_path)
                continue
            if any(term in _read_head(file_path, 80).lower() for term in lowered):
                results.append(file_path)
    return list(dict.fromkeys(results))


def find_api_services(project_root: Path, feature_terms: List[str]) -> List[Path]:
    results = []
    lowered = [term.lower() for term in feature_terms]
    for directory in FRONTEND_DIRS:
        search_dir = project_root / directory
        if not search_dir.exists():
            continue
        for ext in ("*.ts", "*.js"):
            for file_path in search_dir.rglob(ext):
                stem = file_path.stem.lower()
                if any(term in stem for term in lowered):
                    results.append(file_path)
                    continue
                if any(marker in str(file_path).lower() for marker in ("api", "composable", "service", "store")):
                    if any(term in _read_head(file_path, 50).lower() for term in lowered):
                        results.append(file_path)
    return list(dict.fromkeys(results))


def find_controller_by_url(project_root: Path, url_path: str) -> List[Path]:
    results = []
    parts = [part for part in url_path.split("/") if part and part not in ("api", "v1", "v2")]
    for directory in BACKEND_DIRS:
        search_dir = project_root / directory
        if not search_dir.exists():
            continue
        for file_path in search_dir.rglob("*.java"):
            try:
                content = file_path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if ("@RestController" in content or "@Controller" in content) and any(
                f'"{part}"' in content or f"'{part}'" in content for part in parts
            ):
                results.append(file_path)
    return list(dict.fromkeys(results))


def find_controller_by_feature(project_root: Path, feature_terms: List[str]) -> List[Path]:
    results = []
    lowered = [term.lower() for term in feature_terms]
    for directory in BACKEND_DIRS:
        search_dir = project_root / directory
        if not search_dir.exists():
            continue
        for file_path in search_dir.rglob("*Controller*.java"):
            stem = file_path.stem.lower()
            if any(term in stem for term in lowered):
                results.append(file_path)
                continue
            if any(term in _read_head(file_path, 30).lower() for term in lowered):
                results.append(file_path)
    return list(dict.fromkeys(results))


def find_service_from_controller(project_root: Path, controller_file: Path) -> List[Path]:
    try:
        content = controller_file.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    service_names = re.findall(r'(?:private|protected)\s+(\w+Service)\s+\w+', content)
    for _, class_name in re.findall(r'import\s+([\w.]+\.(\w+Service))\s*;', content):
        if class_name not in service_names:
            service_names.append(class_name)
    results = []
    for directory in BACKEND_DIRS:
        search_dir = project_root / directory
        if not search_dir.exists():
            continue
        for service_name in service_names:
            for pattern in (f"*{service_name}Impl.java", f"*{service_name}.java"):
                results.extend(search_dir.rglob(pattern))
    return list(dict.fromkeys(results))


def find_mapper_from_service(project_root: Path, service_file: Path) -> Tuple[List[Path], List[Path]]:
    try:
        content = service_file.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return [], []
    mapper_names = re.findall(r'(?:private|protected)\s+(\w+Mapper)\s+\w+', content)
    for _, class_name in re.findall(r'import\s+([\w.]+\.(\w+(?:Mapper|DAO|Dao)))\s*;', content):
        if class_name not in mapper_names:
            mapper_names.append(class_name)
    java_mappers: List[Path] = []
    xml_mappers: List[Path] = []
    for directory in BACKEND_DIRS:
        search_dir = project_root / directory
        if search_dir.exists():
            for mapper_name in mapper_names:
                java_mappers.extend(search_dir.rglob(f"*{mapper_name}.java"))
    for directory in MYBATIS_DIRS:
        xml_dir = project_root / directory
        if xml_dir.exists():
            for mapper_name in mapper_names:
                xml_mappers.extend(xml_dir.rglob(f"*{mapper_name}*.xml"))
    return list(dict.fromkeys(java_mappers)), list(dict.fromkeys(xml_mappers))


def extract_api_calls_from_vue(file_path: Path) -> List[Dict]:
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    results = []
    for pattern in API_CALL_PATTERNS:
        for match in re.finditer(pattern, content):
            groups = match.groups()
            method, url = (groups[0], groups[1]) if len(groups) == 2 else ("GET", groups[0])
            body_match = re.search(r',\s*\{([^}]{0,500})\}', content[match.end():match.end() + 800])
            request_keys = re.compile(r'(\w+)\s*:').findall(body_match.group(1)) if body_match else []
            results.append({
                "method": method.upper() if method else "GET",
                "url": url,
                "request_keys_vue": request_keys,
                "source_file": str(file_path),
                "confidence": "MEDIUM",
            })
    return results


def extract_map_keys_from_java(file_path: Path) -> Dict[str, List[Dict]]:
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return {"request": [], "response": []}
    request_params = []
    response_params = []
    for match in MAP_GET_PATTERN.finditer(content):
        request_params.append({
            "name": match.group(1),
            "source": f"java_map_get:{file_path.name}",
            "confidence": "HIGH" if "Mapper" not in file_path.name else "MEDIUM",
            "context_hint": _context_slice(content, match.start(), match.end()),
        })
    for match in MAP_PUT_PATTERN.finditer(content):
        response_params.append({
            "name": match.group(1),
            "source": f"java_map_put:{file_path.name}",
            "confidence": "HIGH",
            "context_hint": _context_slice(content, match.start(), match.end()),
        })
    return {"request": _deduplicate_params(request_params), "response": _deduplicate_params(response_params)}


def extract_mybatis_params(file_path: Path) -> Dict[str, List[Dict]]:
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return {"input": [], "result": []}
    input_params = []
    result_mappings = []
    for match in MYBATIS_PARAM_PATTERN.finditer(content):
        raw = match.group(1)
        input_params.append({
            "name": raw.split(".")[-1].strip(),
            "source": f"mybatis_xml:{file_path.name}",
            "confidence": "HIGH",
            "context_hint": f"MyBatis SQL parameter: #{{{raw}}}",
        })
    for match in re.finditer(r'<result\s+[^>]*property=["\'](\w+)["\'][^>]*>', content):
        result_mappings.append({
            "name": match.group(1),
            "source": f"mybatis_resultmap:{file_path.name}",
            "confidence": "HIGH",
            "context_hint": "MyBatis ResultMap property",
        })
    return {"input": _deduplicate_params(input_params), "result": _deduplicate_params(result_mappings)}


def extract_vue_template_bindings(file_path: Path) -> List[Dict]:
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    template_match = re.search(r'<template>(.*?)</template>', content, re.DOTALL)
    template_content = template_match.group(1) if template_match else content
    results = []
    seen = set()
    for pattern in VUE_BINDING_PATTERNS:
        for match in pattern.finditer(template_content):
            key = match.group(1)
            if key in seen or key in {"class", "style", "key", "ref", "id", "true", "false", "null"}:
                continue
            seen.add(key)
            results.append({
                "name": key,
                "source": f"vue_template:{file_path.name}",
                "confidence": "MEDIUM",
                "context_hint": "Vue template binding",
            })
    return results


def extract_component_contract(component_file: Path, component_id: Optional[str] = None) -> Dict:
    content = component_file.read_text(encoding="utf-8", errors="ignore")
    docblock_props = _extract_docblock_properties(content)
    props = _extract_define_props(content, docblock_props)
    events = _extract_component_events(content)
    helper_hints = _extract_component_helpers(content)
    resolved_id = component_id or ("itemBox" if component_file.stem.lower() == "itembox" else component_file.stem)
    component_name = (_extract_component_name(content) or resolved_id).strip()
    summary_match = HEADER_SUMMARY_PATTERN.search(content)
    summary = summary_match.group(1).strip() if summary_match else f"{component_name} の共有コンポーネント契約"
    return {
        "component_file": str(component_file),
        "component_contract": {
            "mode": "shared_component",
            "component_id": resolved_id,
            "component_name": component_name,
            "summary": summary,
            "props": props,
            "events": events,
            "usage_example": {"lines": _build_component_usage_example(props, resolved_id)},
            "visual_rules": helper_hints,
        },
        "layout_hints": helper_hints,
        "drift_candidates": _build_component_drift_candidates(docblock_props, props),
    }


def analyze_feature(project_root_str: str, feature: str) -> Dict:
    project_root = Path(project_root_str).resolve()
    feature_terms = _expand_feature_terms(feature)
    result = {
        "feature": feature,
        "project_root": str(project_root),
        "discovered_files": {"vue_components": [], "api_services": [], "controllers": [], "services": [], "mappers": [], "mybatis_xml": []},
        "api_calls": [],
        "request_params": [],
        "response_params": [],
        "uncertain": [],
        "llm_context_files": [],
    }
    vue_files = find_vue_components(project_root, feature_terms)
    api_files = find_api_services(project_root, feature_terms)
    controllers = find_controller_by_feature(project_root, feature_terms)
    all_services: List[Path] = []
    all_mappers: List[Path] = []
    all_xmls: List[Path] = []
    for controller in controllers:
        all_services.extend(find_service_from_controller(project_root, controller))
    for service in all_services:
        mappers, xmls = find_mapper_from_service(project_root, service)
        all_mappers.extend(mappers)
        all_xmls.extend(xmls)
    result["discovered_files"]["vue_components"] = [str(path) for path in vue_files]
    result["discovered_files"]["api_services"] = [str(path) for path in api_files]
    result["discovered_files"]["controllers"] = [str(path) for path in controllers]
    result["discovered_files"]["services"] = [str(path) for path in all_services]
    result["discovered_files"]["mappers"] = [str(path) for path in all_mappers]
    result["discovered_files"]["mybatis_xml"] = [str(path) for path in all_xmls]
    request_params: List[Dict] = []
    response_params: List[Dict] = []
    for xml_file in all_xmls:
        extracted = extract_mybatis_params(xml_file)
        request_params.extend(extracted["input"])
        response_params.extend(extracted["result"])
    for java_file in all_services + all_mappers + controllers:
        extracted = extract_map_keys_from_java(java_file)
        request_params.extend(extracted["request"])
        response_params.extend(extracted["response"])
    for vue_file in vue_files + api_files:
        api_calls = extract_api_calls_from_vue(vue_file)
        result["api_calls"].extend(api_calls)
        for call in api_calls:
            for key in call["request_keys_vue"]:
                request_params.append({
                    "name": key,
                    "source": f"vue_axios:{Path(call['source_file']).name}",
                    "confidence": "MEDIUM",
                    "context_hint": f"Vue axios request key for {call['url']}",
                })
    for vue_file in vue_files:
        response_params.extend(extract_vue_template_bindings(vue_file))
    result["request_params"] = _merge_params(request_params)
    result["response_params"] = _merge_params(response_params)
    result["llm_context_files"] = _build_llm_context_priority(all_xmls, all_mappers, all_services, controllers, api_files, vue_files)
    if list(project_root.rglob("*BaseController*.java")):
        result["uncertain"].append("BaseControllerが存在します。共通パラメーターが暗黙的に付加されている可能性があります。")
    return result


def analyze_by_url(project_root_str: str, url_path: str) -> Dict:
    project_root = Path(project_root_str).resolve()
    controllers = find_controller_by_url(project_root, url_path)
    result = {
        "feature": url_path,
        "project_root": str(project_root),
        "discovered_files": {"vue_components": [], "api_services": [], "controllers": [str(path) for path in controllers], "services": [], "mappers": [], "mybatis_xml": []},
        "api_calls": [],
        "request_params": [],
        "response_params": [],
        "uncertain": [],
        "llm_context_files": [],
    }
    all_services: List[Path] = []
    all_mappers: List[Path] = []
    all_xmls: List[Path] = []
    for controller in controllers:
        all_services.extend(find_service_from_controller(project_root, controller))
    for service in all_services:
        mappers, xmls = find_mapper_from_service(project_root, service)
        all_mappers.extend(mappers)
        all_xmls.extend(xmls)
    result["discovered_files"]["services"] = [str(path) for path in all_services]
    result["discovered_files"]["mappers"] = [str(path) for path in all_mappers]
    result["discovered_files"]["mybatis_xml"] = [str(path) for path in all_xmls]
    request_params: List[Dict] = []
    response_params: List[Dict] = []
    for xml_file in all_xmls:
        extracted = extract_mybatis_params(xml_file)
        request_params.extend(extracted["input"])
        response_params.extend(extracted["result"])
    for java_file in all_services + all_mappers + controllers:
        extracted = extract_map_keys_from_java(java_file)
        request_params.extend(extracted["request"])
        response_params.extend(extracted["response"])
    result["request_params"] = _merge_params(request_params)
    result["response_params"] = _merge_params(response_params)
    result["llm_context_files"] = _build_llm_context_priority(all_xmls, all_mappers, all_services, controllers, [], [])
    if not controllers:
        result["uncertain"].append(f"Controller未発見: {url_path}")
    return result


def _extract_docblock_properties(content: str) -> Dict[str, str]:
    docblock_match = re.search(r'/\*\*(.*?)\*/\s*const props = defineProps', content, re.DOTALL)
    if not docblock_match:
        return {}
    props = {}
    for raw_line in docblock_match.group(1).splitlines():
        line = raw_line.strip().lstrip("*").strip()
        match = DOCBLOCK_PROPERTY_PATTERN.match(line)
        if match:
            props[match.group(1)] = match.group(2).strip()
    return props


def _extract_define_props(content: str, docblock_props: Dict[str, str]) -> List[Dict]:
    body = _extract_balanced_block(content, "defineProps(", "{", "}")
    if body is None:
        return []
    props = []
    for entry in _split_top_level_items(body):
        if ":" not in entry:
            continue
        name, raw_value = entry.split(":", 1)
        prop_type, default = _parse_prop_value(raw_value.strip())
        prop_name = name.strip()
        props.append({
            "name": prop_name,
            "type": prop_type,
            "default": default,
            "description": docblock_props.get(prop_name, ""),
        })
    return props


def _parse_prop_value(raw_value: str) -> Tuple[str, Optional[str]]:
    if raw_value.startswith("{"):
        prop_type = _extract_object_property(raw_value, "type") or "unknown"
        default = _extract_object_property(raw_value, "default")
        return prop_type.strip(), default.strip() if default else None
    return raw_value.rstrip(",").strip(), None


def _extract_object_property(raw_value: str, key: str) -> Optional[str]:
    match = re.search(rf'{key}\s*:\s*([^,}}]+)', raw_value)
    return match.group(1).strip() if match else None


def _extract_component_events(content: str) -> List[Dict]:
    body = _extract_balanced_block(content, "defineEmits(", "[", "]")
    if body is None:
        return []
    payload_map = _extract_emit_payloads(content)
    return [{"name": name, "payload_labels": payload_map.get(name, [])} for name in re.findall(r'["\']([^"\']+)["\']', body)]


def _extract_emit_payloads(content: str) -> Dict[str, List[str]]:
    payload_map: Dict[str, List[str]] = {}
    for match in EMIT_USAGE_PATTERN.finditer(content):
        name = match.group(1)
        args = [part.strip() for part in _split_top_level_items(match.group(2) or "") if part.strip()]
        labels = [_normalize_payload_label(arg, idx) for idx, arg in enumerate(args, start=1)]
        if name not in payload_map or len(labels) > len(payload_map[name]):
            payload_map[name] = labels
    return payload_map


def _normalize_payload_label(arg: str, index: int) -> str:
    candidate = arg.strip()
    if re.fullmatch(r"[A-Za-z_]\w*", candidate):
        return candidate
    if "." in candidate:
        return candidate.split(".")[-1]
    return f"payload{index}"


def _extract_component_helpers(content: str) -> List[Dict]:
    hints = []
    for helper_name, description in KNOWN_COMPONENT_HELPERS.items():
        if helper_name in content:
            hints.append({
                "helper": helper_name,
                "heading": helper_name,
                "description": description,
                "evidence": _extract_function_excerpt(content, helper_name),
            })
    return hints


def _extract_function_excerpt(content: str, function_name: str) -> str:
    marker = f"const {function_name}"
    pos = content.find(marker)
    if pos == -1:
        pos = content.find(function_name)
    if pos == -1:
        return ""
    return " ".join(line.strip() for line in content[pos:pos + 240].splitlines() if line.strip())


def _build_component_usage_example(props: List[Dict], component_id: str) -> List[str]:
    prop_names = {prop["name"] for prop in props}
    component_tag = component_id[0].lower() + component_id[1:] if component_id else "component"
    lines = [f'import {component_id} from "@/view/components/{component_tag.lower()}.vue";', "", f"<{component_tag}"]
    for prop_name in [
        "groupName", "itemName", "itemKey", "productType", "itemCategory", "itemTileType",
        "settingDsp", "deleteDsp", "selectMarkUsed", "keyWord", "reservedFlag",
        "multiFlag", "repeatDragFlag", "checkBoxStatus", "selectMarkDsp",
    ]:
        if prop_name in prop_names:
            lines.append(f'  :{prop_name}="{prop_name}"')
    lines.append("/>")
    return lines


def _build_component_drift_candidates(docblock_props: Dict[str, str], props: List[Dict]) -> List[Dict]:
    code_props = {prop["name"] for prop in props}
    workbook_only = [name for name in docblock_props if name not in code_props]
    code_only = [name for name in code_props if name not in docblock_props]
    candidates = []
    used = set()
    for workbook_name in workbook_only:
        workbook_token = _normalize_drift_token(workbook_name)
        for code_name in code_only:
            if code_name in used:
                continue
            if workbook_token == _normalize_drift_token(code_name):
                candidates.append({
                    "type": "prop_name_drift",
                    "workbook_name": workbook_name,
                    "code_name": code_name,
                    "reason": "Workbook-derived parameter name and Vue prop name differ but look semantically related",
                })
                used.add(code_name)
                break
    return candidates


def _normalize_drift_token(name: str) -> str:
    lowered = name.lower()
    return lowered[:-4] if lowered.endswith("flag") else lowered


def _extract_component_name(content: str) -> Optional[str]:
    match = COMPONENT_NAME_PATTERN.search(content)
    return match.group(1) if match else None


def _extract_balanced_block(text: str, marker: str, open_char: str, close_char: str) -> Optional[str]:
    start = text.find(marker)
    if start == -1:
        return None
    open_index = text.find(open_char, start)
    if open_index == -1:
        return None
    depth = 0
    in_string = False
    string_char = ""
    for index in range(open_index, len(text)):
        char = text[index]
        if in_string:
            if char == string_char and text[index - 1] != "\\":
                in_string = False
            continue
        if char in {'"', "'", "`"}:
            in_string = True
            string_char = char
            continue
        if char == open_char:
            depth += 1
        elif char == close_char:
            depth -= 1
            if depth == 0:
                return text[open_index + 1:index]
    return None


def _split_top_level_items(text: str) -> List[str]:
    items = []
    current = []
    brace_depth = bracket_depth = paren_depth = 0
    in_string = False
    string_char = ""
    previous = ""
    for char in text:
        if in_string:
            current.append(char)
            if char == string_char and previous != "\\":
                in_string = False
            previous = char
            continue
        if char in {'"', "'", "`"}:
            in_string = True
            string_char = char
            current.append(char)
            previous = char
            continue
        if char == "{":
            brace_depth += 1
        elif char == "}":
            brace_depth -= 1
        elif char == "[":
            bracket_depth += 1
        elif char == "]":
            bracket_depth -= 1
        elif char == "(":
            paren_depth += 1
        elif char == ")":
            paren_depth -= 1
        if char == "," and brace_depth == 0 and bracket_depth == 0 and paren_depth == 0:
            item = "".join(current).strip()
            if item:
                items.append(item)
            current = []
        else:
            current.append(char)
        previous = char
    tail = "".join(current).strip()
    if tail:
        items.append(tail)
    return items


def _read_head(file_path: Path, lines: int) -> str:
    try:
        with open(file_path, encoding="utf-8", errors="ignore") as handle:
            return "".join(handle.readline() for _ in range(lines))
    except Exception:
        return ""


def _context_slice(content: str, start: int, end: int) -> str:
    return content[max(0, start - 60):min(len(content), end + 60)].replace("\n", " ").strip()


def _expand_feature_terms(feature: str) -> List[str]:
    terms = [feature]
    english = re.findall(r"[A-Za-z][A-Za-z0-9]+", feature)
    terms.extend(english)
    for token in english:
        terms.append(token.lower())
        snake = re.sub(r"([A-Z])", r"_\1", token).lower().strip("_")
        terms.extend(snake.split("_"))
    return list(dict.fromkeys(term for term in terms if len(term) >= 3))


def _deduplicate_params(params: List[Dict]) -> List[Dict]:
    seen = {}
    priority = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "UNKNOWN": 3}
    for param in params:
        current = seen.get(param["name"])
        if current is None or priority.get(param["confidence"], 3) < priority.get(current["confidence"], 3):
            seen[param["name"]] = param
    return list(seen.values())


def _merge_params(params: List[Dict]) -> List[Dict]:
    return _deduplicate_params(params)


def _build_llm_context_priority(xmls: List[Path], mappers: List[Path], services: List[Path], controllers: List[Path], api_files: List[Path], vue_files: List[Path]) -> List[Dict]:
    items = []
    for file_path in xmls:
        items.append({"priority": 1, "type": "mybatis_xml", "path": str(file_path)})
    for file_path in mappers:
        items.append({"priority": 1, "type": "java_mapper", "path": str(file_path)})
    for file_path in services:
        items.append({"priority": 2, "type": "java_service", "path": str(file_path)})
    for file_path in api_files:
        items.append({"priority": 2, "type": "vue_api_service", "path": str(file_path)})
    for file_path in controllers:
        items.append({"priority": 3, "type": "java_controller", "path": str(file_path)})
    for file_path in vue_files:
        items.append({"priority": 3, "type": "vue_component", "path": str(file_path)})
    return sorted(items, key=lambda item: item["priority"])


def _graphify_result(result: Dict) -> Dict:
    nodes: List[Dict] = []
    edges: List[Dict] = []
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

    if "component_contract" in result:
        contract = result.get("component_contract", {}) or {}
        component_id = contract.get("component_id") or "component"
        component_node = f"component:{component_id}"
        add_node(component_node, "component", component_id, mode=contract.get("mode", "shared_component"))

        for prop in contract.get("props", []):
            prop_name = prop.get("name", "")
            if not prop_name:
                continue
            prop_node = f"component_prop:{prop_name}"
            add_node(prop_node, "component_prop", prop_name)
            add_edge(component_node, prop_node, "declares_prop")

        for event in contract.get("events", []):
            event_name = event.get("name", "")
            if not event_name:
                continue
            event_node = f"component_event:{event_name}"
            add_node(event_node, "component_event", event_name)
            add_edge(component_node, event_node, "declares_event")

        usage_lines = (contract.get("usage_example", {}) or {}).get("lines", [])
        for index, line in enumerate(usage_lines, start=1):
            usage_node = f"usage_line:{index}"
            add_node(usage_node, "usage_line", str(line), row=index)
            add_edge(component_node, usage_node, "documents_usage_line")

            for prop_name in USAGE_PROP_PATTERN.findall(str(line)):
                usage_prop_node = f"usage_prop:{prop_name}"
                add_node(usage_prop_node, "usage_prop", prop_name)
                add_edge(usage_node, usage_prop_node, "binds_prop")
                add_edge(usage_prop_node, f"component_prop:{prop_name}", "references_prop")

            for event_name in USAGE_EVENT_PATTERN.findall(str(line)):
                usage_event_node = f"usage_event:{event_name}"
                add_node(usage_event_node, "usage_event", event_name)
                add_edge(usage_node, usage_event_node, "subscribes_event")
                add_edge(usage_event_node, f"component_event:{event_name}", "references_event")

        for candidate in result.get("drift_candidates", []):
            workbook_name = candidate.get("workbook_name")
            code_name = candidate.get("code_name")
            if not workbook_name or not code_name:
                continue
            alias_node = f"prop_alias:{workbook_name}"
            prop_node = f"component_prop:{code_name}"
            add_node(alias_node, "prop_alias", workbook_name)
            add_edge(alias_node, prop_node, "aliases_prop", reason=candidate.get("reason", ""))
    else:
        for bucket, paths in (result.get("discovered_files", {}) or {}).items():
            for raw_path in paths:
                path = str(raw_path)
                file_node = f"file:{path}"
                add_node(file_node, "file", Path(path).name, bucket=bucket, path=path)

        for api_call in result.get("api_calls", []):
            method = api_call.get("method", "GET")
            url = api_call.get("url", "")
            api_node = f"api_call:{method}:{url}"
            add_node(api_node, "api_call", f"{method} {url}", method=method, url=url)

            source_file = api_call.get("source_file")
            if source_file:
                add_edge(f"file:{source_file}", api_node, "issues_api_call")

            for key in api_call.get("request_keys_vue", []):
                param_node = f"request_param:{key}"
                add_node(param_node, "request_param", key)
                add_edge(api_node, param_node, "requires_request_param")

            for key in api_call.get("response_keys_vue", []):
                param_node = f"response_param:{key}"
                add_node(param_node, "response_param", key)
                add_edge(api_node, param_node, "returns_response_param")

        for param in result.get("request_params", []):
            param_name = param.get("name", "")
            if not param_name:
                continue
            add_node(f"request_param:{param_name}", "request_param", param_name)

        for param in result.get("response_params", []):
            param_name = param.get("name", "")
            if not param_name:
                continue
            add_node(f"response_param:{param_name}", "response_param", param_name)

    by_type: Dict[str, int] = {}
    for node in nodes:
        by_type[node["type"]] = by_type.get(node["type"], 0) + 1

    result["graphify"] = {
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "by_type": by_type,
        },
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Spring Boot + Vue analysis tool for UI-spec generation")
    parser.add_argument("--project", help="プロジェクトルートディレクトリ")
    parser.add_argument("--feature", help="機能名")
    parser.add_argument("--url", help="エンドポイントURL")
    parser.add_argument("--component-file", help="共有Vueコンポーネントファイルのパス")
    parser.add_argument("--component-id", help="共有コンポーネントID")
    parser.add_argument("-o", "--output", default="analysis_result.json", help="出力JSONファイル名")
    parser.add_argument("--print-context", action="store_true", help="LLM向けコンテキストを標準出力へ表示")
    args = parser.parse_args()

    if args.component_file:
        component_path = Path(args.component_file)
        if not component_path.exists():
            print(f"エラー: コンポーネントファイルが見つかりません: {component_path}", file=sys.stderr)
            return 1
        result = extract_component_contract(component_path, component_id=args.component_id)
    else:
        if not args.project:
            print("エラー: --project を指定してください", file=sys.stderr)
            return 1
        if not args.feature and not args.url:
            print("エラー: --feature または --url のどちらかを指定してください", file=sys.stderr)
            return 1
        result = analyze_feature(args.project, args.feature) if args.feature else analyze_by_url(args.project, args.url)

    result = _graphify_result(result)

    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)

    print(f"[完了] 結果を {args.output} に保存しました")
    if "component_contract" in result:
        contract = result["component_contract"]
        print(f"  Props: {len(contract['props'])}件")
        print(f"  Events: {len(contract['events'])}件")
        print(f"  Drift候補: {len(result['drift_candidates'])}件")
    else:
        print(f"  リクエストパラメーター候補: {len(result['request_params'])}件")
        print(f"  レスポンスパラメーター候補: {len(result['response_params'])}件")
        print(f"  未確認事項: {len(result['uncertain'])}件")
        if args.print_context:
            for item in result["llm_context_files"]:
                path = Path(item["path"])
                print(f"\n--- [{item['type']}] {path.name} ---")
                print(path.read_text(encoding='utf-8', errors='ignore')[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
