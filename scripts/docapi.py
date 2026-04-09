from __future__ import annotations

import importlib
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from docapi_runtime_bridge import ensure_snapshot_on_path, promoted_docapi_cli_path, snapshot_root  # noqa: E402


SNAPSHOT_ROOT = snapshot_root()
PROMOTED_DOCAPI_CLI = promoted_docapi_cli_path()


def resolve_docapi_cli_origin() -> Path:
    if PROMOTED_DOCAPI_CLI.exists():
        return PROMOTED_DOCAPI_CLI
    return SNAPSHOT_ROOT / "scripts" / "docapi_cli.py"


def resolve_docapi_cli_module() -> str:
    if PROMOTED_DOCAPI_CLI.exists():
        return "scripts.docapi_cli"

    if not SNAPSHOT_ROOT.exists():
        raise SystemExit(
            "Snapshot runtime is missing: "
            f"{SNAPSHOT_ROOT}\n"
            "Phase 16 expects the reference runtime to stay available until promotion parity is proven."
        )

    ensure_snapshot_on_path()
    return "scripts.docapi_cli"


def main(argv: list[str] | None = None) -> int:
    docapi_cli = importlib.import_module(resolve_docapi_cli_module())
    return int(docapi_cli.main(argv))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
