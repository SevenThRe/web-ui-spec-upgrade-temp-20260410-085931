from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
import re
from typing import Iterable


TIMESTAMPED_RUN_DIR_RE = re.compile(r"^\d{8}-\d{6}_.+")
VERSIONED_SUFFIX_RE = re.compile(r"^(?P<prefix>.+_)(?P<version>\d+)$")

ROOT_TRANSIENT_NAMES = {
    "__pycache__",
    ".pytest_cache",
    "tmp_cfg_home",
    "tmp_cli_home",
    "tmp_cli_runs",
    "tmp_run_summary_out",
    "tmp_run_summary_out2",
}
ROOT_TRANSIENT_GLOBS = (
    "tmp_scan_*",
    "tmp_harness_smoke.xlsx",
)
TRANSIENT_OUTPUT_FILENAMES = {
    "API設計書-load.xlsx",
    "batch-plan-file.json",
    "batch-plan-inline.json",
    "batch-plan-inline.ps1",
    "batch-summary.json",
    "portal-demo-task2.png",
}


@dataclass(frozen=True)
class CleanupCandidate:
    path: str
    kind: str
    reason: str


def _repo_root_from_path(path: Path | None = None) -> Path:
    if path is not None:
        return path.resolve()
    return Path(__file__).resolve().parents[1]


def _iter_root_transient_paths(repo_root: Path) -> Iterable[CleanupCandidate]:
    for name in sorted(ROOT_TRANSIENT_NAMES):
        candidate = repo_root / name
        if candidate.exists():
            yield CleanupCandidate(
                path=str(candidate),
                kind="dir" if candidate.is_dir() else "file",
                reason="root_transient",
            )

    for pattern in ROOT_TRANSIENT_GLOBS:
        for candidate in sorted(repo_root.glob(pattern)):
            if candidate.exists():
                yield CleanupCandidate(
                    path=str(candidate),
                    kind="dir" if candidate.is_dir() else "file",
                    reason=f"root_glob:{pattern}",
                )


def _iter_output_run_dirs(output_root: Path) -> Iterable[CleanupCandidate]:
    if not output_root.exists():
        return
    for candidate in sorted(output_root.iterdir()):
        if candidate.is_dir() and TIMESTAMPED_RUN_DIR_RE.match(candidate.name):
            yield CleanupCandidate(
                path=str(candidate),
                kind="dir",
                reason="output_timestamped_run",
            )


def _iter_pruned_versioned_output_dirs(output_root: Path, *, keep_latest: int) -> Iterable[CleanupCandidate]:
    if keep_latest < 1 or not output_root.exists():
        return

    groups: dict[str, list[tuple[int, Path]]] = {}
    for candidate in output_root.iterdir():
        if not candidate.is_dir():
            continue
        match = VERSIONED_SUFFIX_RE.match(candidate.name)
        if not match:
            continue
        prefix = match.group("prefix")
        version = int(match.group("version"))
        groups.setdefault(prefix, []).append((version, candidate))

    for prefix, items in sorted(groups.items()):
        if len(items) <= keep_latest:
            continue
        items.sort(key=lambda item: (item[0], item[1].stat().st_mtime), reverse=True)
        for _, stale_path in items[keep_latest:]:
            yield CleanupCandidate(
                path=str(stale_path),
                kind="dir",
                reason=f"output_versioned_prune:{prefix}keep={keep_latest}",
            )


def _iter_loose_output_file_candidates(output_root: Path) -> Iterable[CleanupCandidate]:
    if not output_root.exists():
        return

    nested_file_names = {
        path.name
        for path in output_root.rglob("*")
        if path.is_file() and path.parent != output_root
    }

    for candidate in sorted(output_root.iterdir()):
        if not candidate.is_file():
            continue
        if candidate.name in TRANSIENT_OUTPUT_FILENAMES:
            yield CleanupCandidate(
                path=str(candidate),
                kind="file",
                reason="output_loose_transient_file",
            )
            continue
        if candidate.suffix.lower() == ".xlsx" and candidate.name in nested_file_names:
            yield CleanupCandidate(
                path=str(candidate),
                kind="file",
                reason="output_duplicate_root_workbook",
            )


