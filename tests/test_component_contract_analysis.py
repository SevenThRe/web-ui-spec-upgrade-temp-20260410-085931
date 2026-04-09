from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ANALYZER = REPO_ROOT / "web-ui-spec" / "scripts" / "analyze_code.py"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "components" / "itembox.vue"
SAMPLE = REPO_ROOT / "web-ui-spec" / "samples" / "component_itembox_sample.json"


def _run_component_analysis(tmp_path: Path) -> dict:
    output_path = tmp_path / "component-analysis.json"
    result = subprocess.run(
        [
            sys.executable,
            str(ANALYZER),
            "--component-file",
            str(FIXTURE),
            "--component-id",
            "itemBox",
            "-o",
            str(output_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert output_path.exists()
    return json.loads(output_path.read_text(encoding="utf-8"))


def test_component_analysis_emits_contract_and_helper_hints(tmp_path: Path) -> None:
    payload = _run_component_analysis(tmp_path)

    contract = payload["component_contract"]
    assert contract["mode"] == "shared_component"
    assert contract["component_id"] == "itemBox"

    prop_names = [prop["name"] for prop in contract["props"]]
    assert "groupName" in prop_names
    assert "widthSettingFlag" in prop_names
    assert "repeatDragFlag" in prop_names
    assert "checkBoxStatus" in prop_names

    event_names = [event["name"] for event in contract["events"]]
    assert event_names == [
        "operateClick",
        "widthSetting",
        "sortOrderClick",
        "checkBoxOnChange",
    ]

    helper_text = json.dumps(payload["layout_hints"], ensure_ascii=False)
    assert "getItemBgType" in helper_text
    assert "widthBoxes" in helper_text
    assert "widthSetting" in helper_text

    drift = payload["drift_candidates"]
    assert any(item["workbook_name"] == "repeatDrag" and item["code_name"] == "repeatDragFlag" for item in drift)
    graphify = payload["graphify"]
    assert graphify["summary"]["node_count"] > 0
    assert graphify["summary"]["by_type"]["component_prop"] >= len(prop_names)
    assert any(edge["type"] == "aliases_prop" for edge in graphify["edges"])


def test_component_sample_locks_shared_component_surface() -> None:
    payload = json.loads(SAMPLE.read_text(encoding="utf-8"))
    component_contract = payload["component_contract"]

    assert component_contract["mode"] == "shared_component"
    assert any(prop["name"] == "repeatDrag" for prop in component_contract["props"])
    assert any(
        item["workbook_name"] == "repeatDrag" and item["code_name"] == "repeatDragFlag"
        for item in component_contract["drift_candidates"]
    )
    usage_lines = component_contract["usage_example"]["lines"]
    assert any(':repeatDragFlag="repeatDragFlag"' in line for line in usage_lines)
