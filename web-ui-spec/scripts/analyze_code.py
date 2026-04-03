#!/usr/bin/env python3
"""
analyze_code.py - Code2Excel ファイル発見・パラメーター抽出ツール
Spring Boot + Vue (Vite) / レガシーMapアーキテクチャ向け

Usage:
  # 機能名で起点検索（Vueから辿る）
  python scripts/analyze_code.py --project /path/to/project --feature "現職エリア"

  # エンドポイントURLで起点検索（Controllerから辿る）
  python scripts/analyze_code.py --project /path/to/project --url "/api/gensyokuarea/showBlock"

  # 特定ファイルを直接解析（ファイルが既にわかっている場合）
  python scripts/analyze_code.py --project /path/to/project --files file1.java file2.vue

  # Mapperのみを解析（最も信頼度が高い）
  python scripts/analyze_code.py --project /path/to/project --mapper GensyokuMapper.xml

Output:
  analysis_result.json を出力 — Config生成のLLMプロンプトへの入力として使用
"""

import re
import json
import os
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ============================================================
# 定数・設定
# ============================================================

# フロントエンドのソースディレクトリ候補（Vite + Vue）
FRONTEND_DIRS = [
    "src/views", "src/pages", "src/components", "src/features",
    "src/composables", "src/api", "src/services", "src/stores",
    "frontend/src", "web/src", "client/src",
]

# Spring Boot のソースディレクトリ候補
BACKEND_DIRS = [
    "src/main/java",
    "backend/src/main/java",
    "server/src/main/java",
]

# MyBatis XML のディレクトリ候補
MYBATIS_DIRS = [
    "src/main/resources/mapper",
    "src/main/resources/mybatis",
    "src/main/resources",
    "backend/src/main/resources/mapper",
]

# APIコールのパターン（Vue/TS）
API_CALL_PATTERNS = [
    # axios.post('/api/xxx', { key: val })
    r'(?:axios|api|http|client|request)\s*\.\s*(get|post|put|delete|patch)\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
    # useXxx() composable 内の fetch
    r'fetch\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
    # $http.post(url, params)
    r'\$http\s*\.\s*(get|post|put|delete)\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
    # apiXxx.post(...)
    r'\w*[Aa]pi\w*\s*\.\s*(get|post|put|delete)\s*\(\s*[\'"`]([^\'"` ]+)[\'"`]',
]

# Map.get() パターン（Java）
MAP_GET_PATTERN = re.compile(r'(?:map|param|params|req|request|data|result)\s*\.get\s*\(\s*["\']([^"\']+)["\']\s*\)', re.IGNORECASE)

# Map.put() パターン（Java）
MAP_PUT_PATTERN = re.compile(r'(?:map|result|resp|response|data)\s*\.put\s*\(\s*["\']([^"\']+)["\']\s*,', re.IGNORECASE)

# MyBatis XML #{xxx} パターン
MYBATIS_PARAM_PATTERN = re.compile(r'#\{([^}]+)\}')

# Vue template バインディングパターン
VUE_BINDING_PATTERNS = [
    re.compile(r'v-model\s*=\s*["\'](?:\w+\.)*(\w+)["\']'),
    re.compile(r':\w+\s*=\s*["\'](?:\w+\.)*(\w+)["\']'),
    re.compile(r'\{\{\s*(?:\w+\.)*(\w+)\s*\}\}'),
    re.compile(r'v-if\s*=\s*["\'][^"\']*?\.(\w+)[^"\']*?["\']'),
]

# Spring Boot アノテーションパターン
CONTROLLER_ANNOTATION_PATTERN = re.compile(
    r'@(?:Rest)?Controller|@(?:Request|Get|Post|Put|Delete|Patch)Mapping\s*\(\s*(?:value\s*=\s*)?["\']([^"\']*)["\']'
)


# ============================================================
# ファイル発見
# ============================================================

def find_project_root(start_path: str) -> Path:
    """プロジェクトルートを推定（package.json or pom.xml の存在で判断）"""
    p = Path(start_path).resolve()
    for parent in [p] + list(p.parents):
        if (parent / "pom.xml").exists() or (parent / "package.json").exists():
            return parent
    return p


