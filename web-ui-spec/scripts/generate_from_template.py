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

# マージパターン（E:Q + R:AT の同一行マージ）
MERGE_EQ_RAT = [('E', 'Q'), ('R', 'AT')]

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

        self._strip_images()

    def _strip_images(self):
        """全シートから画像を除去"""
        for sname in self.wb.sheetnames:
            ws = self.wb[sname]
            if hasattr(ws, '_images'):
                ws._images = []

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
        for layout in screen_layouts:
            tpl_name = layout.get("template_sheet", "")
            out_name = layout.get("output_name", "")
            if tpl_name and out_name and tpl_name in self.wb.sheetnames:
                ws = self.wb[tpl_name]
                ws.title = out_name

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

    # ----------------------------------------------------------------
    # 保存
    # ----------------------------------------------------------------

    def save(self, output_path):
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        self.wb.save(str(out))
        print(f"✓ Excel ファイルが正常に保存されました: {out}")

    def generate(self, output_path):
        """全シートを生成してファイルを保存する"""
        self.fill_cover()
        self.fill_overview()
        self.rename_layout_sheets()
        self.generate_processing()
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
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.exists():
        print(f"エラー: 設定ファイルが見つかりません: {args.config}", file=sys.stderr)
        sys.exit(1)

    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)

    gen = TemplateGenerator(config, template_path=args.template)
    gen.generate(args.output)
    print(f"✓ 完了: {args.output}")


if __name__ == "__main__":
    main()
