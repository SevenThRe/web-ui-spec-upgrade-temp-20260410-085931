#!/usr/bin/env python3
"""
テンプレートベースのWeb UI設計書ジェネレーター v3
==============================================

使用方法:
    python generate_from_template.py config.json
    python generate_from_template.py config.json -o output.xlsx

アーキテクチャ:
  1. template_clean.xlsx（画像なし）を読み込む
  2. 表紙シートの値を設定
  3. 外部-機能概要: 機能概要・画面一覧・処理フローを生成
  4. 内部-処理詳細: 行8以降をクリアし、プロトタイプ行スタイルを
     コピーしながら内容を書き込む。50行ごとに分页境界線を追加
  5. 外部-画面レイアウト: シート名をconfig変数で差し替え
"""

import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
from copy import copy

from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter, column_index_from_string

from docgraph_contract import compile_doc_contract


# ============================================================================
# プロトタイプ行マッピング（template_clean.xlsx の行番号）
# ============================================================================
PROTO = {
    'spacer':        8,   # 空行
    'component':     9,   # B=コンポーネント名
    'spacer2':      10,   # 空行（コンポーネント名の後）
    'action_first': 11,   # C=初期表示（最初のアクション行）
    'api_label':    12,   # D='API名'
    'api_value':    13,   # E=API名の値
    'req_label':    14,   # D='APIリクエスト'
    'req_header':   15,   # E:Q='リクエストパラメーター', R:AT='値'
    'req_data':     16,   # E:Q=パラメーター名, R:AT=説明
    'spacer_api':   19,   # APIリクエスト〜レスポンス間の空行
    'resp_label':   20,   # D='APIレスポンス'
    'resp_desc':    21,   # E=レスポンス説明文
    'resp_mode':    22,   # E='■ブロック表示' 等
    'resp_header':  23,   # E:Q='画面項目', R:AT='レスポンスパラメーター'
    'resp_data':    24,   # E:Q=画面項目, R:AT=レスポンスパラメーター
    'note':         29,   # E=※注記テキスト
    'end_spacer1':  39,   # 末尾空行1
    'end_spacer2':  40,   # 末尾空行2
    'sub_action':   41,   # B=番号, C=アクション名（2番目以降のアクション）
}

LAYOUT_PROTO = {
    'screen_id':      46,
    'screen_name':    47,
    'initial_action': 49,
    'section_title':  54,
    'object_header':  55,
    'detail':         56,
}

# マージパターン（E:Q + R:AT の同一行マージ）
MERGE_EQ_RAT = [('E', 'Q'), ('R', 'AT')]
COMPONENT_PROP_ROWS = [row for row in range(14, 42) if row not in (22, 40)]
COMPONENT_USAGE_ROWS = list(range(67, 87))
COMPONENT_FAMILY_START_ROW = 123

# 分页境界線の間隔（行数）と最初の境界行
PAGE_SEP_FIRST = 51    # 最初の分页境界行（ヘッダー7行 + コンテンツ44行）
PAGE_SEP_INTERVAL = 50 # 以降50行ごと

# 分页境界線の適用範囲（列A〜AZ）
PAGE_SEP_LAST_COL = column_index_from_string('AZ')


# ============================================================================
# ヘルパー関数
# ============================================================================

def format_date(value):
    """日付を date オブジェクトに変換"""
    if isinstance(value, str):
        try:
            return datetime.strptime(value, '%Y-%m-%d').date()
        except Exception:
            return value
    if isinstance(value, datetime):
        return value.date()
    return value


def copy_cell_style(src, tgt):
    """セルスタイルをコピー（値はコピーしない）"""
    if src.has_style:
        tgt.font = copy(src.font)
        tgt.border = copy(src.border)
        tgt.fill = copy(src.fill)
        tgt.number_format = src.number_format
        tgt.alignment = copy(src.alignment)
    else:
        tgt.font = Font()
        tgt.border = Border()
        tgt.fill = PatternFill()
        tgt.alignment = Alignment()


def clear_row(ws, row_num, max_col):
    """指定行の値とスタイルをクリア"""
    for col in range(1, max_col + 1):
        try:
            cell = ws.cell(row=row_num, column=col)
            cell.value = None
            cell.font = Font()
            cell.border = Border()
            cell.fill = PatternFill()
            cell.alignment = Alignment()
        except AttributeError:
            pass


def clear_row_values(ws, row_num, max_col):
    """指定行の値だけをクリアし、スタイルは保持する"""
    for col in range(1, max_col + 1):
        try:
            ws.cell(row=row_num, column=col).value = None
        except AttributeError:
            pass


def apply_page_separator(ws, row_num, last_col=PAGE_SEP_LAST_COL):
    """
    指定行の全列（A〜AZ）にthin底辺ボーダーを追加して分页境界線を引く。
    既存のボーダーを保持しつつ bottom=thin を上書きする。
    """
    thin = Side(style='thin')
    for col_idx in range(1, last_col + 1):
        cell = ws.cell(row=row_num, column=col_idx)
        existing = cell.border
        # 既存の左右上ボーダーを保持して bottom だけ追加
        new_border = Border(
            left=existing.left if existing and existing.left else Side(),
            right=existing.right if existing and existing.right else Side(),
            top=existing.top if existing and existing.top else Side(),
            bottom=thin,
            diagonal=existing.diagonal if existing else None,
            diagonal_direction=existing.diagonal_direction if existing else None,
        )
        cell.border = new_border


# ============================================================================
# メインクラス
# ============================================================================