def find_vue_components(project_root: Path, feature_terms: List[str]) -> List[Path]:
    """機能名に関連するVueファイルを発見する"""
    results = []
    lower_terms = [t.lower() for t in feature_terms]

    for d in FRONTEND_DIRS:
        search_dir = project_root / d
        if not search_dir.exists():
            continue
        for f in search_dir.rglob("*.vue"):
            # ファイル名でマッチ
            stem = f.stem.lower()
            if any(t in stem for t in lower_terms):
                results.append(f)
                continue
            # ファイル内容でマッチ（最初の50行だけ確認）
            try:
                content = _read_head(f, 80)
                if any(t in content.lower() for t in lower_terms):
                    results.append(f)
            except Exception:
                pass

    return list(dict.fromkeys(results))  # 重複除去


def find_api_services(project_root: Path, feature_terms: List[str]) -> List[Path]:
    """APIサービス・composableファイルを発見する"""
    results = []
    lower_terms = [t.lower() for t in feature_terms]
    exts = ["*.ts", "*.js"]

    for d in FRONTEND_DIRS:
        search_dir = project_root / d
        if not search_dir.exists():
            continue
        for ext in exts:
            for f in search_dir.rglob(ext):
                stem = f.stem.lower()
                if any(t in stem for t in lower_terms):
                    results.append(f)
                    continue
                # api/composable ディレクトリ内のファイルも対象
                if any(x in str(f).lower() for x in ["api", "composable", "service", "store"]):
                    try:
                        content = _read_head(f, 50)
                        if any(t in content.lower() for t in lower_terms):
                            results.append(f)
                    except Exception:
                        pass

    return list(dict.fromkeys(results))


def find_controller_by_url(project_root: Path, url_path: str) -> List[Path]:
    """エンドポイントURLからSpring Boot Controllerを発見する"""
    results = []
    # URLのパス部分を分割してgrep用パターンを作る
    # /api/gensyokuarea/showBlock → ["gensyokuarea", "showBlock"]
    parts = [p for p in url_path.split("/") if p and p not in ("api", "v1", "v2")]

    for d in BACKEND_DIRS:
        search_dir = project_root / d
        if not search_dir.exists():
            continue
        for f in search_dir.rglob("*.java"):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                if ("@RestController" in content or "@Controller" in content):
                    if any(f'"{p}"' in content or f"'{p}'" in content for p in parts):
                        results.append(f)
            except Exception:
                pass

    return list(dict.fromkeys(results))


def find_controller_by_feature(project_root: Path, feature_terms: List[str]) -> List[Path]:
    """機能名からSpring Boot Controllerを発見する"""
    results = []
    lower_terms = [t.lower() for t in feature_terms]

    for d in BACKEND_DIRS:
        search_dir = project_root / d
        if not search_dir.exists():
            continue
        for f in search_dir.rglob("*Controller*.java"):
            stem = f.stem.lower()
            if any(t in stem for t in lower_terms):
                results.append(f)
                continue
            try:
                content = _read_head(f, 30)
                if any(t in content.lower() for t in lower_terms):
                    results.append(f)
            except Exception:
                pass

    return list(dict.fromkeys(results))


def find_service_from_controller(project_root: Path, controller_file: Path) -> List[Path]:
    """Controllerのコードから呼び出しているServiceクラスを発見する"""
    results = []
    try:
        content = controller_file.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return results

    # @Autowired や private XxxService xxxService; パターンからService名を抽出
    service_pattern = re.compile(r'(?:private|protected)\s+(\w+Service)\s+\w+')
    service_names = service_pattern.findall(content)

    # importからパッケージパスを取得
    import_pattern = re.compile(r'import\s+([\w.]+\.(\w+Service))\s*;')
    for _, class_name in import_pattern.findall(content):
        if class_name not in service_names:
            service_names.append(class_name)

    for d in BACKEND_DIRS:
        search_dir = project_root / d
        if not search_dir.exists():
            continue
        for svc_name in service_names:
            # ServiceImpl を優先検索
            for pattern in [f"*{svc_name}Impl.java", f"*{svc_name}.java"]:
                for f in search_dir.rglob(pattern):
                    results.append(f)

    return list(dict.fromkeys(results))


