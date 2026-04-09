from __future__ import annotations

import json
import warnings
from pathlib import Path

from openpyxl import load_workbook

from scripts.build_api_config_from_analysis import build_api_config
from scripts.export_api_spec import export_api_workbook
from scripts.validate_api_workbook import validate_api_workbook


FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "phase1"
PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def test_validate_api_workbook_reports_required_sheets(tmp_path: Path) -> None:
    analysis_payload = json.loads((FIXTURE_ROOT / "analysis_show.json").read_text(encoding="utf-8"))
    project_config = json.loads((PACKAGE_ROOT / "configs" / "project_config.json").read_text(encoding="utf-8"))
    api_config = build_api_config(analysis_payload, project_config)
    api_config_path = tmp_path / "api_config.json"
    api_config_path.write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    workbook_path = tmp_path / "api_spec.xlsx"
    export_api_workbook(str(api_config_path), output_path=str(workbook_path))

    report = validate_api_workbook(
        workbook_path,
        api_config=api_config,
        analysis_payload=analysis_payload,
    )

    assert report["status"] in {"pass", "review"}
    assert "表紙" in report["sheet_names"]
    assert "処理詳細" in report["sheet_names"]


def test_aplaprlist_show_workbook_regression_guards(tmp_path: Path) -> None:
    analysis_payload = json.loads((FIXTURE_ROOT / "analysis_show.json").read_text(encoding="utf-8"))
    project_config = json.loads((PACKAGE_ROOT / "configs" / "project_config.json").read_text(encoding="utf-8"))
    api_config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-08",
                "update_date": "2026-04-08",
            }
        },
    )
    api_config_path = tmp_path / "aplAprList_show_api_config.json"
    api_config_path.write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    workbook_path = tmp_path / "aplAprList_show.xlsx"

    export_api_workbook(str(api_config_path), output_path=str(workbook_path))

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        wb = load_workbook(workbook_path)

    expected_cells = {
        "表紙!C8": "api/aplAprList/show",
        "APIシーケンス&DFD!C9": "aplAprList/show",
        "APIシーケンス&DFD!A10": "呼出元画面",
        "APIシーケンス&DFD!C10": "API処理（申請詳細を表示する）",
        "APIシーケンス&DFD!C11": "POST /api/aplAprList/show",
        "APIシーケンス&DFD!C12": "・functionId",
        "APIシーケンス&DFD!C13": "・menuId",
        "APIシーケンス&DFD!C14": "httpレスポンス:200",
        "APIシーケンス&DFD!C15": "・syainApplicationsList",
        "APIシーケンス&DFD!C16": "・status",
        "リクエストAPIパラメーター!A8": "POST",
        "リクエストAPIパラメーター!B8": "api/aplAprList/show",
        "リクエストAPIパラメーター!J8": "申請詳細を表示する",
        "リクエストAPIパラメーター!L8": "2026/04/08",
        "リクエストAPIパラメーター!C12": "functionId",
        "リクエストAPIパラメーター!D12": "functionId",
        "リクエストAPIパラメーター!E12": "リクエストパラメーター（functionId）",
        "リクエストAPIパラメーター!G12": "△",
        "リクエストAPIパラメーター!H12": "String",
        "リクエストAPIパラメーター!C13": "menuId",
        "リクエストAPIパラメーター!D13": "menuId",
        "リクエストAPIパラメーター!E13": "リクエストパラメーター（menuId）",
        "レスポンスAPIパラメーター!A8": "application/json",
        "レスポンスAPIパラメーター!C13": "syainApplicationsList",
        "レスポンスAPIパラメーター!K13": "syainApplicationsList",
        "レスポンスAPIパラメーター!L13": "レスポンス項目（syainApplicationsList）",
        "レスポンスAPIパラメーター!C14": "status",
        "レスポンスAPIパラメーター!K14": "status",
        "レスポンスAPIパラメーター!L14": "レスポンス項目（status）",
    }
    for cell_ref, expected in expected_cells.items():
        sheet_name, coordinate = cell_ref.split("!", 1)
        assert wb[sheet_name][coordinate].value == expected

    request_ws = wb["リクエストAPIパラメーター"]
    assert "B7:I7" in {str(rng) for rng in request_ws.merged_cells.ranges}
    assert "B8:I8" in {str(rng) for rng in request_ws.merged_cells.ranges}
    assert "B9:I9" in {str(rng) for rng in request_ws.merged_cells.ranges}
    assert "A9:R9" not in {str(rng) for rng in request_ws.merged_cells.ranges}
    assert request_ws["A10"].value is None
    assert request_ws["A11"].value == "チケットNo."
    assert request_ws["C11"].value == "パラメータ名"

    response_ws = wb["レスポンスAPIパラメーター"]
    assert "A7:K7" in {str(rng) for rng in response_ws.merged_cells.ranges}
    assert "A8:K8" in {str(rng) for rng in response_ws.merged_cells.ranges}
    assert "A9:K9" in {str(rng) for rng in response_ws.merged_cells.ranges}
    assert "C11:J11" in {str(rng) for rng in response_ws.merged_cells.ranges}
    assert "A6:T6" not in {str(rng) for rng in response_ws.merged_cells.ranges}
    assert response_ws["A10"].value is None
    assert response_ws["A11"].value == "チケットNo."

    wb.close()


