from __future__ import annotations

import json
from pathlib import Path

from scripts.api_quality_gate import evaluate_api_quality
from scripts.build_api_config_from_analysis import build_api_config
from scripts.repair_api_run import repair_api_run


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
PROJECT_CONFIG_PATH = PACKAGE_ROOT / "configs" / "project_config.json"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _noisy_gaibu_config_load_analysis() -> dict:
    return {
        "selected_api": {
            "method": "POST",
            "path": "/api/gaibuDataTorikomiSyainKoumoku/config/load",
            "summary": "選択した取込条件を編集画面へ再表示できるように詳細を読み込む",
        },
        "analysis": {
            "request_params": [
                {"name": "action"},
                {"name": "functionId"},
                {"name": "subfunctionId"},
                {"name": "conditionId"},
                {"name": "bankItemList"},
            ],
            "response_params": [
                {"name": "data"},
                {"name": "bankItemList"},
                {"name": "kyuyoPaymentNengetsuList"},
                {"name": "condition"},
                {"name": "startedAt"},
            ],
            "uncertain": [],
        },
    }


def _noisy_gaibu_show_analysis() -> dict:
    return {
        "selected_api": {
            "method": "POST",
            "path": "/api/gaibuDataTorikomiSyainKoumoku/show",
            "summary": "機能別サービスへ初期表示処理を委譲して画面表示に必要なデータを返す",
        },
        "analysis": {
            "request_params": [
                {"name": "functionId"},
                {"name": "page"},
                {"name": "baseDate"},
            ],
            "response_params": [
                {"name": "kinoPermissionMap"},
                {"name": "itemStyleJson"},
                {"name": "filePropertyNarrowRange"},
                {"name": "filePropertyDefaults"},
                {"name": "condition"},
                {"name": "taikeiList"},
                {"name": "startedAt"},
            ],
            "uncertain": [],
        },
    }


def test_quality_gate_uses_profile_aware_policy_for_gaibu_config_load() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = _noisy_gaibu_config_load_analysis()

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

    report = evaluate_api_quality(config, analysis_payload)

    issue_codes = {issue["code"] for issue in report["issues"]}
    assert "analysis_param_missing" not in issue_codes
    assert "analysis_param_extra" not in issue_codes


def test_quality_gate_uses_profile_aware_policy_for_gaibu_show() -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = _noisy_gaibu_show_analysis()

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

    report = evaluate_api_quality(config, analysis_payload)

    issue_codes = {issue["code"] for issue in report["issues"]}
    assert "analysis_param_missing" not in issue_codes
    assert "analysis_param_extra" not in issue_codes


def test_repair_api_run_does_not_reintroduce_generic_analysis_params_for_gaibu_config_load(tmp_path: Path) -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = _noisy_gaibu_config_load_analysis()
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

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "analysis.json").write_text(json.dumps(analysis_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (run_dir / "api_config.json").write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (run_dir / "review_findings.json").write_text(
        json.dumps(
            {
                "findings": [
                    {
                        "source": "api_quality_gate",
                        "severity": "error",
                        "code": "analysis_param_missing",
                        "message": "legacy noisy analyzer finding",
                        "path": "request_params",
                        "repairable": True,
                    }
                ]
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    report = repair_api_run(run_dir)
    repaired_config = json.loads((run_dir / "api_config.json").read_text(encoding="utf-8"))

    request_names = [row.get("param_name") or row.get("item_name") for row in repaired_config["request_params"]]
    response_names = [row.get("param_name") or row.get("item_name") for row in repaired_config["response_params"]]
    response_child_names = [
        row.get("param_name") or row.get("item_name")
        for row in repaired_config["response_params"][0]["children"]
    ]

    assert report["applied_repairs"] == []
    assert request_names == ["functionId", "subfunctionId", "conditionId"]
    assert "action" not in request_names
    assert "bankItemList" not in request_names
    assert response_names == ["data"]
    assert "bankItemList" not in response_child_names
    assert "startedAt" not in response_child_names


def test_repair_api_run_does_not_reintroduce_generic_analysis_params_for_gaibu_show(tmp_path: Path) -> None:
    project_config = _load_json(PROJECT_CONFIG_PATH)
    analysis_payload = _noisy_gaibu_show_analysis()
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

    run_dir = tmp_path / "run_show"
    run_dir.mkdir()
    (run_dir / "analysis.json").write_text(json.dumps(analysis_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (run_dir / "api_config.json").write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (run_dir / "review_findings.json").write_text(
        json.dumps(
            {
                "findings": [
                    {
                        "source": "api_quality_gate",
                        "severity": "error",
                        "code": "analysis_param_missing",
                        "message": "legacy noisy analyzer finding",
                        "path": "response_params",
                        "repairable": True,
                    }
                ]
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    report = repair_api_run(run_dir)
    repaired_config = json.loads((run_dir / "api_config.json").read_text(encoding="utf-8"))

    request_names = [row.get("param_name") or row.get("item_name") for row in repaired_config["request_params"]]
    response_names = [row.get("param_name") or row.get("item_name") for row in repaired_config["response_params"]]
    response_child_names = [
        row.get("param_name") or row.get("item_name")
        for row in repaired_config["response_params"][0]["children"]
    ]

    assert report["applied_repairs"] == []
    assert request_names == ["functionId"]
    assert response_names == ["data"]
    assert "condition" not in response_child_names
    assert "taikeiList" not in response_child_names
    assert "startedAt" not in response_child_names
    assert response_child_names == [
        "kinoPermissionMap",
        "itemStyleJson",
        "filePropertyNarrowRange",
        "filePropertyDefaults",
    ]