def find_mapper_from_service(project_root: Path, service_file: Path) -> Tuple[List[Path], List[Path]]:
    """Serviceファイルから呼び出しているMapperとMyBatis XMLを発見する"""
    java_mappers = []
    xml_mappers = []

    try:
        content = service_file.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return java_mappers, xml_mappers

    # private XxxMapper xxxMapper; パターン
    mapper_pattern = re.compile(r'(?:private|protected)\s+(\w+Mapper)\s+\w+')
    mapper_names = mapper_pattern.findall(content)

    import_pattern = re.compile(r'import\s+([\w.]+\.(\w+(?:Mapper|DAO|Dao)))\s*;')
    for _, class_name in import_pattern.findall(content):
        if class_name not in mapper_names:
            mapper_names.append(class_name)

    for d in BACKEND_DIRS:
        search_dir = project_root / d
        if not search_dir.exists():
            continue
        for mapper_name in mapper_names:
            for f in search_dir.rglob(f"*{mapper_name}.java"):
                java_mappers.append(f)

    # MyBatis XML を Mapper名から検索
    for d in MYBATIS_DIRS:
        xml_dir = project_root / d
        if not xml_dir.exists():
            continue
        for mapper_name in mapper_names:
            for f in xml_dir.rglob(f"*{mapper_name}*.xml"):
                xml_mappers.append(f)

    return list(dict.fromkeys(java_mappers)), list(dict.fromkeys(xml_mappers))


# ============================================================
# パラメーター抽出
# ============================================================

def extract_api_calls_from_vue(file_path: Path) -> List[Dict]:
    """VueファイルからAPIコール情報を抽出する"""
    results = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return results

    for pattern_str in API_CALL_PATTERNS:
        for m in re.finditer(pattern_str, content):
            groups = m.groups()
            if len(groups) == 2:
                method, url = groups
            else:
                method, url = "GET", groups[0]

            # リクエストボディのオブジェクトを探す（URLの直後）
            pos = m.end()
            body_match = re.search(r',\s*\{([^}]{0,500})\}', content[pos:pos+800])
            request_keys = []
            if body_match:
                # { key: value, key2: value2 } からキー名を抽出
                key_pattern = re.compile(r'(\w+)\s*:')
                request_keys = key_pattern.findall(body_match.group(1))

            results.append({
                "method": method.upper() if method else "GET",
                "url": url,
                "request_keys_vue": request_keys,
                "source_file": str(file_path),
                "confidence": "MEDIUM",
            })

    return results


def extract_map_keys_from_java(file_path: Path) -> Dict[str, List[Dict]]:
    """JavaファイルからMap.get/putのキー名を抽出する"""
    request_params = []
    response_params = []

    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return {"request": [], "response": []}

    # Map.get() → リクエストパラメーター
    for m in MAP_GET_PATTERN.finditer(content):
        key = m.group(1)
        # 周辺コード（前後20文字）を取得してコンテキスト情報として追加
        start = max(0, m.start() - 60)
        end = min(len(content), m.end() + 60)
        context = content[start:end].replace('\n', ' ').strip()
        request_params.append({
            "name": key,
            "source": f"java_map_get:{file_path.name}",
            "confidence": "HIGH" if "Mapper" not in file_path.name else "MEDIUM",
            "context_hint": context,
        })

    # Map.put() → レスポンスパラメーター
    for m in MAP_PUT_PATTERN.finditer(content):
        key = m.group(1)
        start = max(0, m.start() - 60)
        end = min(len(content), m.end() + 60)
        context = content[start:end].replace('\n', ' ').strip()
        response_params.append({
            "name": key,
            "source": f"java_map_put:{file_path.name}",
            "confidence": "HIGH",
            "context_hint": context,
        })

    return {
        "request": _deduplicate_params(request_params),
        "response": _deduplicate_params(response_params),
    }


def extract_mybatis_params(file_path: Path) -> Dict[str, List[Dict]]:
    """MyBatis XMLから#{xxx}パラメーターを抽出する（最高信頼度）"""
    input_params = []
    result_mappings = []

    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return {"input": [], "result": []}

    # #{paramName} → SQLの入力パラメーター
    for m in MYBATIS_PARAM_PATTERN.finditer(content):
        param_raw = m.group(1)
        # #{param.field} の場合は field を取得
        param_name = param_raw.split('.')[-1].strip()
        input_params.append({
            "name": param_name,
            "source": f"mybatis_xml:{file_path.name}",
            "confidence": "HIGH",
            "context_hint": f"MyBatis SQL parameter: #{{{param_raw}}}",
        })

    # <result property="xxx" column="yyy"/> → レスポンスフィールド
    result_pattern = re.compile(r'<result\s+[^>]*property=["\'](\w+)["\'][^>]*>')
    for m in result_pattern.finditer(content):
        result_mappings.append({
            "name": m.group(1),
            "source": f"mybatis_resultmap:{file_path.name}",
            "confidence": "HIGH",
            "context_hint": "MyBatis ResultMap property",
        })

    return {
        "input": _deduplicate_params(input_params),
        "result": _deduplicate_params(result_mappings),
    }