def test_gaibudatatorikomi_show_workbook_regression_guards(tmp_path: Path) -> None:
    project_config = json.loads((PACKAGE_ROOT / "configs" / "project_config.json").read_text(encoding="utf-8"))
    analysis_payload = {
        "feature": "/api/gaiBuDataTorikomi/show",
        "request_params": [{"name": "baseDate"}, {"name": "functionId"}, {"name": "page"}],
        "response_params": [{"name": "kinoPermissionMap"}, {"name": "pageSize"}, {"name": "condition"}],
    }
    api_config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-08",
                "update_date": "2026-04-08",
            }
        },
    )
    api_config_path = tmp_path / "gaibudatatorikomi_show_api_config.json"
    api_config_path.write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    workbook_path = tmp_path / "gaibudatatorikomi_show.xlsx"

    export_api_workbook(str(api_config_path), output_path=str(workbook_path))

    wb = load_workbook(workbook_path)
    seq_ws = wb["APIシーケンス&DFD"]
    assert seq_ws["H13"].value == "サブ機能(subfunctions)"
    assert seq_ws["H16"].value == "権限グループ(role_groups)"
    assert seq_ws["H20"].value == "給与抽出(kyuyo_select)"

    detail_ws = wb["処理詳細"]
    assert detail_ws["C9"].alignment.shrink_to_fit is None
    assert detail_ws["C13"].alignment.shrink_to_fit is None
    assert detail_ws["C13"].value == "共通コンテキストを補完する"
    detail_texts = {
        cell.value
        for row in detail_ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value
    }
    assert "体系項目一覧を取得する。" in detail_texts
    assert "taikeiItemList を取得する。" not in detail_texts

    response_ws = wb["レスポンスAPIパラメーター"]
    assert response_ws.row_dimensions[33].height is None
    assert response_ws.row_dimensions[77].height is None
    for cell_ref in ("K77", "L77", "K78", "L78"):
        assert response_ws[cell_ref].border.left.style == "thin"
        assert response_ws[cell_ref].border.right.style == "thin"
    wb.close()