def build_cleanup_plan(
    repo_root: Path | None = None,
    *,
    include_output_runs: bool = True,
    prune_versioned_output_dirs: bool = False,
    prune_loose_output_files: bool = False,
    keep_latest_versioned: int = 1,
) -> dict[str, object]:
    resolved_repo_root = _repo_root_from_path(repo_root)
    output_root = resolved_repo_root / "output"

    candidates: dict[str, CleanupCandidate] = {}

    for candidate in _iter_root_transient_paths(resolved_repo_root):
        candidates[candidate.path] = candidate

    if include_output_runs:
        for candidate in _iter_output_run_dirs(output_root):
            candidates[candidate.path] = candidate

    if prune_versioned_output_dirs:
        for candidate in _iter_pruned_versioned_output_dirs(
            output_root,
            keep_latest=keep_latest_versioned,
        ):
            candidates[candidate.path] = candidate

    if prune_loose_output_files:
        for candidate in _iter_loose_output_file_candidates(output_root):
            candidates[candidate.path] = candidate

    sorted_candidates = sorted(candidates.values(), key=lambda item: (item.reason, item.path))
    return {
        "repo_root": str(resolved_repo_root),
        "output_root": str(output_root),
        "candidate_count": len(sorted_candidates),
        "candidates": [asdict(item) for item in sorted_candidates],
    }


def apply_cleanup_plan(plan: dict[str, object]) -> dict[str, object]:
    deleted: list[dict[str, str]] = []
    missing: list[dict[str, str]] = []
    blocked: list[dict[str, str]] = []

    for candidate in plan.get("candidates", []):
        path = Path(str(candidate["path"]))
        if not path.exists():
            missing.append({"path": str(path), "reason": str(candidate["reason"])})
            continue
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            deleted.append({"path": str(path), "reason": str(candidate["reason"])})
        except PermissionError:
            blocked.append({"path": str(path), "reason": str(candidate["reason"])})

    return {
        "status": "completed" if not blocked else "completed_with_blocked",
        "deleted_count": len(deleted),
        "missing_count": len(missing),
        "blocked_count": len(blocked),
        "deleted": deleted,
        "missing": missing,
        "blocked": blocked,
    }


def _render_text(plan: dict[str, object], apply_report: dict[str, object] | None = None) -> str:
    lines = [
        f"repo_root: {plan['repo_root']}",
        f"output_root: {plan['output_root']}",
        f"candidate_count: {plan['candidate_count']}",
    ]
    for candidate in plan.get("candidates", []):
        lines.append(f"- {candidate['reason']}: {candidate['path']}")

    if apply_report:
        lines.append(f"deleted_count: {apply_report['deleted_count']}")
        lines.append(f"missing_count: {apply_report['missing_count']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plan or apply safe workspace cleanup.")
    parser.add_argument("--repo-root", default=None, help="Repository root. Defaults to this script's repo root.")
    parser.add_argument("--no-output-runs", action="store_true", help="Do not delete timestamped raw run directories under output/.")
    parser.add_argument("--prune-versioned-output-dirs", action="store_true", help="Delete older output directories whose names end with _<number>, keeping the latest version per prefix.")
    parser.add_argument("--prune-loose-output-files", action="store_true", help="Delete known loose output files and duplicate root-published workbooks when canonical copies already exist under structured output directories.")
    parser.add_argument("--keep-latest-versioned", type=int, default=1, help="How many versioned output directories to keep per prefix when pruning is enabled.")
    parser.add_argument("--apply", action="store_true", help="Actually delete the planned candidates.")
    parser.add_argument("--json", action="store_true", help="Render JSON output.")
    args = parser.parse_args(argv)

    plan = build_cleanup_plan(
        Path(args.repo_root).expanduser().resolve() if args.repo_root else None,
        include_output_runs=not args.no_output_runs,
        prune_versioned_output_dirs=args.prune_versioned_output_dirs,
        prune_loose_output_files=args.prune_loose_output_files,
        keep_latest_versioned=args.keep_latest_versioned,
    )
    payload: dict[str, object] = {"plan": plan}
    if args.apply:
        payload["apply"] = apply_cleanup_plan(plan)

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(_render_text(plan, payload.get("apply") if isinstance(payload.get("apply"), dict) else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
