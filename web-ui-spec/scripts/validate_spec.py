"""UI設計書の品質検証スクリプト."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl


PLACEHOLDER_PREFIX = "[ILLUSTRATION PLACEHOLDER] "
USAGE_PROP_PATTERN = re.compile(r':([A-Za-z_]\w*)\s*=')
USAGE_EVENT_PATTERN = re.compile(r'@([A-Za-z_]\w*)\s*=')


class SpecValidator:
    def __init__(self, filepath: str, analysis_json: str | None = None):
        self.filepath = filepath
        self.wb = openpyxl.load_workbook(filepath)
        self.issues = []
        self.stats = defaultdict(int)
        self.analysis = self._load_analysis(analysis_json)
        self.component_mode = self._detect_component_mode()
        self.workbook_graph = self._build_workbook_graph()
        self.analysis_graph = self._build_analysis_graph()

    def _load_analysis(self, analysis_json: str | None) -> dict | None:
        if not analysis_json:
            return None
        return json.loads(Path(analysis_json).read_text(encoding="utf-8"))

    def _detect_component_mode(self) -> bool:
        if self.analysis and (self.analysis.get("component_contract", {}) or {}).get("mode") == "shared_component":
            return True
        for sheet_name in self.wb.sheetnames:
            if "処理詳細" not in sheet_name:
                continue
            ws = self.wb[sheet_name]
            if ws["D12"].value == "パラメーター一覧" or (
                ws["E13"].value == "パラメーター"
                and any(ws[f"F{row}"].value for row in range(46, 63))
            ):
                return True
        return False

    def add_issue(self, severity: str, sheet: str, message: str, code: str, details: dict | None = None) -> None:
        issue = {"severity": severity, "sheet": sheet, "message": message, "code": code}
        if details:
            issue["details"] = details
        self.issues.append(issue)
        self.stats[severity] += 1

    def validate_all(self) -> dict:
        self.check_sheet_structure()
        self.check_cover_sheet()
        self.check_common_headers()
        self.check_layout_sheets()
        if self.component_mode:
            self.check_component_processing_sheet()
            self.check_component_graph_integrity()
            self.check_component_placeholders()
        else:
            self.check_processing_sheet()
            self.check_processing_graph_integrity()
            self.check_cross_references()
        self.check_revision_history()
        return self.generate_report()

    def check_sheet_structure(self) -> None:
        names = self.wb.sheetnames
        if "表紙" not in names:
            self.add_issue("ERROR", "全体", "必須シート「表紙」が見つかりません", "sheet_missing")
        if not any("機能概要" in name for name in names):
            self.add_issue("ERROR", "全体", "「外部-機能概要」シートが見つかりません", "overview_sheet_missing")
        if not any("画面レイアウト" in name for name in names):
            self.add_issue("ERROR", "全体", "「外部-画面レイアウト-*」シートが見つかりません", "layout_sheet_missing")
        if not any("処理詳細" in name for name in names):
            self.add_issue("ERROR", "全体", "「内部-処理詳細」シートが見つかりません", "processing_sheet_missing")
        if not any("改定履歴" in name for name in names):
            self.add_issue("WARNING", "全体", "「改定履歴」シートが見つかりません", "revision_history_missing")
        self.stats["sheets"] = len(names)

    def check_cover_sheet(self) -> None:
        if "表紙" not in self.wb.sheetnames:
            return
        ws = self.wb["表紙"]
        for cell, label in {
            "B4": "ユーザー", "B5": "プロジェクト", "B6": "システム", "B7": "機能名", "B8": "機能ID",
            "B10": "作成日", "B11": "作成者", "B12": "更新日", "B13": "更新者",
        }.items():
            if ws[cell].value is None:
                self.add_issue("ERROR", "表紙", f"セル{cell}（{label}）が空です", "cover_header_missing", {"cell": cell})
            else:
                self.stats["cover_fields"] += 1
        for cell in ["C4", "C5", "C6", "C7", "C8", "C10", "C11", "C12", "C13"]:
            if ws[cell].value is None:
                self.add_issue("WARNING", "表紙", f"セル{cell}（値）が空です", "cover_value_missing", {"cell": cell})

    def check_common_headers(self) -> None:
        for sheet_name in self.wb.sheetnames:
            if sheet_name == "表紙":
                continue
            ws = self.wb[sheet_name]
            a1 = ws["A1"].value
            if a1 is None:
                self.add_issue("ERROR", sheet_name, "A1（文書タイトル参照）が空です", "header_title_missing")
            elif isinstance(a1, str) and "表紙" not in a1:
                self.add_issue("WARNING", sheet_name, f"A1が表紙を参照していません: {a1}", "header_title_not_linked")

    def check_layout_sheets(self) -> None:
        for sheet_name in self.wb.sheetnames:
            if "画面レイアウト" not in sheet_name:
                continue
            ws = self.wb[sheet_name]
            objects = self._extract_objects(ws)
            self.stats[f"{sheet_name}_objects"] = len(objects)
            for obj in objects:
                self._validate_object(sheet_name, obj)

    def _extract_objects(self, ws) -> list[dict]:
        objects = []
        current_obj = None
        for row in range(8, ws.max_row + 1):
            b_val = ws.cell(row=row, column=2).value
            c_val = ws.cell(row=row, column=3).value
            d_val = ws.cell(row=row, column=4).value
            e_val = ws.cell(row=row, column=5).value
            h_val = ws.cell(row=row, column=8).value
            if b_val is not None and c_val is not None:
                if current_obj:
                    objects.append(current_obj)
                current_obj = {
                    "no": str(b_val),
                    "name": str(c_val),
                    "row": row,
                    "has_type": False,
                    "has_action": False,
                    "has_display_control": False,
                    "has_attribute": False,
                    "action_lines": 0,
                }
            if not current_obj:
                continue
            label = str(d_val) if d_val else (str(e_val) if e_val else None)
            if label == "種類":
                current_obj["has_type"] = True
                current_obj["type_value"] = str(h_val) if h_val else None
            elif label == "動作":
                current_obj["has_action"] = True
                current_obj["action_lines"] += 1
            elif label == "表示制御":
                current_obj["has_display_control"] = True
            elif label == "属性":
                current_obj["has_attribute"] = True
            elif h_val and current_obj["has_action"] and label is None:
                current_obj["action_lines"] += 1
        if current_obj:
            objects.append(current_obj)
        return objects

    def _validate_object(self, sheet_name: str, obj: dict) -> None:
        obj_id = f"オブジェクト{obj['no']}「{obj['name']}」"
        if not obj["has_type"]:
            self.add_issue("ERROR", sheet_name, f"{obj_id}: 種類が定義されていません", "layout_object_type_missing")
        if not obj["has_action"]:
            self.add_issue("ERROR", sheet_name, f"{obj_id}: 動作が定義されていません", "layout_object_action_missing")
        type_value = obj.get("type_value", "")
        interactive = any(token in str(type_value) for token in ["アイコン", "ボタン", "テキスト", "チェック", "ラジオ"])
        if interactive and not obj["has_display_control"]:
            self.add_issue("WARNING", sheet_name, f"{obj_id}: インタラクティブ要素ですが表示制御が定義されていません", "layout_object_display_control_missing")
        if interactive and not obj["has_attribute"]:
            self.add_issue("INFO", sheet_name, f"{obj_id}: インタラクティブ要素ですが属性が定義されていません", "layout_object_attribute_missing")

    def check_processing_sheet(self) -> None:
        for sheet_name in [name for name in self.wb.sheetnames if "処理詳細" in name]:
            ws = self.wb[sheet_name]
            api_count = 0
            for row in range(8, ws.max_row + 1):
                if ws.cell(row=row, column=4).value == "API名":
                    api_count += 1
            self.stats[f"{sheet_name}_apis"] = api_count
            if api_count == 0:
                self.add_issue("ERROR", sheet_name, "API定義が見つかりません", "processing_api_missing")

    def check_processing_graph_integrity(self) -> None:
        layout_object_ids = {
            node["object_no"]
            for node in self.workbook_graph["nodes"]
            if node["type"] == "layout_object"
        }
        for block in self.workbook_graph.get("processing_blocks", []):
            sheet_name = block["sheet"]
            object_no = block.get("object_no")
            action_name = block.get("action_name") or "処理"
            block_label = f"{action_name}({object_no})" if object_no else action_name
            if object_no and object_no not in layout_object_ids:
                self.add_issue(
                    "ERROR",
                    sheet_name,
                    f"処理詳細 {block_label} に対応する画面レイアウトのオブジェクトが見つかりません",
                    "processing_object_missing_in_layout",
                    {"object_no": object_no},
                )
            if not block.get("api_name"):
                self.add_issue(
                    "ERROR",
                    sheet_name,
                    f"処理詳細 {block_label} の API 名が未入力です",
                    "processing_api_name_missing",
                    {"action_name": action_name, "object_no": object_no},
                )
            if not block.get("request_params"):
                self.add_issue(
                    "WARNING",
                    sheet_name,
                    f"処理詳細 {block_label} のリクエストパラメーターが未入力です",
                    "processing_request_params_missing",
                    {"action_name": action_name, "object_no": object_no},
                )
            if not block.get("response_params"):
                self.add_issue(
                    "WARNING",
                    sheet_name,
                    f"処理詳細 {block_label} のレスポンスパラメーターが未入力です",
                    "processing_response_params_missing",
                    {"action_name": action_name, "object_no": object_no},
                )

    def check_component_processing_sheet(self) -> None:
        analysis_contract = (self.analysis or {}).get("component_contract", {}) or {}
        for sheet_name in [name for name in self.wb.sheetnames if "処理詳細" in name]:
            ws = self.wb[sheet_name]
            if not ws["B9"].value:
                self.add_issue("ERROR", sheet_name, "コンポーネント名が未記入です", "component_title_missing")
            if not ws["C10"].value:
                self.add_issue("ERROR", sheet_name, "共有コンポーネント概要が未記入です", "component_summary_missing")

            workbook_props = self._extract_component_props(ws)
            workbook_events = self._extract_component_events(ws)
            usage_lines = self._extract_usage_lines(ws)
            self.stats[f"{sheet_name}_component_props"] = len(workbook_props)
            self.stats[f"{sheet_name}_component_events"] = len(workbook_events)

            if not workbook_props:
                self.add_issue("ERROR", sheet_name, "パラメーター一覧が未入力です", "component_props_missing")
            if not workbook_events:
                self.add_issue("ERROR", sheet_name, "イベント一覧が未入力です", "component_events_missing")
            if not usage_lines:
                self.add_issue("ERROR", sheet_name, "利用例コードが未入力です", "component_usage_missing")
            if not ws["D90"].value and not ws["C110"].value:
                self.add_issue("ERROR", sheet_name, "表示ルールの見出しが未入力です", "component_visual_rules_missing")

            if analysis_contract.get("mode") == "shared_component":
                self._compare_component_names(sheet_name, "prop", workbook_props, [item["name"] for item in analysis_contract.get("props", [])])
                self._compare_component_names(sheet_name, "event", workbook_events, [item["name"] for item in analysis_contract.get("events", [])])

    def check_component_graph_integrity(self) -> None:
        workbook_props = set(self.workbook_graph.get("component_props", []))
        workbook_events = set(self.workbook_graph.get("component_events", []))
        workbook_prop_aliases = self.workbook_graph.get("component_prop_aliases", {})
        code_props = set(self.analysis_graph.get("component_props", []))
        code_events = set(self.analysis_graph.get("component_events", []))
        code_prop_aliases = self.analysis_graph.get("component_prop_aliases", {})

        for usage in self.workbook_graph.get("component_usage_props", []):
            prop_name = usage["name"]
            sheet_name = usage["sheet"]
            resolved_workbook_name = self._resolve_graph_name(prop_name, workbook_props, workbook_prop_aliases)
            if resolved_workbook_name is None:
                self.add_issue(
                    "ERROR",
                    sheet_name,
                    f"利用例コードで参照している prop が workbook に存在しません: {prop_name}",
                    "component_usage_prop_missing_in_workbook",
                    {"prop_name": prop_name, "cell": usage["cell"]},
                )
            if code_props:
                resolved_code_name = self._resolve_graph_name(prop_name, code_props, code_prop_aliases)
                if resolved_code_name is None:
                    self.add_issue(
                        "ERROR",
                        sheet_name,
                        f"利用例コードで参照している prop が code に存在しません: {prop_name}",
                        "component_usage_prop_missing_in_code",
                        {"prop_name": prop_name, "cell": usage["cell"]},
                    )

        for usage in self.workbook_graph.get("component_usage_events", []):
            event_name = usage["name"]
            sheet_name = usage["sheet"]
            if event_name not in workbook_events:
                self.add_issue(
                    "ERROR",
                    sheet_name,
                    f"利用例コードで参照している event が workbook に存在しません: {event_name}",
                    "component_usage_event_missing_in_workbook",
                    {"event_name": event_name, "cell": usage["cell"]},
                )
            if code_events and event_name not in code_events:
                self.add_issue(
                    "ERROR",
                    sheet_name,
                    f"利用例コードで参照している event が code に存在しません: {event_name}",
                    "component_usage_event_missing_in_code",
                    {"event_name": event_name, "cell": usage["cell"]},
                )

    def _extract_component_props(self, ws) -> list[str]:
        rows = [row for row in range(14, 42) if row not in (22, 40)]
        return [str(ws[f"E{row}"].value) for row in rows if ws[f"E{row}"].value]

    def _extract_component_events(self, ws) -> list[str]:
        names = []
        for row in range(46, 63):
            value = ws[f"F{row}"].value
            if value and value not in ("※", "戻り値1", "戻り値2", "戻り値3"):
                previous = ws[f"E{row}"].value
                if previous is not None:
                    names.append(str(value))
        return names

    def _extract_usage_lines(self, ws) -> list[str]:
        return [str(ws[f"E{row}"].value) for row in range(67, 87) if ws[f"E{row}"].value]

    def _compare_component_names(self, sheet_name: str, kind: str, workbook_names: list[str], code_names: list[str]) -> None:
        workbook_only = [name for name in workbook_names if name not in code_names]
        code_only = [name for name in code_names if name not in workbook_names]
        matched_workbook = set()
        matched_code = set()
        for workbook_name in workbook_only:
            normalized = self._normalize_name(workbook_name)
            for code_name in code_only:
                if code_name in matched_code:
                    continue
                if normalized == self._normalize_name(code_name):
                    self.add_issue(
                        "WARNING",
                        sheet_name,
                        f"{kind} 名の差分: workbook={workbook_name}, code={code_name}",
                        f"component_{kind}_name_mismatch",
                        {"workbook_name": workbook_name, "code_name": code_name},
                    )
                    matched_workbook.add(workbook_name)
                    matched_code.add(code_name)
                    break
        for workbook_name in workbook_only:
            if workbook_name not in matched_workbook:
                self.add_issue(
                    "ERROR",
                    sheet_name,
                    f"Workbook にのみ存在する {kind}: {workbook_name}",
                    f"component_{kind}_missing_in_code",
                    {"workbook_name": workbook_name},
                )
        for code_name in code_only:
            if code_name not in matched_code:
                self.add_issue(
                    "ERROR",
                    sheet_name,
                    f"Code にのみ存在する {kind}: {code_name}",
                    f"component_{kind}_missing_in_workbook",
                    {"code_name": code_name},
                )

    def _normalize_name(self, name: str) -> str:
        lowered = name.lower()
        return lowered[:-4] if lowered.endswith("flag") else lowered

    def _resolve_graph_name(self, name: str, candidates: set[str], aliases: dict[str, str]) -> str | None:
        if name in candidates:
            return name
        aliased = aliases.get(name)
        if aliased in candidates:
            return aliased
        normalized = self._normalize_name(name)
        for candidate in candidates:
            if self._normalize_name(candidate) == normalized:
                return candidate
        return None

    def check_component_placeholders(self) -> None:
        for sheet_name in self.wb.sheetnames:
            ws = self.wb[sheet_name]
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value.startswith(PLACEHOLDER_PREFIX):
                        self.add_issue(
                            "WARNING",
                            sheet_name,
                            f"図解プレースホルダーが残っています: {cell.coordinate}",
                            "component_example_placeholder",
                            {"cell": cell.coordinate},
                        )

    def check_revision_history(self) -> None:
        for sheet_name in [name for name in self.wb.sheetnames if "改定履歴" in name]:
            ws = self.wb[sheet_name]
            has_revision_record = any(
                ws[cell].value not in (None, "")
                for cell in ("B8", "C8", "J8", "K8")
            )
            if not has_revision_record:
                self.add_issue("WARNING", sheet_name, "改定履歴のレコードが空です", "revision_history_empty")

    def check_cross_references(self) -> None:
        layout_objects = {}
        processing_objects = {}
        for sheet_name in self.wb.sheetnames:
            ws = self.wb[sheet_name]
            if "画面レイアウト" in sheet_name:
                for row in range(8, ws.max_row + 1):
                    if ws.cell(row=row, column=2).value is not None and ws.cell(row=row, column=3).value is not None:
                        layout_objects[str(ws.cell(row=row, column=2).value)] = str(ws.cell(row=row, column=3).value)
            if "処理詳細" in sheet_name:
                for row in range(8, ws.max_row + 1):
                    if ws.cell(row=row, column=2).value is not None and ws.cell(row=row, column=3).value is not None:
                        processing_objects[str(ws.cell(row=row, column=2).value)] = str(ws.cell(row=row, column=3).value)
        for no, name in layout_objects.items():
            if no not in processing_objects and no != "初期表示":
                self.add_issue("INFO", "対応関係", f"画面レイアウトのオブジェクト{no}「{name}」に対応する処理詳細がありません", "cross_reference_missing")

    def _build_workbook_graph(self) -> dict:
        if self.component_mode:
            return self._build_component_workbook_graph()
        return self._build_standard_workbook_graph()

    def _build_component_workbook_graph(self) -> dict:
        nodes = []
        edges = []
        component_props = []
        component_events = []
        component_usage_props = []
        component_usage_events = []
        prop_aliases = {}

        drift_candidates = (self.analysis or {}).get("drift_candidates", []) or []
        for candidate in drift_candidates:
            workbook_name = candidate.get("workbook_name")
            code_name = candidate.get("code_name")
            if workbook_name and code_name:
                prop_aliases[code_name] = workbook_name

        for sheet_name in [name for name in self.wb.sheetnames if "処理詳細" in name]:
            ws = self.wb[sheet_name]
            component_name = str(ws["B9"].value or sheet_name)
            component_node = {"id": f"component:{sheet_name}", "type": "component", "label": component_name}
            nodes.append(component_node)

            for prop_name in self._extract_component_props(ws):
                component_props.append(prop_name)
                prop_node = {"id": f"{sheet_name}:prop:{prop_name}", "type": "component_prop", "label": prop_name, "sheet": sheet_name}
                nodes.append(prop_node)
                edges.append({"from": component_node["id"], "to": prop_node["id"], "type": "declares_prop"})

            for event_name in self._extract_component_events(ws):
                component_events.append(event_name)
                event_node = {"id": f"{sheet_name}:event:{event_name}", "type": "component_event", "label": event_name, "sheet": sheet_name}
                nodes.append(event_node)
                edges.append({"from": component_node["id"], "to": event_node["id"], "type": "declares_event"})

            for row in range(67, 87):
                raw_value = ws[f"E{row}"].value
                if not raw_value:
                    continue
                line = str(raw_value)
                usage_node_id = f"{sheet_name}:usage:{row}"
                nodes.append({"id": usage_node_id, "type": "usage_line", "label": line, "sheet": sheet_name, "cell": f"E{row}"})
                edges.append({"from": component_node["id"], "to": usage_node_id, "type": "documents_usage_line"})

                for prop_name in USAGE_PROP_PATTERN.findall(line):
                    component_usage_props.append({"sheet": sheet_name, "cell": f"E{row}", "name": prop_name})
                    prop_ref_id = f"{sheet_name}:usage-prop:{row}:{prop_name}"
                    nodes.append({"id": prop_ref_id, "type": "usage_prop", "label": prop_name, "sheet": sheet_name, "cell": f"E{row}"})
                    edges.append({"from": usage_node_id, "to": prop_ref_id, "type": "binds_prop"})

                for event_name in USAGE_EVENT_PATTERN.findall(line):
                    component_usage_events.append({"sheet": sheet_name, "cell": f"E{row}", "name": event_name})
                    event_ref_id = f"{sheet_name}:usage-event:{row}:{event_name}"
                    nodes.append({"id": event_ref_id, "type": "usage_event", "label": event_name, "sheet": sheet_name, "cell": f"E{row}"})
                    edges.append({"from": usage_node_id, "to": event_ref_id, "type": "subscribes_event"})

        return self._finalize_graph(
            nodes,
            edges,
            component_props=component_props,
            component_events=component_events,
            component_usage_props=component_usage_props,
            component_usage_events=component_usage_events,
            component_prop_aliases=prop_aliases,
        )

    def _build_standard_workbook_graph(self) -> dict:
        nodes = []
        edges = []
        processing_blocks = []

        for sheet_name in self.wb.sheetnames:
            ws = self.wb[sheet_name]
            if "画面レイアウト" in sheet_name:
                for obj in self._extract_objects(ws):
                    node_id = f"{sheet_name}:layout:{obj['no']}"
                    nodes.append(
                        {
                            "id": node_id,
                            "type": "layout_object",
                            "label": obj["name"],
                            "sheet": sheet_name,
                            "object_no": obj["no"],
                        }
                    )
            if "処理詳細" in sheet_name:
                blocks = self._extract_processing_blocks(ws, sheet_name)
                processing_blocks.extend(blocks)
                for block in blocks:
                    block_id = f"{sheet_name}:processing:{block['row']}"
                    nodes.append(
                        {
                            "id": block_id,
                            "type": "processing_action",
                            "label": block["action_name"],
                            "sheet": sheet_name,
                            "object_no": block.get("object_no"),
                        }
                    )
                    if block.get("object_no"):
                        edges.append(
                            {
                                "from": f"{sheet_name}:layout:{block['object_no']}",
                                "to": block_id,
                                "type": "maps_to_processing_action",
                            }
                        )
                    api_name = block.get("api_name")
                    if api_name:
                        api_id = f"{sheet_name}:api:{api_name}"
                        nodes.append({"id": api_id, "type": "processing_api", "label": api_name, "sheet": sheet_name})
                        edges.append({"from": block_id, "to": api_id, "type": "calls_api"})
                        for request_param in block.get("request_params", []):
                            req_id = f"{sheet_name}:request:{api_name}:{request_param}"
                            nodes.append({"id": req_id, "type": "request_param", "label": request_param, "sheet": sheet_name})
                            edges.append({"from": api_id, "to": req_id, "type": "requires_request_param"})
                        for response_param in block.get("response_params", []):
                            resp_id = f"{sheet_name}:response:{api_name}:{response_param}"
                            nodes.append({"id": resp_id, "type": "response_param", "label": response_param, "sheet": sheet_name})
                            edges.append({"from": api_id, "to": resp_id, "type": "returns_response_param"})

        return self._finalize_graph(nodes, edges, processing_blocks=processing_blocks)

    def _build_analysis_graph(self) -> dict:
        if not self.analysis:
            return self._finalize_graph([], [])

        graphify = self.analysis.get("graphify")
        if isinstance(graphify, dict):
            summary = graphify.get("summary", {})
            component_props = [node["label"] for node in graphify.get("nodes", []) if node.get("type") == "component_prop"]
            component_events = [node["label"] for node in graphify.get("nodes", []) if node.get("type") == "component_event"]
            aliases = {}
            for edge in graphify.get("edges", []):
                if edge.get("type") != "aliases_prop":
                    continue
                alias_from = edge.get("from", "").split(":", 1)[-1]
                alias_to = edge.get("to", "").split(":", 1)[-1]
                if alias_from and alias_to:
                    aliases[alias_from] = alias_to
            return {
                "nodes": graphify.get("nodes", []),
                "edges": graphify.get("edges", []),
                "summary": summary,
                "component_props": component_props,
                "component_events": component_events,
                "component_prop_aliases": aliases,
            }

        component_props = [item["name"] for item in (self.analysis.get("component_contract", {}) or {}).get("props", [])]
        component_events = [item["name"] for item in (self.analysis.get("component_contract", {}) or {}).get("events", [])]
        aliases = {}
        for candidate in self.analysis.get("drift_candidates", []) or []:
            workbook_name = candidate.get("workbook_name")
            code_name = candidate.get("code_name")
            if workbook_name and code_name:
                aliases[workbook_name] = code_name
        return self._finalize_graph(
            [],
            [],
            component_props=component_props,
            component_events=component_events,
            component_prop_aliases=aliases,
        )

    def _finalize_graph(self, nodes: list[dict], edges: list[dict], **extra) -> dict:
        deduped_nodes = []
        deduped_edges = []
        seen_nodes = set()
        seen_edges = set()
        by_type = defaultdict(int)

        for node in nodes:
            key = (node.get("id"), node.get("type"))
            if key in seen_nodes:
                continue
            seen_nodes.add(key)
            deduped_nodes.append(node)
            by_type[node.get("type", "unknown")] += 1

        for edge in edges:
            key = (edge.get("from"), edge.get("to"), edge.get("type"))
            if key in seen_edges:
                continue
            seen_edges.add(key)
            deduped_edges.append(edge)

        graph = {
            "nodes": deduped_nodes,
            "edges": deduped_edges,
            "summary": {
                "node_count": len(deduped_nodes),
                "edge_count": len(deduped_edges),
                "by_type": dict(by_type),
            },
        }
        graph.update(extra)
        return graph

    def _extract_processing_blocks(self, ws, sheet_name: str) -> list[dict]:
        api_rows = [row for row in range(8, ws.max_row + 1) if ws[f"D{row}"].value == "API名"]
        action_rows = [row for row in range(8, ws.max_row + 1) if ws[f"C{row}"].value and ws[f"D{row}"].value is None]
        blocks = []
        for api_row in api_rows:
            action_row = self._find_action_row_for_api(api_row, action_rows)
            request_header_row = self._find_row(ws, api_row + 1, ws.max_row, "E", "リクエストパラメーター")
            response_label_row = self._find_row(ws, api_row + 1, ws.max_row, "D", "APIレスポンス")
            response_header_row = self._find_row(ws, response_label_row + 1 if response_label_row else api_row + 1, ws.max_row, "E", "画面項目")
            next_action_row = next((row for row in action_rows if row > api_row), ws.max_row + 1)
            request_params = []
            response_params = []

            if request_header_row and response_label_row:
                for row in range(request_header_row + 1, response_label_row):
                    name = ws[f"E{row}"].value
                    if name:
                        request_params.append(str(name))

            if response_header_row:
                for row in range(response_header_row + 1, next_action_row):
                    if ws[f"D{row}"].value == "API名":
                        break
                    value = ws[f"R{row}"].value or ws[f"E{row}"].value
                    if value and not str(value).startswith("※"):
                        response_params.append(str(value))

            blocks.append(
                {
                    "sheet": sheet_name,
                    "row": action_row,
                    "object_no": str(ws[f"B{action_row}"].value) if action_row and ws[f"B{action_row}"].value not in (None, "") else None,
                    "action_name": str(ws[f"C{action_row}"].value or ""),
                    "api_name": str(ws[f"E{api_row + 1}"].value or "").strip(),
                    "request_params": request_params,
                    "response_params": response_params,
                }
            )
        return blocks

    def _find_action_row_for_api(self, api_row: int, action_rows: list[int]) -> int:
        candidates = [row for row in action_rows if row < api_row]
        return candidates[-1] if candidates else api_row

    def _find_row(self, ws, start_row: int, end_row: int, column: str, expected: str) -> int | None:
        for row in range(start_row, end_row + 1):
            if ws[f"{column}{row}"].value == expected:
                return row
        return None

    def generate_report(self) -> dict:
        errors = [issue for issue in self.issues if issue["severity"] == "ERROR"]
        warnings = [issue for issue in self.issues if issue["severity"] == "WARNING"]
        infos = [issue for issue in self.issues if issue["severity"] == "INFO"]
        return {
            "status": "pass" if not errors else "fail",
            "summary": {
                "total_issues": len(self.issues),
                "errors": len(errors),
                "warnings": len(warnings),
                "info": len(infos),
            },
            "stats": dict(self.stats),
            "issues": self.issues,
            "quality_level": self._determine_quality_level(errors, warnings),
            "component_mode": self.component_mode,
            "graphify": {
                "workbook": self.workbook_graph["summary"],
                "analysis": self.analysis_graph["summary"],
            },
        }

    def _determine_quality_level(self, errors: list[dict], warnings: list[dict]) -> str:
        if errors:
            return "Level 0: 構造に問題あり（修正必須）"
        if len(warnings) > 3:
            return "Level 1: 最低限（実装開始可能だが手戻りリスク高）"
        if warnings:
            return "Level 2: 標準（手戻り少ない）"
        return "Level 3: 理想（認識齟齬ゼロに近い）"


def main() -> int:
    parser = argparse.ArgumentParser(description="UI設計書 品質検証スクリプト")
    parser.add_argument("excel_file", help="検証対象のExcelファイル")
    parser.add_argument("--analysis-json", help="共有コンポーネント解析JSON")
    args = parser.parse_args()

    validator = SpecValidator(args.excel_file, analysis_json=args.analysis_json)
    report = validator.validate_all()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
