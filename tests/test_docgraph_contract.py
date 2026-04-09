from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
COMPILER = REPO_ROOT / "web-ui-spec" / "scripts" / "compile_doc_contract.py"
GENERATOR = REPO_ROOT / "web-ui-spec" / "scripts" / "generate_from_template.py"
VALIDATOR = REPO_ROOT / "web-ui-spec" / "scripts" / "validate_spec.py"


def _build_sparse_standard_config() -> dict:
    return {
        "cover": {
            "company": "テスト会社",
            "project": "DocGraph UI-spec",
            "system": "Socia2026"
        },
        "screens": [
            {
                "name": "社員検索",
                "objects": [
                    {
                        "no": 1,
                        "name": "検索ボタン",
                        "type": "ボタン",
                        "actions": ["押下すると検索を実行する"]
                    }
                ]
            }
        ],
        "processing": {
            "component_name": "社員検索（userSearch）",
            "apis": [
                {
                    "name": "社員検索-初期表示",
                    "action_type": "初期表示",
                    "request_params": [{"name": "tenantId", "description": "ログイン中のテナントID"}],
                    "response_description": "初期表示データを画面へ反映する",
                    "response_params": [{"screen_item": "検索条件", "response_param": "defaultFilters"}]
                },
                {
                    "name": "社員検索-一覧取得",
                    "action_type": "検索実行",
                    "action_number": 1,
                    "request_params": [{"name": "keyword", "description": "検索キーワード"}],
                    "response_description": "検索結果を一覧へ表示する",
                    "response_params": [{"screen_item": "検索結果一覧", "response_param": "users"}]
                }
            ]
        }
    }


def test_compile_doc_contract_enriches_sparse_standard_config(tmp_path: Path) -> None:
    input_path = tmp_path / "raw-config.json"
    output_path = tmp_path / "doc-contract.json"
    input_path.write_text(json.dumps(_build_sparse_standard_config(), ensure_ascii=False, indent=2), encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(COMPILER), str(input_path), "-o", str(output_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(output_path.read_text(encoding="utf-8"))

    assert payload["cover"]["function_name"] == "社員検索（userSearch）"
    assert payload["cover"]["function_id"] == "社員検索_usersearch"
    assert payload["overview"]["description"]
    assert payload["overview"]["flow_description"]
    assert payload["screen_layouts"][0]["output_name"] == "外部-画面レイアウト-社員検索"
    assert payload["screens"][0]["objects"][0]["apis"][0]["name"] == "社員検索-一覧取得"
    assert payload["docgraph"]["summary"]["node_count"] > 0
    assert payload["prompt_context"]["processing_actions"][1]["api_name"] == "社員検索-一覧取得"


def test_generate_from_sparse_standard_config_uses_compiled_contract(tmp_path: Path) -> None:
    input_path = tmp_path / "raw-config.json"
    compiled_path = tmp_path / "compiled-contract.json"
    workbook_path = tmp_path / "compiled-ui-spec.xlsx"
    input_path.write_text(json.dumps(_build_sparse_standard_config(), ensure_ascii=False, indent=2), encoding="utf-8")

    generate = subprocess.run(
        [
            sys.executable,
            str(GENERATOR),
            str(input_path),
            "-o",
            str(workbook_path),
            "--emit-compiled-json",
            str(compiled_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert generate.returncode == 0, generate.stderr
    assert workbook_path.exists()
    assert compiled_path.exists()

    validate = subprocess.run(
        [sys.executable, str(VALIDATOR), str(workbook_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert validate.returncode == 0, validate.stdout
    report = json.loads(validate.stdout)
    assert report["status"] == "pass"
    assert report["stats"]["内部-処理詳細_apis"] == 2
