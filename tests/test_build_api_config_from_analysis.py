from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from scripts.api_config_profiles import (
    CANONICAL_COMMON_API_SPEC_STANDARD,
    resolve_api_fact_adapter,
)
from scripts.build_api_config_from_analysis import build_api_config


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "phase1"
PROJECT_CONFIG_PATH = PACKAGE_ROOT / "configs" / "project_config.json"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_build_api_config_matches_show_fixture() -> None:
    analysis_payload = _load_json(FIXTURE_ROOT / "analysis_show.json")
    project_config = _load_json(PROJECT_CONFIG_PATH)

    config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-07",
                "update_date": "2026-04-07",
            }
        },
    )

    assert config == _load_json(FIXTURE_ROOT / "expected_api_config_show.json")
    assert config["api_info"]["url"] == "/api/aplAprList/show"
    assert config["request_params"][0]["item_name"] == "functionId"
    assert config["response_params"][0]["data_type"] == "Array"


def test_build_api_config_preserves_explicit_to_confirm_text() -> None:
    analysis_payload = _load_json(FIXTURE_ROOT / "analysis_to_confirm.json")
    project_config = _load_json(PROJECT_CONFIG_PATH)

    config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-07",
                "update_date": "2026-04-07",
            }
        },
    )

    assert config == _load_json(FIXTURE_ROOT / "expected_api_config_to_confirm.json")
    assert "to confirm" in config["cover"]["api_name"]
    assert "warning" not in config["api_info"]["description"].lower()


def test_builder_cli_writes_expected_sections(tmp_path: Path) -> None:
    output_path = tmp_path / "api_config.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_api_config_from_analysis.py",
            str(FIXTURE_ROOT / "analysis_show.json"),
            "-p",
            str(PROJECT_CONFIG_PATH),
            "-o",
            str(output_path),
        ],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    config = _load_json(output_path)
    assert {"cover", "api_info", "request_params", "response_params"} <= set(config)
    assert config["api_info"]["method"] == "POST"


def test_build_api_config_uses_project_glossary_labels_for_explicit_profile_params() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "selected_api": {
            "method": "POST",
            "path": "/api/aplAprList/show",
            "summary": "申請詳細を表示する",
        },
        "analysis": {
        "request_params": [{"name": "functionId"}],
        "response_params": [{"name": "taikeiItemList"}],
        },
    }
    project_glossary = {
        "lookup": {
            "fields": {
                "functionId": "機能ID",
                "taikeiItemList": "体系項目一覧",
            }
        }
    }

    config = build_api_config(
        analysis_payload,
        project_config,
        project_glossary=project_glossary,
    )

    assert config["request_params"][0]["item_name"] == "機能ID"
    assert config["response_params"][0]["item_name"] == "体系項目一覧"
    assert config["response_params"][0]["description"] == "レスポンス項目（体系項目一覧）"


def test_build_api_config_rejects_unprofiled_api_without_generic_fallback() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "selected_api": {
            "method": "POST",
            "path": "/api/example/show",
            "summary": "サンプル表示",
        },
        "analysis": {
            "request_params": [{"name": "functionId"}],
            "response_params": [{"name": "data"}],
        },
    }

    try:
        build_api_config(analysis_payload, project_config)
    except ValueError as exc:
        assert "generic fallback は廃止しました" in str(exc)
        assert "共通標準 writer" in str(exc)
        assert "/api/example/show" in str(exc)
    else:
        raise AssertionError("expected ValueError for unsupported explicit profile")


def test_resolve_api_fact_adapter_uses_canonical_common_standard() -> None:
    adapter = resolve_api_fact_adapter("/api/gaibuDataTorikomiSyainKoumoku/show")

    assert adapter.standard == CANONICAL_COMMON_API_SPEC_STANDARD
    assert adapter.name == "gaibuDataTorikomi.show"


