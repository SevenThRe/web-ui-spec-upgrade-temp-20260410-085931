from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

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