def extract_vue_template_bindings(file_path: Path) -> List[Dict]:
    """Vueのtemplateからデータバインディングのキーを抽出する"""
    results = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return results

    # <template>セクションのみを対象にする
    template_match = re.search(r'<template>(.*?)</template>', content, re.DOTALL)
    template_content = template_match.group(1) if template_match else content

    seen = set()
    for pattern in VUE_BINDING_PATTERNS:
        for m in pattern.finditer(template_content):
            key = m.group(1)
            # 一般的な変数名・HTMLキーワードを除外
            if key in seen or key in ("class", "style", "key", "ref", "id", "true", "false", "null"):
                continue
            seen.add(key)
            results.append({
                "name": key,
                "source": f"vue_template:{file_path.name}",
                "confidence": "MEDIUM",
                "context_hint": "Vue template binding",
            })

    return results


# ============================================================
# メイン分析処理
# ============================================================

def analyze_feature(project_root_str: str, feature: str) -> Dict:
    """機能名を起点にファイル発見・パラメーター抽出を実行する"""
    project_root = Path(project_root_str).resolve()

    # 機能名をローマ字・英字・日本語に分解して検索ワードを作る
    feature_terms = _expand_feature_terms(feature)
    print(f"[analyze] 機能名: {feature}")
    print(f"[analyze] 検索ワード: {feature_terms}")

    result = {
        "feature": feature,
        "project_root": str(project_root),
        "discovered_files": {
            "vue_components": [],
            "api_services": [],
            "controllers": [],
            "services": [],
            "mappers": [],
            "mybatis_xml": [],
        },
        "api_calls": [],
        "request_params": [],
        "response_params": [],
        "uncertain": [],
        "llm_context_files": [],  # LLMに渡すべきファイルの優先リスト
    }

    # Phase 1: ファイル発見
    vue_files = find_vue_components(project_root, feature_terms)
    api_files = find_api_services(project_root, feature_terms)
    controllers = find_controller_by_feature(project_root, feature_terms)

    result["discovered_files"]["vue_components"] = [str(f) for f in vue_files]
    result["discovered_files"]["api_services"] = [str(f) for f in api_files]
    result["discovered_files"]["controllers"] = [str(f) for f in controllers]

    print(f"[analyze] Vue: {len(vue_files)}件, APIサービス: {len(api_files)}件, Controller: {len(controllers)}件")

    # Service → Mapper → XML と連鎖追跡
    all_services = []
    all_mappers = []
    all_xmls = []

    for ctrl in controllers:
        svcs = find_service_from_controller(project_root, ctrl)
        all_services.extend(svcs)

    for svc in all_services:
        mappers, xmls = find_mapper_from_service(project_root, svc)
        all_mappers.extend(mappers)
        all_xmls.extend(xmls)

    result["discovered_files"]["services"] = [str(f) for f in all_services]
    result["discovered_files"]["mappers"] = [str(f) for f in all_mappers]
    result["discovered_files"]["mybatis_xml"] = [str(f) for f in all_xmls]

    print(f"[analyze] Service: {len(all_services)}件, Mapper: {len(all_mappers)}件, XML: {len(all_xmls)}件")

    # Phase 2: パラメーター抽出
    all_request_params = []
    all_response_params = []

    # MyBatis XML（最高信頼度）
    for xml_f in all_xmls:
        extracted = extract_mybatis_params(xml_f)
        all_request_params.extend(extracted["input"])
        all_response_params.extend(extracted["result"])

    # Java Service/Mapper
    for java_f in all_services + all_mappers + controllers:
        extracted = extract_map_keys_from_java(java_f)
        all_request_params.extend(extracted["request"])
        all_response_params.extend(extracted["response"])

    # Vue APIコール
    for vue_f in vue_files + api_files:
        api_calls = extract_api_calls_from_vue(vue_f)
        result["api_calls"].extend(api_calls)
        # Vueのリクエストキーも追加（信頼度MEDIUM）
        for call in api_calls:
            for key in call.get("request_keys_vue", []):
                all_request_params.append({
                    "name": key,
                    "source": f"vue_axios:{Path(call['source_file']).name}",
                    "confidence": "MEDIUM",
                    "context_hint": f"Vue axios request key for {call['url']}",
                })

    # Vue templateバインディング（レスポンスパラメーターとして収集）
    for vue_f in vue_files:
        bindings = extract_vue_template_bindings(vue_f)
        all_response_params.extend(bindings)

    # 重複除去・マージ（MyBatis HIGH が同名のMEDIUMを上書き）
    result["request_params"] = _merge_params(all_request_params)
    result["response_params"] = _merge_params(all_response_params)

    # LLMに渡す優先ファイルリストを構築
    result["llm_context_files"] = _build_llm_context_priority(
        all_xmls, all_mappers, all_services, controllers,
        api_files, vue_files
    )

    # 未確認パラメーターのフラグ
    unknown_req = [p["name"] for p in result["request_params"] if p["confidence"] == "UNKNOWN"]
    unknown_res = [p["name"] for p in result["response_params"] if p["confidence"] == "UNKNOWN"]
    if unknown_req:
        result["uncertain"].append(f"リクエストパラメーター要確認: {', '.join(unknown_req)}")
    if unknown_res:
        result["uncertain"].append(f"レスポンスパラメーター要確認: {', '.join(unknown_res)}")

    # BaseControllerが存在する場合の警告
    base_controllers = list(project_root.rglob("*BaseController*.java"))
    if base_controllers:
        result["uncertain"].append(
            f"BaseControllerが存在します（{base_controllers[0].name}）。"
            "共通パラメーターが暗黙的に付加されている可能性があります。"
        )

    return result


