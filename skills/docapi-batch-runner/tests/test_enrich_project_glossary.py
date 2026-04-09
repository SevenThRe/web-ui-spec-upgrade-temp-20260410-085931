from __future__ import annotations

import json
import sys
from pathlib import Path

from openpyxl import Workbook

from docapi_runtime_bridge import ensure_snapshot_on_path


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_ROOT = REPO_ROOT / "skills" / "docapi-batch-runner" / "scripts"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
ensure_snapshot_on_path()
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from enrich_project_glossary import build_enriched_glossary  # noqa: E402


def test_enrich_project_glossary_merges_base_docs_and_workbook_terms(tmp_path: Path) -> None:
    base_glossary_path = tmp_path / "project_glossary.json"
    base_glossary_path.write_text(
        json.dumps(
            {
                "tables": {
                    "role_groups": {
                        "label": "権限グループ",
                        "sources": [
                            {
                                "source_type": "ddl_createtable",
                                "source_ref": "Crt_role_groups.sql",
                                "label": "権限グループ",
                                "confidence": 1.0,
                            }
                        ],
                    }
                },
                "columns": {},
                "fields": {
                    "functionId": {
                        "label": "機能ID",
                        "sources": [
                            {
                                "source_type": "java_field_comment",
                                "source_ref": "SampleModel.java",
                                "label": "機能ID",
                                "confidence": 0.9,
                            }
                        ],
                    }
                },
                "lookup": {"tables": {}, "columns": {}, "fields": {}},
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    doc_path = tmp_path / "terms.md"
    doc_path.write_text(
        "| kind | key | label |\n"
        "| --- | --- | --- |\n"
        "| column | role_groups.groupid | 権限グループID |\n"
        "- field:menuId = メニューID\n",
        encoding="utf-8",
    )

    workbook_path = tmp_path / "api_spec.xlsx"
    wb = Workbook()
    request_ws = wb.active
    request_ws.title = "リクエストAPIパラメーター"
    request_ws["C12"] = "paymentNengetsuList"
    request_ws["D12"] = "支給年月一覧"

    response_ws = wb.create_sheet("レスポンスAPIパラメーター")
    response_ws["C13"] = "syainApplicationsList"
    response_ws["K13"] = "社員申請一覧"

    sequence_ws = wb.create_sheet("APIシーケンス&DFD")
    sequence_ws["H13"] = "権限グループ(role_groups)"
    wb.save(workbook_path)
    wb.close()

    payload = build_enriched_glossary(
        base_glossary_path=base_glossary_path,
        doc_paths=[doc_path],
        workbook_paths=[workbook_path],
    )

    assert payload["tables"]["role_groups"]["label"] == "権限グループ"
    assert payload["columns"]["role_groups.groupid"]["label"] == "権限グループID"
    assert payload["fields"]["functionId"]["label"] == "機能ID"
    assert payload["fields"]["menuId"]["label"] == "メニューID"
    assert payload["fields"]["paymentNengetsuList"]["label"] == "支給年月一覧"
    assert payload["fields"]["syainApplicationsList"]["label"] == "社員申請一覧"
    assert payload["lookup"]["fields"]["paymentnengetsulist"] == "支給年月一覧"
    assert payload["metadata"]["source_families"] == ["base_glossary", "docs", "workbook"]
