from __future__ import annotations

import sys
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parent


def snapshot_root() -> Path:
    return repo_root() / "web-ui-spec-unpacked-20260327"


def promoted_docapi_cli_path() -> Path:
    return repo_root() / "scripts" / "docapi_cli.py"


def phase1_fixture_root() -> Path:
    return snapshot_root() / "tests" / "fixtures" / "phase1"


def primary_docapi_script() -> Path:
    return repo_root() / "scripts" / "docapi.py"


def primary_docapi_command(subcommand: str | None = None) -> list[str]:
    command = ["python", "scripts/docapi.py"]
    if subcommand:
        command.append(subcommand)
    return command


def ensure_snapshot_on_path() -> Path:
    resolved_snapshot_root = snapshot_root().resolve()
    snapshot_root_str = str(resolved_snapshot_root)
    if snapshot_root_str not in sys.path:
        sys.path.insert(0, snapshot_root_str)
    return resolved_snapshot_root