def test_build_api_config_specializes_gaibudatatorikomi_show() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "feature": "/api/gaiBuDataTorikomi/show",
        "request_params": [{"name": "baseDate"}, {"name": "functionId"}, {"name": "page"}],
        "response_params": [{"name": "kinoPermissionMap"}, {"name": "pageSize"}, {"name": "condition"}],
    }

    config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-08",
                "update_date": "2026-04-08",
            }
        },
    )

    assert config["cover"]["api_name"] == "外部データ取込画面を表示する"
    assert config["cover"]["feature_name"] == "外部データ取込"
    assert config["cover"]["operation_name"] == "表示"
    assert [param["param_name"] for param in config["request_params"]] == ["functionId"]
    assert config["request_params"][0]["item_name"] == "機能ID"
    assert config["request_params"][0]["required"] == "○"
    assert [param["param_name"] for param in config["response_params"]] == ["data"]
    assert config["response_params"][0]["item_name"] == "レスポンスデータ"
    data = config["response_params"][0]
    assert data["required"] == "○"
    assert data["children"][0]["param_name"] == "kinoPermissionMap"
    assert data["children"][0]["required"] == "○"
    assert data["children"][0]["item_name"] == "機能権限マップ"
    optional_names = {
        child["param_name"]
        for child in data["children"]
        if child["required"] == "△"
    }
    assert optional_names == {
        "taikeiList",
        "taikeiItemList",
        "kyuyoPaymentNengetsuList",
        "rinjiPaymentNengetsuList",
        "syoyoPaymentNengetsuList",
        "condition",
    }
    narrow_range = next(child for child in data["children"] if child["param_name"] == "filePropertyNarrowRange")
    assert [child["param_name"] for child in narrow_range["children"]] == [
        "updateCondition",
        "duplicateOrder",
        "optionMatch",
        "errorCheck",
        "dataEndType",
    ]
    assert [child["param_name"] for child in narrow_range["children"][0]["children"]] == ["TEXT", "EMPTY"]
    defaults = next(child for child in data["children"] if child["param_name"] == "filePropertyDefaults")
    assert defaults["children"][0]["param_name"] == "fileCharset"
    assert defaults["children"][2]["param_name"] == "dataEndType"
    assert defaults["children"][3]["param_name"] == "dataRowEndNumber"
    assert defaults["children"][-1]["param_name"] == "normalUpdate"
    detail = config["processing_detail"]["steps"][0]
    assert detail["title"] == "初期表示リクエストを受信する"
    assert config["processing_detail"]["steps"][1]["title"] == "共通コンテキストを補完する"
    branch_step = config["processing_detail"]["steps"][2]
    assert branch_step["title"] == "functionId 別の初期データを取得する"
    assert [child["title"] for child in branch_step["children"]] == [
        "gaibuDataTorikomiPayment の場合",
        "gaibuDataTorikomiSyugyoKinmu の場合",
        "gaibuDataTorikomiSyainKoumoku の場合",
    ]
    assert branch_step["children"][0]["content"][0] == "体系列表を取得する。"
    assert branch_step["children"][0]["content"][2] == "体系項目一覧を取得する。"
    assert branch_step["children"][0]["content"][4] == "給与支給年月一覧、臨時給与支給年月一覧、賞与支給年月一覧を取得する。"
    assert branch_step["children"][1]["content"][0] == "就業体系列表を取得する。"
    assert branch_step["children"][0]["content"][1]["type"] == "mybatis_sql"


def test_build_api_config_specializes_concrete_gaibudatatorikomi_syainkoumoku_show() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiSyainKoumoku/show",
        "request_params": [{"name": "functionId"}],
        "response_params": [{"name": "kinoPermissionMap"}, {"name": "condition"}],
    }

    config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-08",
                "update_date": "2026-04-08",
            }
        },
    )

    assert config["cover"]["feature_name"] == "外部データ取込(社員項目)"
    assert config["cover"]["api_name"] == "外部データ取込(社員項目)画面を表示する"
    assert config["cover"]["api_id"] == "api/gaibuDataTorikomiSyainKoumoku/show"
    assert config["sequence"]["steps"][0]["communication"] == "show"
    assert len(config["sequence"]["steps"]) == 4
    assert config["sequence"]["steps"][2]["description"] == "社員項目取込向けに社員基本テンプレートを初期化する"

    response_children = config["response_params"][0]["children"]
    assert [child["param_name"] for child in response_children] == [
        "kinoPermissionMap",
        "itemStyleJson",
        "filePropertyNarrowRange",
        "filePropertyDefaults",
    ]

    detail_step = config["processing_detail"]["steps"][2]
    assert detail_step["title"] == "社員項目取込向け初期データを準備する"
    assert detail_step["content"] == ["社員基本テンプレートを初期化する。"]


