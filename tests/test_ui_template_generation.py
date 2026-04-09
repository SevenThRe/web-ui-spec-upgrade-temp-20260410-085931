from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
GENERATOR = REPO_ROOT / "web-ui-spec" / "scripts" / "generate_from_template.py"
VALIDATOR = REPO_ROOT / "web-ui-spec" / "scripts" / "validate_spec.py"
SAMPLE_CONFIG = REPO_ROOT / "web-ui-spec" / "samples" / "comprehensive_sample.json"


def test_generate_from_template_populates_layout_sheets(tmp_path: Path) -> None:
    output_path = tmp_path / "ui-spec.xlsx"

    generate = subprocess.run(
        [sys.executable, str(GENERATOR), str(SAMPLE_CONFIG), "-o", str(output_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert generate.returncode == 0, generate.stderr
    assert output_path.exists()
    assert "[ok]" in generate.stdout

    validate = subprocess.run(
        [sys.executable, str(VALIDATOR), str(output_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert validate.returncode == 0, validate.stdout
    report = json.loads(validate.stdout)

    assert report["status"] == "pass"
    assert report["stats"]["外部-画面レイアウト-現職エリア_objects"] > 0
    assert report["stats"]["外部-画面レイアウト-経歴モーダル_objects"] > 0