def analyze_by_url(project_root_str: str, url_path: str) -> Dict:
    """エンドポイントURLを起点に分析する"""
    project_root = Path(project_root_str).resolve()

    # URLからfeature_termsを推測
    parts = [p for p in url_path.split("/") if p and p not in ("api", "v1", "v2")]
    feature_terms = parts

    print(f"[analyze] URL: {url_path}")
    print(f"[analyze] URL推定ワード: {feature_terms}")

    result = {
        "feature": url_path,
        "project_root": str(project_root),
        "discovered_files": {
            "vue_components": [],
            "api_services": [],
            "controllers": [],
            "services": [],
            "mappers": [],
            "mybatis_xml": [],
        },
        "api_calls": [],
        "request_params": [],
        "response_params": [],
        "uncertain": [],
        "llm_context_files": [],
    }

    controllers = find_controller_by_url(project_root, url_path)
    result["discovered_files"]["controllers"] = [str(f) for f in controllers]

    if not controllers:
        print(f"[warn] Controllerが見つかりませんでした。URLパターン: {url_path}")
        result["uncertain"].append(f"Controller未発見: {url_path}")

    all_services = []
    all_mappers = []
    all_xmls = []

    for ctrl in controllers:
        svcs = find_service_from_controller(project_root, ctrl)
        all_services.extend(svcs)

    for svc in all_services:
        mappers, xmls = find_mapper_from_service(project_root, svc)
        all_mappers.extend(mappers)
        all_xmls.extend(xmls)

    result["discovered_files"]["services"] = [str(f) for f in all_services]
    result["discovered_files"]["mappers"] = [str(f) for f in all_mappers]
    result["discovered_files"]["mybatis_xml"] = [str(f) for f in all_xmls]

    # パラメーター抽出（feature分析と同様）
    all_request_params = []
    all_response_params = []

    for xml_f in all_xmls:
        extracted = extract_mybatis_params(xml_f)
        all_request_params.extend(extracted["input"])
        all_response_params.extend(extracted["result"])

    for java_f in all_services + all_mappers + controllers:
        extracted = extract_map_keys_from_java(java_f)
        all_request_params.extend(extracted["request"])
        all_response_params.extend(extracted["response"])

    result["request_params"] = _merge_params(all_request_params)
    result["response_params"] = _merge_params(all_response_params)

    result["llm_context_files"] = _build_llm_context_priority(
        all_xmls, all_mappers, all_services, controllers, [], []
    )

    return result


# ============================================================
# ユーティリティ
# ============================================================

def _read_head(file_path: Path, lines: int = 50) -> str:
    """ファイルの先頭N行を読む"""
    try:
        with open(file_path, encoding="utf-8", errors="ignore") as f:
            return "".join(f.readline() for _ in range(lines))
    except Exception:
        return ""