def test_build_api_config_specializes_concrete_gaibudatatorikomi_syainkoumoku_config_load() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiSyainKoumoku/config/load",
        "request_params": [{"name": "functionId"}, {"name": "subfunctionId"}, {"name": "conditionId"}],
        "response_params": [{"name": "data"}],
    }

    config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-08",
                "update_date": "2026-04-08",
            }
        },
    )

    assert config["cover"]["feature_name"] == "外部データ取込(社員項目)"
    assert config["cover"]["api_name"] == "外部データ取込(社員項目)条件詳細を読み込む"
    assert config["cover"]["api_id"] == "api/gaibuDataTorikomiSyainKoumoku/config/load"
    assert [param["param_name"] for param in config["request_params"]] == [
        "functionId",
        "subfunctionId",
        "conditionId",
    ]
    assert [param["param_name"] for param in config["response_params"]] == ["data"]
    response_children = config["response_params"][0]["children"]
    assert [child["param_name"] for child in response_children[:6]] == [
        "conditionId",
        "kaisyaCd",
        "functionId",
        "subfunctionId",
        "sharingType",
        "title",
    ]
    assert config["sequence"]["client_component"] == "外部データ取込(社員項目)画面"
    assert config["sequence"]["steps"][0]["communication"] == "config/load"
    assert config["sequence"]["steps"][2]["db_accesses"] == [
        {"op": "r", "table": "processing_conditions"},
        {"op": "r", "table": "accounts"},
        {"op": "r", "table": "syain"},
    ]
    detail_steps = config["processing_detail"]["steps"]
    assert detail_steps[2]["title"] == "取込条件詳細を取得する"
    assert detail_steps[2]["content"][1]["type"] == "mybatis_sql"


def test_build_api_config_specializes_concrete_gaibudatatorikomi_syainkoumoku_error_check() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiSyainKoumoku/errorCheck",
        "request_params": [{"name": "functionId"}, {"name": "itemAssignment"}],
        "response_params": [{"name": "data"}],
    }

    config = build_api_config(
        analysis_payload,
        project_config,
        overrides={
            "cover": {
                "create_date": "2026-04-09",
                "update_date": "2026-04-09",
            }
        },
    )

    assert config["cover"]["feature_name"] == "外部データ取込(社員項目)"
    assert config["cover"]["api_name"] == "外部データ取込(社員項目)取込前エラーチェックを実行する"
    assert config["cover"]["api_id"] == "api/gaibuDataTorikomiSyainKoumoku/errorCheck"
    assert config["sequence"]["steps"][0]["communication"] == "errorCheck"
    assert config["sequence"]["steps"][2]["description"] == "社員項目取込の履歴・代表項目・申請条件チェックを実行する"
    assert config["sequence"]["steps"][4]["db_accesses"] == [
        {"op": "w", "table": "process_results"},
        {"op": "w", "table": "process_results_details"},
        {"op": "r", "table": "process_results"},
        {"op": "r", "table": "process_results_details"},
    ]

    assert [param["param_name"] for param in config["request_params"][:4]] == [
        "functionId",
        "subfunctionId",
        "childSubfunctionId",
        "syugyoTaikei",
    ]
    item_assignment = next(param for param in config["request_params"] if param["param_name"] == "itemAssignment")
    assert [child["param_name"] for child in item_assignment["children"]] == [
        "col",
        "colName",
        "key",
        "isKey",
        "targetItemName",
        "dataTypeStoreJson",
    ]
    file_property = next(param for param in config["request_params"] if param["param_name"] == "fileProperty")
    assert file_property["children"][0]["param_name"] == "fileCharset"
    assert file_property["children"][-1]["param_name"] == "normalUpdate"

    response_data = config["response_params"][0]
    assert response_data["param_name"] == "data"
    assert [child["param_name"] for child in response_data["children"][:7]] == [
        "errorCheckProcessId",
        "processId",
        "processStatusClass",
        "downloadable",
        "successCount",
        "warningCount",
        "failCount",
    ]
    row_results = next(child for child in response_data["children"] if child["param_name"] == "rowResults")
    row_store = next(child for child in row_results["children"] if child["param_name"] == "rowStore")
    assert [child["param_name"] for child in row_store["children"]] == ["status", "value", "messagecd"]

    detail_steps = config["processing_detail"]["steps"]
    assert [step["title"] for step in detail_steps] == [
        "エラーチェックリクエストを受信する",
        "検証対象を正規化する",
        "共通バリデーションを実行する",
        "検証結果を後処理する",
        "エラーチェック結果を永続化する",
        "永続化済み結果を返却する",
    ]
    assert detail_steps[4]["content"][1]["type"] == "mybatis_sql"
    assert detail_steps[4]["content"][2]["type"] == "mybatis_sql"


