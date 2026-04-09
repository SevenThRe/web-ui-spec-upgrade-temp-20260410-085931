from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook


REPO_ROOT = Path(__file__).resolve().parents[1]
GENERATOR = REPO_ROOT / "web-ui-spec" / "scripts" / "generate_from_template.py"
SAMPLE = REPO_ROOT / "web-ui-spec" / "samples" / "component_itembox_sample.json"


def test_generate_shared_component_workbook(tmp_path: Path) -> None:
    output_path = tmp_path / "component-itembox.xlsx"

    result = subprocess.run(
        [sys.executable, str(GENERATOR), str(SAMPLE), "-o", str(output_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert output_path.exists()

    workbook = load_workbook(output_path)
    assert workbook.sheetnames == [
        "表紙",
        "外部-機能概要",
        "外部-画面レイアウト-項目表示ボックス",
        "内部-処理詳細",
        "改定履歴",
    ]

    overview_ws = workbook["外部-機能概要"]
    assert overview_ws["H46"].value is None

    revision_ws = workbook["改定履歴"]
    assert revision_ws["A8"].value in (None, "")
    assert revision_ws["B8"].value == "全体"
    assert revision_ws["C8"].value == "初版作成"
    assert revision_ws["J8"].value is not None
    assert revision_ws["K8"].value == "${username}"

    ws = workbook["内部-処理詳細"]
    assert ws["B9"].value == "項目表示ボックス（itemBox）"
    assert ws["C10"].value == "パラメータにより、活性・非活性、表示・非表示を制御する"
    assert ws["E14"].value == "groupName"
    assert ws["F46"].value == "operateClick"
    assert any(
        isinstance(ws[f"E{row}"].value, str) and ':repeatDragFlag="repeatDragFlag"' in ws[f"E{row}"].value
        for row in range(67, 87)
    )
    assert ws["D90"].value == "◎項目の背景色"

    placeholder_cells = [
        ws[f"F99"].value,
        ws[f"E113"].value,
    ]
    assert any(
        isinstance(value, str) and value.startswith("[ILLUSTRATION PLACEHOLDER] ")
        for value in placeholder_cells
    )


def test_generate_shared_component_family_workbook_uses_component_id_and_nested_section(tmp_path: Path) -> None:
    config = {
        "cover": {
            "company": "テスト会社",
            "project": "共有コンポーネントUI設計書確認",
            "system": "Socia2026",
            "function_name": "処理結果ポップアップ",
            "function_id": "legacyFunctionId",
            "author": "${username}",
            "create_date": "2026-04-09",
            "update_date": "2026-04-09",
            "update_author": "${username}",
        },
        "overview": {
            "description": "処理結果ポップアップ族コンポーネントの仕様を定義する。",
            "screens": [
                {
                    "name": "処理結果ポップアップ（shoriresultpopup）",
                    "descriptions": ["内部 shoriresulttable を内包する。"],
                }
            ],
            "flow_description": "親コンポーネントから props を受け取り、内部テーブルへ委譲する。",
        },
        "screen_layouts": [
            {
                "template_sheet": "外部-画面レイアウト-現職エリア",
                "output_name": "外部-画面レイアウト-処理結果ポップアップ",
            }
        ],
        "screens": [
            {
                "name": "処理結果ポップアップ",
                "objects": [
                    {
                        "no": 1,
                        "name": "処理結果テーブル",
                        "type": "テーブル",
                        "actions": ["内部 shoriresulttable が表示を担当する"],
                    }
                ],
            }
        ],
        "component_contract": {
            "mode": "shared_component",
            "component_id": "shoriresultpopup.vue",
            "component_name": "処理結果ポップアップ（shoriresultpopup）",
            "summary": "処理結果テーブルを内包するドラッグ可能ポップアップを表示する",
            "props": [
                {"name": "showPopup"},
                {"name": "rows"},
            ],
            "events": [
                {
                    "name": "close",
                    "notes": ["showPopup を false にした時に emit(\"close\") する"],
                }
            ],
            "usage_example": {
                "lines": [
                    {"column": "F", "text": "<shoriresultpopup"},
                    {"column": "G", "text": ":showPopup=\"showResultPopup\""},
                    {"column": "F", "text": "/>"},
                ]
            },
            "nested_components": [
                {
                    "component_name": "処理結果テーブル（shoriresulttable）",
                    "summary": "フィルタ・検索・仮想スクロール・編集・ダウンロード委譲を担当する",
                    "parameter_heading": "委譲パラメーター",
                    "parameter_label": "パラメーター",
                    "parameter_value_label": "内容",
                    "responsibility_heading": "内部責務",
                    "responsibility_label": "処理項目",
                    "responsibility_value_label": "内容",
                    "props": [
                        {"name": "rows", "description": "ポップアップから受け取った行データ"},
                        {"name": "columns", "description": "表示列定義"},
                    ],
                    "responsibilities": [
                        "異常 / 警告 / 正常 / データ のフィルタ状態を保持する",
                        "検索確定時に committedSearchText で絞込する",
                    ],
                    "events": [
                        {
                            "name": "requestRows",
                            "payload_labels": ["includeRowStore"],
                            "notes": ["詳細行が必要な場合に親へ追加取得を依頼する"],
                        }
                    ],
                    "behavior_lines": [
                        "popup から rows / columns / editable / statusLabels を委譲する",
                        "downloadHandle 押下時は filteredRows を親へ返す",
                    ],
                }
            ],
        },
    }

    config_path = tmp_path / "family-config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    output_path = tmp_path / "component-family.xlsx"

    result = subprocess.run(
        [sys.executable, str(GENERATOR), str(config_path), "-o", str(output_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    workbook = load_workbook(output_path)

    layout_ws = workbook["外部-画面レイアウト-処理結果ポップアップ"]
    assert layout_ws["H46"].value == "shoriresultpopup"

    ws = workbook["内部-処理詳細"]
    assert ws["D45"].value == "イベント"
    assert ws["D65"].value == "◆ポップアップ呼出例"
    assert ws["D123"].value == "◆内部コンポーネント構成"
    assert ws["B125"].value == "処理結果テーブル（shoriresulttable）"
    assert ws["C126"].value == "フィルタ・検索・仮想スクロール・編集・ダウンロード委譲を担当する"
    assert ws["D128"].value == "委譲パラメーター"
    assert ws["E129"].value == "パラメーター"
    assert ws["R129"].value == "内容"
    assert ws["F67"].value == "<shoriresultpopup"
    assert ws["G68"].value == ":showPopup=\"showResultPopup\""
    assert ws["E130"].value == "rows"
    assert ws["R130"].value == "ポップアップから受け取った行データ"
    assert ws["D133"].value == "内部責務"
    assert ws["E134"].value == "処理項目"
    assert ws["R135"].value == "異常 / 警告 / 正常 / データ のフィルタ状態を保持する"
    assert ws["D138"].value == "イベント"
    assert ws["F139"].value == "requestRows"
    assert ws["F140"].value == "戻り値1"
    assert ws["D143"].value == "◆親コンポーネントとの連携"
    assert ws["E144"].value == "連携項目"
    assert ws["R144"].value == "内容"
