"""UI設計書の品質検証スクリプト."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl


PLACEHOLDER_PREFIX = "[ILLUSTRATION PLACEHOLDER] "


class SpecValidator:
    def __init__(self, filepath: str, analysis_json: str | None = None):
        self.filepath = filepath
        self.wb = openpyxl.load_workbook(filepath)
        self.issues = []
        self.stats = defaultdict(int)
        self.analysis = self._load_analysis(analysis_json)
        self.component_mode = self._detect_component_mode()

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
            self.check_component_placeholders()
        else:
            self.check_processing_sheet()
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