def _expand_feature_terms(feature: str) -> List[str]:
    """機能名から検索ワードリストを生成する"""
    terms = [feature]
    # 日本語を含む場合は英字部分（括弧内など）も抽出
    english_match = re.findall(r'[A-Za-z][A-Za-z0-9]+', feature)
    terms.extend(english_match)
    # camelCase を小文字に変換
    for e in english_match:
        terms.append(e.lower())
        # camelCase → snake分割
        snake = re.sub(r'([A-Z])', r'_\1', e).lower().strip('_')
        terms.extend(snake.split('_'))
    return list(dict.fromkeys([t for t in terms if len(t) >= 3]))


def _deduplicate_params(params: List[Dict]) -> List[Dict]:
    """同名パラメーターを信頼度優先でマージ"""
    seen = {}
    priority = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "UNKNOWN": 3}
    for p in params:
        name = p["name"]
        if name not in seen or priority.get(p["confidence"], 3) < priority.get(seen[name]["confidence"], 3):
            seen[name] = p
    return list(seen.values())


def _merge_params(params: List[Dict]) -> List[Dict]:
    """全ソースからのパラメーターを信頼度優先でマージ"""
    return _deduplicate_params(params)


def _build_llm_context_priority(
    xmls: List[Path], mappers: List[Path], services: List[Path],
    controllers: List[Path], api_files: List[Path], vue_files: List[Path]
) -> List[Dict]:
    """LLMに渡すファイルの優先リストを構築する"""
    priority_list = []

    for f in xmls:
        priority_list.append({"priority": 1, "type": "mybatis_xml", "path": str(f)})
    for f in mappers:
        priority_list.append({"priority": 1, "type": "java_mapper", "path": str(f)})
    for f in services:
        priority_list.append({"priority": 2, "type": "java_service", "path": str(f)})
    for f in api_files:
        priority_list.append({"priority": 2, "type": "vue_api_service", "path": str(f)})
    for f in controllers:
        priority_list.append({"priority": 3, "type": "java_controller", "path": str(f)})
    for f in vue_files:
        priority_list.append({"priority": 3, "type": "vue_component", "path": str(f)})

    return sorted(priority_list, key=lambda x: x["priority"])


# ============================================================
# エントリーポイント
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="Spring Boot + Vue プロジェクトのコード分析ツール（UI設計書生成用）"
    )
    parser.add_argument("--project", required=True, help="プロジェクトルートディレクトリ")
    parser.add_argument("--feature", help="機能名（例: 現職エリア, gensyokuArea）")
    parser.add_argument("--url", help="エンドポイントURL（例: /api/gensyokuarea/showBlock）")
    parser.add_argument("--output", default="analysis_result.json", help="出力JSONファイル名")
    parser.add_argument("--print-context", action="store_true",
                        help="LLMに渡すべきファイルの内容を標準出力に出力（コンテキスト構築用）")

    args = parser.parse_args()

    if not args.feature and not args.url:
        print("エラー: --feature または --url のどちらかを指定してください")
        sys.exit(1)

    if args.feature:
        result = analyze_feature(args.project, args.feature)
    else:
        result = analyze_by_url(args.project, args.url)

    # JSON出力
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n[完了] 結果を {args.output} に保存しました")
    print(f"  リクエストパラメーター候補: {len(result['request_params'])}件")
    print(f"  レスポンスパラメーター候補: {len(result['response_params'])}件")
    print(f"  未確認事項: {len(result['uncertain'])}件")

    if result["uncertain"]:
        print("\n[要確認]")
        for u in result["uncertain"]:
            print(f"  ⚠ {u}")

    # LLMコンテキスト出力モード
    if args.print_context:
        print("\n" + "=" * 60)
        print("LLMコンテキスト用ファイル内容（優先度順）")
        print("=" * 60)
        for item in result["llm_context_files"]:
            p = Path(item["path"])
            print(f"\n--- [{item['type']}] {p.name} ---")
            try:
                print(p.read_text(encoding="utf-8", errors="ignore")[:3000])
                if p.stat().st_size > 3000:
                    print(f"... (以下省略。全{p.stat().st_size}バイト)")
            except Exception as e:
                print(f"読み込みエラー: {e}")


if __name__ == "__main__":
    main()