class TemplateGenerator:
    """テンプレートベースのUI設計書ジェネレーター"""

    def __init__(self, config, template_path=None):
        self.config = config
        self.shared_component_mode = self._is_shared_component_mode()

        if template_path is None:
            template_path = Path(__file__).parent.parent / "assets" / "template_clean.xlsx"

        self.tpl_path = Path(template_path)
        if not self.tpl_path.exists():
            fallback = Path(__file__).parent.parent / "assets" / "template.xlsx"
            if fallback.exists():
                self.tpl_path = fallback
            else:
                raise FileNotFoundError(f"テンプレートが見つかりません: {template_path}")

        self.wb = load_workbook(self.tpl_path)
        self._proto_wb = load_workbook(self.tpl_path)
        self._proto_ws = self._proto_wb["内部-処理詳細"]
        self._proto_max_col = self._proto_ws.max_column
        self._layout_proto_sheet_name = next(
            (name for name in self._proto_wb.sheetnames if name.startswith("外部-画面レイアウト-")),
            None,
        )

        if not self.shared_component_mode:
            self._strip_images()

    def _strip_images(self):
        """全シートから画像を除去"""
        for sname in self.wb.sheetnames:
            ws = self.wb[sname]
            if hasattr(ws, '_images'):
                ws._images = []

    def _is_shared_component_mode(self):
        component_contract = self.config.get("component_contract", {}) or {}
        return component_contract.get("mode") == "shared_component"

    # ----------------------------------------------------------------
    # プロトタイプ行操作
    # ----------------------------------------------------------------

    def _copy_proto_row(self, ws, target_row, proto_key, values=None, merges=None):
        """
        テンプレートのプロトタイプ行スタイルをtarget_rowにコピーし、
        valuesで指定されたセルに値を設定する。

        Args:
            ws: 書き込み先ワークシート
            target_row: 書き込み先行番号
            proto_key: PROTO辞書のキー（または直接行番号）
            values: {列文字: 値} の辞書
            merges: [(開始列文字, 終了列文字), ...] 同一行のマージパターン
        """
        proto_row = PROTO[proto_key] if isinstance(proto_key, str) else proto_key

        for col_idx in range(1, self._proto_max_col + 1):
            src = self._proto_ws.cell(row=proto_row, column=col_idx)
            tgt = ws.cell(row=target_row, column=col_idx)
            copy_cell_style(src, tgt)
            tgt.value = None

        # 行高さコピー（Noneの場合はデフォルト高さにリセット）
        h = self._proto_ws.row_dimensions[proto_row].height
        ws.row_dimensions[target_row].height = h

        if merges:
            for (sc, ec) in merges:
                try:
                    ws.merge_cells(f"{sc}{target_row}:{ec}{target_row}")
                except Exception:
                    pass

        if values:
            for col_letter, val in values.items():
                try:
                    ws[f"{col_letter}{target_row}"] = val
                except AttributeError:
                    pass

    def _copy_layout_proto_row(self, ws, target_row, proto_key, values=None):
        """画面レイアウト用のプロトタイプ行スタイルをコピーする"""
        if not self._layout_proto_sheet_name:
            raise ValueError("画面レイアウト用テンプレートシートが見つかりません")

        proto_row = LAYOUT_PROTO[proto_key] if isinstance(proto_key, str) else proto_key
        proto_ws = self._proto_wb[self._layout_proto_sheet_name]

        for col_idx in range(1, proto_ws.max_column + 1):
            src = proto_ws.cell(row=proto_row, column=col_idx)
            tgt = ws.cell(row=target_row, column=col_idx)
            copy_cell_style(src, tgt)
            tgt.value = None

        h = proto_ws.row_dimensions[proto_row].height
        ws.row_dimensions[target_row].height = h

        if values:
            for col_letter, val in values.items():
                ws[f"{col_letter}{target_row}"] = val

    # ----------------------------------------------------------------
    # 表紙シート
    # ----------------------------------------------------------------

    def fill_cover(self):
        """表紙シートに設定値を書き込む"""
        ws = self.wb["表紙"]
        cover = self.config.get("cover", {})

        mapping = {
            "C4":  cover.get("company", ""),
            "C5":  cover.get("project", ""),
            "C6":  cover.get("system", ""),
            "C7":  cover.get("function_name", ""),
            "C8":  cover.get("function_id", ""),
            "C10": format_date(cover.get("create_date", "")),
            "C11": cover.get("author", "${username}"),
            "C12": format_date(cover.get("update_date", "")),
            "C13": cover.get("update_author", "${username}"),
        }
        for cell_ref, val in mapping.items():
            ws[cell_ref] = val

    # ----------------------------------------------------------------
    # 外部-機能概要シート
    # ----------------------------------------------------------------

    def fill_overview(self):
        """
        外部-機能概要シートに内容を書き込む。

        Config の overview セクション:
          {
            "description": "機能全体の説明文（H9）",
            "screens": [
              {
                "name": "コンポーネント名（物理名）例: 現職エリア（gensyokuarea）",
                "descriptions": [
                  "ブロックモードの説明",
                  "一覧モードの説明"
                ]
              }
            ],
            "flow_description": "処理フローの説明文（H19）"
          }

        生成ルール（AI向けhook）:
          - description: 対象機能のAPIリスト・画面名から、機能の目的と動作を
            2〜4文で要約する。呼出条件（ブロック/一覧モード等）があれば明記する。
          - screens[].name: "{UI表示名}（{物理名/コンポーネントID}）" の形式
          - screens[].descriptions: 各画面の動作を1文ずつ列挙。APIレスポンスの
            反映先・表示条件・モード分岐などを具体的に記述する。
          - flow_description: APIコールの順序・画面遷移・分岐条件を箇条書きで
            記述する。フロー図がある場合は "以下に示す" で誘導文を添える。
        """
        if "外部-機能概要" not in self.wb.sheetnames:
            return
        ws = self.wb["外部-機能概要"]
        overview = self.config.get("overview", {})
        self._clear_overview_dynamic_values(ws)

        # H9: 機能概要説明文
        description = overview.get("description", "")
        if description:
            ws["H9"] = description
            ws["H9"].alignment = Alignment(horizontal="left", vertical="top",
                                           wrap_text=True)

        # 画面一覧（C列=コンポーネント名, H列=説明）
        screens = overview.get("screens", [])
        start_row = 12  # 最初のコンポーネント行
        for i, screen in enumerate(screens):
            name_row = start_row + i * 3        # C列: コンポーネント名
            desc_rows = screen.get("descriptions", [])

            ws.cell(row=name_row, column=3).value = screen.get("name", "")

            for j, desc in enumerate(desc_rows):
                ws.cell(row=name_row + 1 + j, column=8).value = desc

        # H19: 処理フロー説明文
        flow_desc = overview.get("flow_description", "")
        if flow_desc:
            ws["H19"] = flow_desc
            ws["H19"].alignment = Alignment(horizontal="left", vertical="top",
                                            wrap_text=True)

    def _clear_overview_dynamic_values(self, ws):
        for row in range(12, 41):
            ws.cell(row=row, column=3).value = None
        for row in range(9, 61):
            ws.cell(row=row, column=8).value = None

    def fill_revision_history(self):
        if "改定履歴" not in self.wb.sheetnames:
            return

        ws = self.wb["改定履歴"]
        cover = self.config.get("cover", {}) or {}
        revision = self.config.get("revision_history", {}) or {}

        for col in range(1, 12):
            ws.cell(row=8, column=col).value = None

        operation = str(revision.get("operation") or revision.get("type") or "new").lower()
        default_content = "初版作成" if operation in {"new", "create", "initial", "first"} else "仕様変更"

        ws["A8"] = revision.get("ticket_no", "")
        ws["B8"] = revision.get("sheet_name", "全体")
        ws["C8"] = revision.get("description") or revision.get("change_summary") or default_content
        ws["J8"] = format_date(
            revision.get("date")
            or cover.get("update_date")
            or cover.get("create_date")
            or ""
        )
        ws["K8"] = (
            revision.get("author")
            or cover.get("update_author")
            or cover.get("author")
            or "${username}"
        )

    # ----------------------------------------------------------------
    # 画面レイアウトシート名の変数差し替え
    # ----------------------------------------------------------------

    def rename_layout_sheets(self):
        """
        外部-画面レイアウトシートの名前をconfigの変数で差し替える。

        Config の screen_layouts セクション:
          [
            {
              "template_sheet": "外部-画面レイアウト-現職エリア",   # テンプレート内の既存シート名
              "output_name": "外部-画面レイアウト-社員検索",         # 出力時のシート名
              "title": "社員検索画面"                               # 任意の表示タイトル
            }
          ]

        シート名命名規則:
          - 機能レベルの画面: "外部-画面レイアウト-{機能名称}"
            例) "外部-画面レイアウト-社員検索"
          - UIコンポーネントレベル: "外部-画面レイアウト-{UI部品名称}"
            例) "外部-画面レイアウト-現職エリア", "外部-画面レイアウト-経歴モーダル"
        """
        screen_layouts = self.config.get("screen_layouts", [])
        available_layout_sheets = [
            name for name in self.wb.sheetnames
            if name.startswith("外部-画面レイアウト-")
        ]
        used_sources = set()
        for layout in screen_layouts:
            tpl_name = layout.get("template_sheet", "")
            out_name = layout.get("output_name", "")
            source_name = tpl_name if tpl_name in self.wb.sheetnames else None
            if not source_name and out_name in self.wb.sheetnames:
                source_name = out_name
            if not source_name:
                source_name = next(
                    (name for name in available_layout_sheets if name not in used_sources and name != out_name),
                    None,
                )
            if source_name and out_name and source_name in self.wb.sheetnames:
                ws = self.wb[source_name]
                ws.title = out_name
                used_sources.add(out_name)

    def prune_unused_layout_sheets(self):
        screen_layouts = list(self.config.get("screen_layouts", []) or [])
        if not screen_layouts:
            return
        expected = {
            layout.get("output_name") or layout.get("template_sheet")
            for layout in screen_layouts
        }
        for sheet_name in list(self.wb.sheetnames):
            if sheet_name.startswith("外部-画面レイアウト-") and sheet_name not in expected:
                self.wb.remove(self.wb[sheet_name])

    def generate_screen_layouts(self):
        """外部-画面レイアウトシートへ画面ID・初期表示・オブジェクト定義を書き込む"""
        layout_entries = self._resolve_layout_entries()
        for index, (layout, screen) in enumerate(layout_entries, start=1):
            sheet_name = layout.get("output_name") or layout.get("template_sheet")
            if not sheet_name or sheet_name not in self.wb.sheetnames:
                continue
            self._populate_layout_sheet(self.wb[sheet_name], screen, layout, index)

    def _resolve_layout_entries(self):
        screen_layouts = list(self.config.get("screen_layouts", []) or [])
        screens = list(self.config.get("screens", []) or [])

        if not screen_layouts:
            layout_names = [
                name for name in self.wb.sheetnames
                if name.startswith("外部-画面レイアウト-")
            ]
            screen_layouts = [{"output_name": name, "template_sheet": name} for name in layout_names]

        entries = []
        for index, layout in enumerate(screen_layouts):
            matched_screen = self._match_screen_for_layout(layout, screens, index)
            entries.append((layout, matched_screen))
        return entries

    def _match_screen_for_layout(self, layout, screens, index):
        if index < len(screens):
            return screens[index]

        output_name = str(layout.get("output_name") or layout.get("template_sheet") or "")
        suffix = output_name.replace("外部-画面レイアウト-", "")
        for screen in screens:
            for candidate in (
                screen.get("sheet_name"),
                screen.get("output_name"),
                screen.get("layout_sheet"),
                screen.get("name"),
            ):
                if candidate and candidate == suffix:
                    return screen
        return {}

    def _populate_layout_sheet(self, ws, screen, layout, index):
        for merged_range in list(ws.merged_cells.ranges):
            if merged_range.min_row >= 46:
                ws.unmerge_cells(str(merged_range))

        max_col = ws.max_column
        for row in range(46, ws.max_row + 1):
            clear_row_values(ws, row, max_col)

        screen_name = str(
            screen.get("title")
            or screen.get("display_name")
            or screen.get("name")
            or (layout.get("output_name") or "").replace("外部-画面レイアウト-", "")
            or f"画面{index}"
        )
        screen_id = self._resolve_layout_screen_id(screen, layout, screen_name, index)

        row = 46
        self._copy_layout_proto_row(ws, row, 'screen_id', values={'C': '画面ID', 'H': screen_id})
        row += 1
        self._copy_layout_proto_row(ws, row, 'screen_name', values={'C': '画面名', 'H': screen_name})
        row += 2

        initial_lines = self._build_initial_layout_lines(screen)
        if initial_lines:
            self._copy_layout_proto_row(ws, row, 'initial_action', values={'C': '初期表示'})
            row += 1
            row = self._write_layout_detail_lines(ws, row, initial_lines)
            row += 2

        section_title = str(screen.get("section_name") or screen_name)
        if section_title:
            self._copy_layout_proto_row(ws, row, 'section_title', values={'C': section_title})
            row += 1

        for object_index, obj in enumerate(screen.get("objects", []) or [], start=1):
            object_no = obj.get("no", object_index)
            self._copy_layout_proto_row(
                ws,
                row,
                'object_header',
                values={
                    'B': object_no,
                    'C': obj.get("name", f"オブジェクト{object_no}"),
                },
            )
            row += 1

            detail_lines = self._build_object_detail_lines(obj)
            row = self._write_layout_detail_lines(ws, row, detail_lines)
            row += 1

    def _resolve_layout_screen_id(self, screen, layout, screen_name, index):
        if self.shared_component_mode:
            shared_component_id = self._shared_component_id()
            if shared_component_id:
                return shared_component_id

        return str(
            screen.get("id")
            or screen.get("screen_id")
            or layout.get("screen_id")
            or self._derive_screen_id(screen_name, index)
        )

    def _derive_screen_id(self, screen_name, index):
        ascii_name = ''.join(ch.lower() if ch.isalnum() else '_' for ch in str(screen_name))
        normalized = '_'.join(part for part in ascii_name.split('_') if part)
        if normalized:
            return normalized

        base = str(self.config.get("cover", {}).get("function_id") or "screen")
        return f"{base}_{index}"

    def _shared_component_id(self):
        contract = self.config.get("component_contract", {}) or {}
        for candidate in (
            contract.get("component_id"),
            contract.get("component_file"),
            self.config.get("cover", {}).get("function_id"),
        ):
            if candidate:
                return Path(str(candidate)).stem
        return ""

    def _build_initial_layout_lines(self, screen):
        lines = []
        initial_display = screen.get("initial_display", {}) or {}

        for idx, action in enumerate(initial_display.get("actions", []) or []):
            lines.append({
                "label": "動作" if idx == 0 else None,
                "value": action,
            })

        api_lines = []
        for api in initial_display.get("apis", []) or []:
            if isinstance(api, dict):
                api_name = api.get("name") or api.get("id") or ""
                api_id = api.get("id")
                if api_name and api_id and api_id not in api_name:
                    api_lines.append(f"{api_name}(id:{api_id})")
                elif api_name:
                    api_lines.append(api_name)
            elif api:
                api_lines.append(str(api))

        if not lines:
            processing = self.config.get("processing", {}) or {}
            for api in processing.get("apis", []) or []:
                if api.get("action_type") == "初期表示":
                    response_description = api.get("response_description")
                    if response_description:
                        lines.append({"label": "動作", "value": response_description})
                    api_name = api.get("name")
                    if api_name:
                        api_lines.append(api_name)
                    break

        for idx, api_value in enumerate(api_lines):
            lines.append({
                "label": "API" if idx == 0 else None,
                "value": api_value,
            })

        return lines

    def _build_object_detail_lines(self, obj):
        lines = []

        obj_type = obj.get("type")
        if obj_type:
            lines.append({"label": "種類", "value": obj_type})

        for idx, value in enumerate(obj.get("attributes", []) or []):
            lines.append({"label": "属性" if idx == 0 else None, "value": value})

        for idx, value in enumerate(obj.get("actions", []) or []):
            lines.append({"label": "動作" if idx == 0 else None, "value": value})

        for idx, value in enumerate(obj.get("display_controls", []) or []):
            lines.append({"label": "表示制御" if idx == 0 else None, "value": value})

        api_values = obj.get("apis")
        if api_values is None:
            api_values = []
            if obj.get("api"):
                api_values.append(obj.get("api"))
        for idx, value in enumerate(api_values or []):
            if isinstance(value, dict):
                api_name = value.get("name") or value.get("id") or ""
                api_id = value.get("id")
                api_id_text = str(api_id) if api_id not in (None, "") else ""
                if api_name and api_id_text and api_id_text not in str(api_name):
                    value = f"{api_name}(id:{api_id_text})"
                else:
                    value = api_name
            lines.append({"label": "API" if idx == 0 else None, "value": value})

        errors = obj.get("error_definitions", []) or []
        for idx, error in enumerate(errors):
            lines.append({
                "label": "エラー" if idx == 0 else None,
                "value": error.get("condition", ""),
                "message_id": error.get("message_id", ""),
                "object_no": error.get("object_no", ""),
            })

        return lines

    def _write_layout_detail_lines(self, ws, row, lines):
        for line in lines:
            values = {'H': line.get("value", "")}
            label = line.get("label")
            if label:
                values['D'] = label
            if "message_id" in line:
                values['AG'] = line.get("message_id", "")
                values['AR'] = line.get("object_no", "")
            self._copy_layout_proto_row(ws, row, 'detail', values=values)
            row += 1
        return row

    # ----------------------------------------------------------------
    # 内部-処理詳細シート
    # ----------------------------------------------------------------

    def generate_processing(self):
        """
        内部-処理詳細シートを生成する。

        Config の processing セクション:
          {
            "component_name": "現職エリア（gensyokuarea）",  # B9に表示
            "apis": [
              {
                "name": "API名",
                "action_type": "初期表示",        # 省略時は "初期表示"
                "action_number": null,            # 2番目以降はB列の番号（1,2...）
                "request_params": [
                  {"name": "パラメーター名", "description": "説明"}
                ],
                "response_description": "レスポンス全体の説明文",
                "display_mode": "■ブロック表示",  # 省略時は "■ブロック表示"
                "response_params": [
                  {
                    "screen_item": "画面項目名",
                    "response_param": "レスポンスパラメーター名 or 説明",
                    "note": "AA列の条件注記（省略可）"
                  }
                ],
                "notes": [
                  "※レスポンスパラメーター「xxx」がnoneの場合...",
                  "※対象社員の顔写真がない場合..."
                ]
              }
            ]
          }

        ※notes の生成ガイドライン（AI向けhook）:
          - response_params に条件分岐・例外動作がある場合は必ず notes に追記
          - 「※{パラメーター名}が{値}の場合、{動作}」の書式を使う
          - 複数条件は行を分けて記述する
        """
        if "内部-処理詳細" not in self.wb.sheetnames:
            return

        ws = self.wb["内部-処理詳細"]
        if self.shared_component_mode:
            self.generate_component_processing()
            return

        processing = self.config.get("processing", {})
        apis = processing.get("apis", [])
        component_name = processing.get("component_name", "")

        if not apis and not component_name:
            return

        # 行8以降のマージセルを解除
        for mc in list(ws.merged_cells.ranges):
            if mc.min_row >= 8:
                ws.unmerge_cells(str(mc))

        # 行8以降をクリア
        max_col = ws.max_column
        for row in range(8, ws.max_row + 1):
            clear_row(ws, row, max_col)

        # --- 書き込み開始 ---
        cur = 8

        self._copy_proto_row(ws, cur, 'spacer')
        cur += 1

        self._copy_proto_row(ws, cur, 'component', values={'B': component_name})
        cur += 1

        self._copy_proto_row(ws, cur, 'spacer2')
        cur += 1

        for api_idx, api in enumerate(apis):
            action_type   = api.get("action_type", "初期表示")
            action_number = api.get("action_number", None)

            # アクション行
            if api_idx == 0:
                self._copy_proto_row(ws, cur, 'action_first',
                                     values={'C': action_type})
            else:
                self._copy_proto_row(ws, cur, 'sub_action',
                                     values={
                                         'B': action_number if action_number is not None else api_idx,
                                         'C': action_type
                                     })
            cur += 1

            # API名
            self._copy_proto_row(ws, cur, 'api_label', values={'D': 'API名'})
            cur += 1
            self._copy_proto_row(ws, cur, 'api_value',
                                 values={'E': api.get("name", "")})
            cur += 1

            # APIリクエスト
            self._copy_proto_row(ws, cur, 'req_label', values={'D': 'APIリクエスト'})
            cur += 1
            self._copy_proto_row(ws, cur, 'req_header',
                                 values={'E': 'リクエストパラメーター', 'R': '値'},
                                 merges=MERGE_EQ_RAT)
            cur += 1

            for param in api.get("request_params", []):
                self._copy_proto_row(ws, cur, 'req_data',
                                     values={
                                         'E': param.get("name", ""),
                                         'R': param.get("description", "")
                                     },
                                     merges=MERGE_EQ_RAT)
                cur += 1

            # スペーサー
            self._copy_proto_row(ws, cur, 'spacer_api')
            cur += 1

            # APIレスポンス
            self._copy_proto_row(ws, cur, 'resp_label', values={'D': 'APIレスポンス'})
            cur += 1
            self._copy_proto_row(ws, cur, 'resp_desc',
                                 values={'E': api.get("response_description", "")})
            cur += 1
            self._copy_proto_row(ws, cur, 'resp_mode',
                                 values={'E': api.get("display_mode", "■ブロック表示")})
            cur += 1

            # レスポンスパラメーターヘッダー
            self._copy_proto_row(ws, cur, 'resp_header',
                                 values={'E': '画面項目', 'R': 'レスポンスパラメーター'},
                                 merges=MERGE_EQ_RAT)
            cur += 1

            # レスポンスデータ行
            for rparam in api.get("response_params", []):
                values = {
                    'E': rparam.get("screen_item", ""),
                    'R': rparam.get("response_param", "")
                }
                note_inline = rparam.get("note", "")
                if note_inline:
                    # note が既に ※ で始まっていない場合は付与
                    values['AA'] = note_inline if note_inline.startswith('※') else f"※{note_inline}"

                self._copy_proto_row(ws, cur, 'resp_data',
                                     values=values,
                                     merges=MERGE_EQ_RAT)
                cur += 1

            # ※ 注記行（APIブロック末尾）
            for note_text in api.get("notes", []):
                # ※ プレフィックスを確保
                if note_text and not note_text.startswith('※'):
                    note_text = f"※{note_text}"
                self._copy_proto_row(ws, cur, 'note', values={'E': note_text})
                cur += 1

            # APIブロック間スペーサー
            self._copy_proto_row(ws, cur, 'end_spacer1')
            cur += 1

        # 末尾スペーサー
        self._copy_proto_row(ws, cur, 'end_spacer2')
        cur += 1

        # ----------------------------------------------------------------
        # 分页境界線を追加（50行ごと: 行51, 101, 151 ...）
        # ----------------------------------------------------------------
        total_rows = cur
        sep_row = PAGE_SEP_FIRST
        while sep_row <= total_rows:
            apply_page_separator(ws, sep_row)
            sep_row += PAGE_SEP_INTERVAL

        # 最終行にも境界線
        if total_rows > 0 and total_rows != sep_row - PAGE_SEP_INTERVAL:
            apply_page_separator(ws, total_rows)

    def generate_component_processing(self):
        contract = self.config.get("component_contract", {}) or {}
        if not contract:
            return

        ws = self.wb["内部-処理詳細"]
        self._prepare_component_processing_sheet(ws)

        profile = self._resolve_component_processing_profile(contract)
        if profile == "family":
            self._generate_component_processing_family(ws, contract)
            return

        self._generate_component_processing_simple(ws, contract)

    def _prepare_component_processing_sheet(self, ws):
        for mc in list(ws.merged_cells.ranges):
            if mc.min_row >= 8:
                ws.unmerge_cells(str(mc))

        max_col = ws.max_column
        for row in range(8, ws.max_row + 1):
            clear_row_values(ws, row, max_col)

    def _resolve_component_processing_profile(self, contract):
        explicit = str(contract.get("profile") or "").strip().lower()
        if explicit in {"simple", "family"}:
            return explicit

        composition_mode = str(contract.get("composition_mode") or "").strip().lower()
        if composition_mode == "family" or contract.get("nested_components"):
            return "family"

        return "simple"

    def _write_component_processing_header(self, ws, contract):
        self._copy_proto_row(ws, 9, 9, values={"B": contract.get("component_name", "")})
        self._copy_proto_row(ws, 10, 10, values={"C": contract.get("summary", "")})
        self._copy_proto_row(ws, 12, 12, values={"D": "パラメーター一覧"})
        self._copy_proto_row(ws, 13, 13, values={"E": "パラメーター"})

    def _write_component_props(self, ws, contract):
        show_prop_metadata = bool(contract.get("show_prop_metadata_in_rows", False))
        for row, prop in zip(COMPONENT_PROP_ROWS, contract.get("props", [])):
            values = {"E": prop.get("name", "")}
            if show_prop_metadata:
                details = []
                if prop.get("type"):
                    details.append(f"type: {prop['type']}")
                if prop.get("default") is not None:
                    details.append(f"default: {prop['default']}")
                if prop.get("description"):
                    details.append(prop["description"])
                if details:
                    values["H"] = " / ".join(details)
            self._copy_proto_row(ws, row, 14, values=values)

    def _write_component_events(self, ws, contract, start_row=45, note_value_mode="note_text"):
        heading_row = start_row
        circled_numbers = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩"]
        self._copy_proto_row(ws, heading_row, 45, values={"D": contract.get("events_heading", "イベント")})
        current_row = heading_row + 1
        for index, event in enumerate(contract.get("events", []), start=1):
            if current_row > 62 and start_row == 45:
                break
            self._copy_proto_row(
                ws,
                current_row,
                46,
                values={
                    "E": circled_numbers[index - 1] if index <= len(circled_numbers) else str(index),
                    "F": event.get("name", ""),
                },
            )
            row = current_row + 1
            payload_labels = event.get("payload_labels", []) or []
            for payload_index, label in enumerate(payload_labels, start=1):
                if row > 62 and start_row == 45:
                    break
                payload_values = {"F": f"戻り値{payload_index}"}
                if note_value_mode == "payload_label" and label:
                    payload_values["G"] = label
                self._copy_proto_row(ws, row, 47, values=payload_values)
                row += 1
            for note_line in event.get("notes", []) or []:
                if row > 62 and start_row == 45:
                    break
                self._copy_proto_row(ws, row, 48, values={"F": "※", "G": note_line})
                row += 1
            current_row = row + 1

    def _write_component_usage_example(self, ws, contract, start_row=65, profile="simple"):
        default_heading = "◆共通コンポーネントの簡単な実装例" if profile == "simple" else "◆ポップアップ呼出例"
        self._copy_proto_row(
            ws,
            start_row,
            65,
            values={"D": contract.get("usage_example_heading", default_heading)},
        )
        usage_lines = (contract.get("usage_example", {}) or {}).get("lines", [])
        usage_rows = COMPONENT_USAGE_ROWS if start_row == 65 else list(range(start_row + 2, start_row + 2 + len(usage_lines)))
        for row, line in zip(usage_rows, usage_lines):
            usage_value = line
            usage_col = "E"
            if isinstance(line, dict):
                usage_value = line.get("text", "")
                usage_col = line.get("column", "E")
            self._copy_proto_row(ws, row, 67, values={usage_col: usage_value})

    def _write_wide_table_section(self, ws, row, label, header_left, header_right, entries, note_key=None):
        if label:
            self._copy_proto_row(ws, row, 14, values={"D": label})
            row += 1
        self._copy_proto_row(
            ws,
            row,
            15,
            values={"E": header_left, "R": header_right},
            merges=MERGE_EQ_RAT,
        )
        row += 1
        for entry in entries:
            values = {
                "E": entry.get("left", ""),
                "R": entry.get("right", ""),
            }
            note_value = entry.get(note_key or "note", "")
            if note_value:
                values["AA"] = note_value
            self._copy_proto_row(ws, row, 16, values=values, merges=MERGE_EQ_RAT)
            row += 1
        return row

    def _generate_component_processing_simple(self, ws, contract):
        self._write_component_processing_header(ws, contract)
        self._write_component_props(ws, contract)
        self._write_component_events(ws, contract)
        self._write_component_usage_example(ws, contract, profile="simple")
        self._render_component_visual_rules(ws, contract.get("visual_rules", []) or [], profile="simple")

    def _generate_component_processing_family(self, ws, contract):
        self._write_component_processing_header(ws, contract)
        self._write_component_props(ws, contract)
        self._write_component_events(ws, contract)
        self._write_component_usage_example(ws, contract, profile="family")
        self._render_component_visual_rules(ws, contract.get("visual_rules", []) or [], profile="family")
        self._render_family_nested_components(ws, contract)

    def _render_component_visual_rules(self, ws, visual_rules, profile="simple"):
        has_images = len(getattr(ws, "_images", [])) > 0
        if profile == "family":
            slots = [
                {
                    "heading_row": 90,
                    "heading_col": "D",
                    "line_rows": [91, 92, 93, 94, 95, 96],
                    "line_cols": ["E", "F", "F", "F", "F", "F"],
                    "example_label_row": 98,
                    "example_label_col": "F",
                    "placeholder_row": 99,
                    "placeholder_col": "F",
                },
                {
                    "index_row": 110,
                    "index_col": "B",
                    "heading_row": 110,
                    "heading_col": "C",
                    "line_rows": [111],
                    "line_cols": ["E"],
                    "example_label_row": 112,
                    "example_label_col": "D",
                    "placeholder_row": 113,
                    "placeholder_col": "E",
                    "expandable": True,
                    "max_content_row": COMPONENT_FAMILY_START_ROW - 3,
                },
            ]
        else:
            slots = [
                {
                    "heading_row": 90,
                    "heading_col": "D",
                    "line_rows": [91, 92, 93, 94, 95, 96],
                    "line_cols": ["E", "F", "F", "F", "F", "F"],
                    "example_label_row": 98,
                    "example_label_col": "F",
                    "placeholder_row": 99,
                    "placeholder_col": "F",
                },
                {
                    "index_row": 110,
                    "index_col": "B",
                    "heading_row": 110,
                    "heading_col": "C",
                    "line_rows": [111],
                    "line_cols": ["E"],
                    "example_label_row": 112,
                    "example_label_col": "D",
                    "placeholder_row": 113,
                    "placeholder_col": "E",
                },
            ]

        for slot, rule in zip(slots, visual_rules):
            heading_values = {slot["heading_col"]: rule.get("heading", "")}
            if "index_row" in slot and rule.get("index") is not None and slot["index_row"] == slot["heading_row"]:
                heading_values[slot["index_col"]] = rule.get("index")
            elif "index_row" in slot and rule.get("index") is not None:
                self._copy_proto_row(
                    ws,
                    slot["index_row"],
                    slot["index_row"],
                    values={slot["index_col"]: rule.get("index")},
                )
            self._copy_proto_row(
                ws,
                slot["heading_row"],
                slot["heading_row"],
                values=heading_values,
            )
            line_rows = list(slot["line_rows"])
            line_cols = list(slot["line_cols"])
            example_label_row = slot["example_label_row"]
            placeholder_row = slot["placeholder_row"]

            lines = rule.get("lines", []) or []
            if slot.get("expandable") and len(lines) > len(line_rows):
                start_row = line_rows[0]
                max_content_row = slot.get("max_content_row", start_row + len(lines))
                expanded_rows = list(range(start_row, min(start_row + len(lines), max_content_row + 1)))
                line_rows = expanded_rows
                line_cols = [line_cols[0]] * len(expanded_rows)
                example_label_row = min(expanded_rows[-1] + 2, max_content_row + 1)
                placeholder_row = min(example_label_row + 1, max_content_row + 2)

            for row, col, line in zip(line_rows, line_cols, lines):
                self._copy_proto_row(ws, row, slot["line_rows"][0], values={col: line})
            self._copy_proto_row(
                ws,
                example_label_row,
                slot["example_label_row"],
                values={slot['example_label_col']: rule.get("example_label", "")},
            )
            if not has_images:
                self._copy_proto_row(
                    ws,
                    placeholder_row,
                    slot["placeholder_row"],
                    values={
                        slot['placeholder_col']: (
                            f"[ILLUSTRATION PLACEHOLDER] {rule.get('placeholder', 'illustration required')}"
                        )
                    },
                )

    def _render_family_nested_components(self, ws, contract):
        composition_mode = str(contract.get("composition_mode") or "family").lower()
        include_nested = contract.get("include_nested_components")
        if include_nested is None:
            include_nested = not bool(contract.get("skip_internal_component_fill", False))

        nested_components = list(contract.get("nested_components", []) or [])
        if composition_mode != "family" or not include_nested or not nested_components:
            return

        current_row = COMPONENT_FAMILY_START_ROW
        self._copy_proto_row(
            ws,
            current_row,
            65,
            values={"D": contract.get("family_heading", "◆内部コンポーネント構成")},
        )
        current_row += 2

        for nested_index, nested in enumerate(nested_components, start=1):
            current_row = self._render_nested_component_block(ws, current_row, nested, nested_index)
            current_row += 2

    def _render_nested_component_block(self, ws, start_row, nested, nested_index):
        current_row = start_row

        component_name = nested.get("component_name") or nested.get("name") or f"内部コンポーネント{nested_index}"
        self._copy_proto_row(ws, current_row, 9, values={"B": component_name})
        current_row += 1

        summary = nested.get("summary") or nested.get("description") or ""
        self._copy_proto_row(ws, current_row, 10, values={"C": summary})
        current_row += 2

        param_entries = []
        for prop in nested.get("props", []) or []:
            if isinstance(prop, dict):
                detail_bits = []
                if prop.get("description"):
                    detail_bits.append(prop["description"])
                if prop.get("type"):
                    detail_bits.append(f"type: {prop['type']}")
                if prop.get("default") is not None:
                    detail_bits.append(f"default: {prop['default']}")
                param_entries.append({
                    "left": prop.get("name", ""),
                    "right": " / ".join(detail_bits),
                })
            elif prop:
                param_entries.append({"left": str(prop), "right": ""})

        current_row = self._write_wide_table_section(
            ws,
            current_row,
            nested.get("parameter_heading", "委譲パラメーター"),
            nested.get("parameter_label", "パラメーター"),
            nested.get("parameter_value_label", "内容"),
            param_entries,
        )

        responsibility_entries = [
            {"left": str(index), "right": line}
            for index, line in enumerate(nested.get("responsibilities", []) or [], start=1)
        ]
        if responsibility_entries:
            current_row += 1
            current_row = self._write_wide_table_section(
                ws,
                current_row,
                nested.get("responsibility_heading", "内部責務"),
                nested.get("responsibility_label", "処理項目"),
                nested.get("responsibility_value_label", "内容"),
                responsibility_entries,
            )

        current_row += 1
        self._copy_proto_row(
            ws,
            current_row,
            45,
            values={"D": nested.get("events_heading", "イベント")},
        )
        current_row += 1

        circled_numbers = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩"]
        for event_index, event in enumerate(nested.get("events", []) or [], start=1):
            self._copy_proto_row(
                ws,
                current_row,
                46,
                values={
                    "E": circled_numbers[event_index - 1] if event_index <= len(circled_numbers) else str(event_index),
                    "F": event.get("name", ""),
                },
            )
            current_row += 1

            for payload_index, label in enumerate(event.get("payload_labels", []) or [], start=1):
                self._copy_proto_row(
                    ws,
                    current_row,
                    47,
                    values={"F": f"戻り値{payload_index}"},
                )
                current_row += 1

            for note_line in event.get("notes", []) or []:
                self._copy_proto_row(ws, current_row, 48, values={"F": "※", "G": note_line})
                current_row += 1

            current_row += 1

        self._copy_proto_row(
            ws,
            current_row,
            65,
            values={"D": nested.get("usage_heading", "◆親コンポーネントとの連携")},
        )
        current_row += 1

        usage_lines = (
            (nested.get("usage_example", {}) or {}).get("lines")
            or nested.get("behavior_lines")
            or nested.get("integration_lines")
            or []
        )
        usage_entries = [
            {"left": str(index), "right": line}
            for index, line in enumerate(usage_lines, start=1)
        ]
        current_row = self._write_wide_table_section(
            ws,
            current_row,
            None,
            nested.get("usage_table_label", "連携項目"),
            nested.get("usage_table_value_label", "内容"),
            usage_entries,
        )

        return current_row

    # ----------------------------------------------------------------
    # 保存
    # ----------------------------------------------------------------

    def prune_unused_optional_sheets(self):
        """未使用の空別紙シートを削除する"""
        appendices = self.config.get("appendices") or self.config.get("supplements") or []
        if not appendices:
            for sheet_name in list(self.wb.sheetnames):
                if sheet_name.startswith("別紙-"):
                    self.wb.remove(self.wb[sheet_name])
            return

        for sheet_name in list(self.wb.sheetnames):
            if not sheet_name.startswith("別紙-"):
                continue
            ws = self.wb[sheet_name]
            has_value = any(
                cell.value not in (None, "")
                for row in ws.iter_rows()
                for cell in row
            )
            if not has_value:
                self.wb.remove(ws)

    def save(self, output_path):
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        self.wb.save(str(out))
        print(f"[ok] Excel ファイルが正常に保存されました: {out}")

    def generate(self, output_path):
        """全シートを生成してファイルを保存する"""
        self.fill_cover()
        self.fill_overview()
        self.fill_revision_history()
        self.rename_layout_sheets()
        self.prune_unused_layout_sheets()
        self.generate_screen_layouts()
        self.generate_processing()
        self.prune_unused_optional_sheets()
        self.save(output_path)
        return str(output_path)


# ============================================================================
# エントリーポイント
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="テンプレートベースのWeb UI設計書ジェネレーター"
    )
    parser.add_argument("config", help="設定JSONファイルのパス")
    parser.add_argument("-o", "--output", default="output.xlsx",
                        help="出力ファイルパス (デフォルト: output.xlsx)")
    parser.add_argument("-t", "--template", default=None,
                        help="テンプレートファイルのパス（省略時は自動検索）")
    parser.add_argument("--emit-compiled-json", default=None,
                        help="正規化した doc contract を JSON 出力するパス")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.exists():
        print(f"エラー: 設定ファイルが見つかりません: {args.config}", file=sys.stderr)
        sys.exit(1)

    with open(config_path, encoding="utf-8") as f:
        raw_config = json.load(f)

    config = compile_doc_contract(raw_config)

    if args.emit_compiled_json:
        compiled_path = Path(args.emit_compiled_json)
        compiled_path.parent.mkdir(parents=True, exist_ok=True)
        compiled_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    gen = TemplateGenerator(config, template_path=args.template)
    gen.generate(args.output)
    print(f"[ok] 完了: {args.output}")


if __name__ == "__main__":
    main()
