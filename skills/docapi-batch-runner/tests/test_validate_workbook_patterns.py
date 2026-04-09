from __future__ import annotations

import json
import sys
from pathlib import Path

from openpyxl import Workbook

from docapi_runtime_bridge import ensure_snapshot_on_path, phase1_fixture_root, snapshot_root


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_ROOT = REPO_ROOT / "skills" / "docapi-batch-runner" / "scripts"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
SNAPSHOT_ROOT = snapshot_root()
ensure_snapshot_on_path()
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.build_api_config_from_analysis import build_api_config  # noqa: E402
from scripts.export_api_spec import export_api_workbook  # noqa: E402
from validate_workbook_patterns import build_builtin_profiles, validate_workbook_with_patterns  # noqa: E402


FIXTURE_ROOT = phase1_fixture_root()
PROJECT_CONFIG = json.loads((SNAPSHOT_ROOT / "configs" / "project_config.json").read_text(encoding="utf-8"))


def test_validate_workbook_patterns_reports_review_for_custom_profile(tmp_path: Path) -> None:
    analysis_payload = json.loads((FIXTURE_ROOT / "analysis_show.json").read_text(encoding="utf-8"))
    api_config = build_api_config(analysis_payload, PROJECT_CONFIG)
    api_config_path = tmp_path / "api_config.json"
    api_config_path.write_text(json.dumps(api_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    workbook_path = tmp_path / "api_spec.xlsx"
    export_api_workbook(str(api_config_path), output_path=str(workbook_path))

    manifest = {
        "selected_api": {
            "path": "/api/aplAprList/show",
            "summary": "申請詳細を表示する",
        }
    }
    profiles = build_builtin_profiles(
        manifest=manifest,
        api_config=api_config,
        analysis_payload=analysis_payload,
    )
    profiles.append(
        {
            "id": "review_title_wording",
            "label": "Approved family title wording",
            "checks": [
                {
                    "type": "contains",
                    "sheet": "APIシーケンス&DFD",
                    "cell": "C10",
                    "expected": "申請一覧表示API",
                    "severity": "warning",
                    "code": "sequence_title_wording",
                    "message": "Expected approved title wording was not found.",
                }
            ],
        }
    )

    report = validate_workbook_with_patterns(
        workbook_path,
        api_config=api_config,
        analysis_payload=analysis_payload,
        manifest=manifest,
        profile_specs=profiles,
    )

    assert report["baseline_validation"]["status"] in {"pass", "review"}
    assert report["status"] == "review"
    assert any(result["id"] == "review_title_wording" and result["status"] == "review" for result in report["pattern_results"])


def test_validate_workbook_patterns_reports_fail_for_structural_break(tmp_path: Path) -> None:
    workbook_path = tmp_path / "broken.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "表紙"
    ws["A1"] = "broken"
    wb.save(workbook_path)
    wb.close()

    report = validate_workbook_with_patterns(workbook_path, profile_specs=[])

    assert report["baseline_validation"]["status"] == "fail"
    assert report["status"] == "fail"
    assert any(issue["code"] == "missing_sheet" for issue in report["issues"])