def test_gaibudatatorikomi_syainkoumoku_show_workbook_uses_specialized_structure(tmp_path: Path) -> None:
    project_config = json.loads((PACKAGE_ROOT / "configs" / "project_config.json").read_text(encoding="utf-8"))
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiSyainKoumoku/show",
        "request_params": [{"name": "functionId"}],
        "response_params": [{"name": "kinoPermissionMap"}],
    }
    api_config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-08",
                "update_date": "2026-04-08",
            }
        },
    )
    api_config_path = tmp_path / "gaibudatatorikomi_syainkoumoku_show_api_config.json"
    api_config_path.write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    workbook_path = tmp_path / "gaibudatatorikomi_syainkoumoku_show.xlsx"

    export_api_workbook(str(api_config_path), output_path=str(workbook_path))

    wb = load_workbook(workbook_path)
    request_ws = wb["リクエストAPIパラメーター"]
    assert request_ws["C12"].value == "functionId"
    assert request_ws["D12"].value == "機能ID"
    assert request_ws["E12"].value == "外部データ取込の対象機能IDを指定する。"

    seq_ws = wb["APIシーケンス&DFD"]
    assert seq_ws["A9"].value is None
    assert seq_ws["C9"].value == "gaibuDataTorikomiSyainKoumoku/show"
    assert seq_ws["A10"].value == "外部データ取込(社員項目)画面"
    assert seq_ws["C10"].value == "外部データ取込(社員項目)初期表示取得API"
    assert seq_ws["C11"].value == "show"

    cover_ws = wb["表紙"]
    assert cover_ws["C8"].value == "api/gaibuDataTorikomiSyainKoumoku/show"

    response_ws = wb["レスポンスAPIパラメーター"]
    assert response_ws["C13"].value == "data"
    assert response_ws["D14"].value == "kinoPermissionMap"
    assert response_ws["K14"].value == "　機能権限マップ"
    assert response_ws["D14"].value != "機能権限マップ"

    detail_ws = wb["処理詳細"]
    detail_texts = {
        cell.value
        for row in detail_ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value
    }
    assert "社員基本テンプレートを初期化する。" in detail_texts
    wb.close()


def test_gaibudatatorikomi_syainkoumoku_config_load_workbook_uses_specialized_structure(tmp_path: Path) -> None:
    project_config = json.loads((PACKAGE_ROOT / "configs" / "project_config.json").read_text(encoding="utf-8"))
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiSyainKoumoku/config/load",
        "request_params": [{"name": "functionId"}, {"name": "subfunctionId"}, {"name": "conditionId"}],
        "response_params": [{"name": "data"}],
    }
    api_config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-08",
                "update_date": "2026-04-08",
            }
        },
    )
    api_config_path = tmp_path / "gaibudatatorikomi_syainkoumoku_config_load_api_config.json"
    api_config_path.write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    workbook_path = tmp_path / "gaibudatatorikomi_syainkoumoku_config_load.xlsx"

    export_api_workbook(str(api_config_path), output_path=str(workbook_path))

    wb = load_workbook(workbook_path)
    seq_ws = wb["APIシーケンス&DFD"]
    assert seq_ws["C9"].value == "gaibuDataTorikomiSyainKoumoku/config/load"
    assert seq_ws["A10"].value == "外部データ取込(社員項目)画面"
    assert seq_ws["C10"].value == "外部データ取込(社員項目)条件詳細読込API"
    assert seq_ws["C11"].value == "config/load"
    sequence_db_cells = {
        (row[6].value, row[7].value)
        for row in seq_ws.iter_rows(min_row=11, max_row=25)
        if row[6].value or row[7].value
    }
    assert ("r", "処理条件(processing_conditions)") in sequence_db_cells or ("r", "processing_conditions") in sequence_db_cells

    request_ws = wb["リクエストAPIパラメーター"]
    assert request_ws["C12"].value == "functionId"
    assert request_ws["C13"].value == "subfunctionId"
    assert request_ws["C14"].value == "conditionId"
    assert request_ws["D14"].value == "取込条件ID"

    response_ws = wb["レスポンスAPIパラメーター"]
    assert response_ws["C13"].value == "data"
    assert response_ws["D14"].value == "conditionId"
    assert response_ws["K14"].value == "　取込条件ID"

    detail_ws = wb["処理詳細"]
    detail_texts = {
        cell.value
        for row in detail_ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value
    }
    assert "GaiBuDataTorikomiMapper.selectConditionById を実行する。" in detail_texts
    assert "[SQL]" in detail_texts or "[取得SQL]" in detail_texts
    wb.close()