def test_build_api_config_rejects_unknown_gaibudatatorikomi_error_check_without_specialization() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiUnknown/errorCheck",
        "request_params": [{"name": "functionId"}],
        "response_params": [{"name": "data"}],
    }

    try:
        build_api_config(analysis_payload, project_config)
    except ValueError as exc:
        assert "errorCheck API は generic fallback を禁止" in str(exc)
    else:
        raise AssertionError("expected ValueError for unsupported gaibuDataTorikomi errorCheck specialization")


def test_build_api_config_rejects_unknown_gaibudatatorikomi_config_load_without_specialization() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiUnknown/config/load",
        "request_params": [{"name": "functionId"}],
        "response_params": [{"name": "data"}],
    }

    try:
        build_api_config(analysis_payload, project_config)
    except ValueError as exc:
        assert "config/load API は generic fallback を禁止" in str(exc)
    else:
        raise AssertionError("expected ValueError for unsupported gaibuDataTorikomi config/load specialization")


def test_build_api_config_rejects_unknown_gaibudatatorikomi_show_without_specialization() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = {
        "feature": "/api/gaibuDataTorikomiUnknown/show",
        "request_params": [{"name": "functionId"}],
        "response_params": [{"name": "data"}],
    }

    try:
        build_api_config(analysis_payload, project_config)
    except ValueError as exc:
        assert "generic fallback を禁止" in str(exc)
    else:
        raise AssertionError("expected ValueError for unsupported gaibuDataTorikomi show specialization")


def test_build_api_config_uses_product_comment_for_cover_system_when_project_config_is_blank(tmp_path: Path) -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    project_config["project"]["system_name"] = ""

    controller_path = tmp_path / "SampleController.java"
    controller_path.write_text(
        "/**\n"
        " *  システム    : Socia2026\n"
        " *  製品        : 給与\n"
        " *  機能要約    : サンプルコントローラ\n"
        " */\n"
        "public class SampleController {}\n",
        encoding="utf-8",
    )

    analysis_payload = {
        "selected_api": {
            "method": "POST",
            "path": "/api/aplAprList/show",
            "summary": "サンプル表示",
        },
        "analysis": {
            "feature": "/api/example/show",
            "discovered_files": {
                "controllers": [str(controller_path)],
            },
            "request_params": [{"name": "functionId"}],
            "response_params": [{"name": "data"}],
        },
    }

    config = build_api_config(analysis_payload, project_config)

    assert config["cover"]["system"] == "給与"
    assert config["cover"]["api_id"] == "api/aplAprList/show"
