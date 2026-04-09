from __future__ import annotations

from argparse import Namespace
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
SCRIPT_ROOT = REPO_ROOT / "skills" / "docapi-batch-runner" / "scripts"
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from docapi_runtime_bridge import repo_root  # noqa: E402
from plan_docapi_batch import build_plan  # noqa: E402


def test_build_plan_uses_repo_root_wrapper_as_execution_surface(tmp_path: Path) -> None:
    args = Namespace(
        back_root=str(tmp_path / "back" / "src" / "main" / "java"),
        front_root=str(tmp_path / "front" / "src"),
        output_dir=str(tmp_path / "output"),
        project_glossary=None,
        engine="heuristic",
        quality_gate="off",
        ai_gate="report",
        provider=None,
        extra_arg=[],
        max_wave_size=3,
        default_pick=None,
    )

    plan = build_plan(
        [{"mode": "api", "value": "/api/aplAprList/show", "label": "/api/aplAprList/show", "serial": False}],
        args,
    )

    assert plan["execution_root"] == str(repo_root().resolve())
    assert plan["targets"][0]["command_parts"][:3] == ["python", "scripts/docapi.py", "generate"]
    assert "scripts/docapi.py generate" in plan["targets"][0]["command"]
