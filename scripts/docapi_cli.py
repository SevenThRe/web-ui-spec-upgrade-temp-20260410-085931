#!/usr/bin/env python3
"""docapi console entrypoint."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import warnings
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence

from scripts.docapi_cli_config import (
    build_cli_config_payload as _build_cli_config_payload,
    normalize_choice as _normalize_choice_impl,
    normalize_cli_config_payload as _normalize_cli_config_payload,
    normalize_optional_path as _normalize_optional_path_impl,
    render_cli_config_summary as _render_cli_config_summary,
)
from scripts.docapi_cli_runs import (
    build_run_summary as _build_run_summary,
    discover_run_directories as _discover_run_directories,
    render_gate_completion_summary as _render_gate_completion_summary,
    render_run_completion_summary as _render_run_completion_summary,
    resolve_run_dir as _resolve_run_dir,
)
from scripts.runtime_support import (
    DEFAULT_TOOL_VERSION,
    collect_health_report,
    resolve_docapi_home,
    render_health_report,
    resolve_config_path,
    resolve_user_config_path,
)


TOOL_NAME = "docapi"
TOOL_VERSION = DEFAULT_TOOL_VERSION
SCAN_ARTIFACT = "scan.json"
ANALYSIS_ARTIFACT = "analysis.json"
API_CONFIG_ARTIFACT = "api_config.json"
QUALITY_ARTIFACT = "quality_report.json"
WORKBOOK_ARTIFACT = "api_spec.xlsx"
EXPORT_ARTIFACT = "export.json"
WORKBOOK_VALIDATION_ARTIFACT = "workbook_validation.json"
REVIEW_ARTIFACT = "review_findings.json"
REPAIR_ARTIFACT = "repair_report.json"
PROJECT_GLOSSARY_ARTIFACT = "project_glossary.json"
MANIFEST_ARTIFACT = "manifest.json"
ACCEPTED_COMPARISON_ARTIFACT = "accepted_comparison.json"
APPROVAL_TRUST_ARTIFACT = "approval_trust.json"
APPROVAL_QUALITY_ARTIFACT = "approval_quality.json"
APPROVAL_GATE_ARTIFACT = "approval_gate.json"
POSTCHECK_TRUST_ARTIFACT = "postcheck_trust.json"
POSTCHECK_QUALITY_ARTIFACT = "postcheck_quality.json"
POSTCHECK_GATE_ARTIFACT = "postcheck_gate.json"
POSTCHECK_SNAPSHOT_ARTIFACT = "postcheck_snapshot.json"
CLI_CONFIG_ARTIFACT = "cli_config.json"

AI_GATE_MODES = {"off", "report", "strict"}
ENGINE_CHOICES = {"heuristic", "gitnexus", "hybrid"}
PROVIDER_CHOICES = {"none", "ollama", "openai"}
DEFAULT_CLI_CONFIG: dict[str, Any] = {
    "back_root": None,
    "front_root": None,
    "output_dir": None,
    "engine": "heuristic",
    "provider": None,
    "quality_gate": "report",
    "ai_gate": "off",
    "project_glossary": None,
}
CLI_CONFIG_FIELDS = tuple(DEFAULT_CLI_CONFIG.keys())
ROOT_DESCRIPTION = """Deterministic API documentation tooling.

Recommended user flow:
  1. docapi init
  2. docapi config
  3. docapi run --api /api/example/show
  4. docapi runs
  5. docapi gate --latest
"""
ROOT_EPILOG = """User-facing commands:
  init      First-run setup wizard and default config bootstrap
  config    View or change saved CLI defaults
  run       Generate a workbook using saved defaults where possible
  runs      List recent run directories and published outputs
  gate      Run approval/postcheck for a run or the latest run
  batch-*   Plan, execute, inspect, and route batched operator workflows
  learning-submit      Submit a local learning proposal JSON file
  learning-list        List stored learning proposals
  learning-validate    Re-run strict validation for a stored proposal
  learning-approve     Record an explicit approval event for a proposal
  learning-promote     Create an immutable writer/gate rule-pack snapshot
  learning-activate    Update active alias metadata for a promoted proposal
  learning-rollback    Restore a prior promoted revision for a family/global target
  learning-list-active Inspect current active rule-pack aliases
  baseline-adopt       Copy an approved accepted workbook into curated family storage
  baseline-list        Inspect curated accepted-baseline families
  feedback-work  Open durable hardening work items from classified feedback
  work-items     Inspect or update queued hardening work items

Advanced commands:
  scan, analyze, draft, generate, review, repair, accepted-compare

Maintenance commands:
  doctor, health, cleanup, self-update, release, glossary
"""
USER_FACING_COMMANDS = {
    "run",
    "gate",
    "runs",
    "init",
    "config",
    "doctor",
    "health",
    "batch-plan",
    "batch-execute",
    "batch-status",
    "batch-route",
    "batch-summary",
    "learning-submit",
    "learning-list",
    "learning-validate",
    "learning-approve",
    "learning-promote",
    "learning-activate",
    "learning-rollback",
    "learning-list-active",
    "baseline-adopt",
    "baseline-list",
    "feedback-work",
    "work-items",
    "cleanup",
}


@dataclass(frozen=True)
class TargetSpec:
    mode: str
    raw_value: str
    resolved_value: str


@dataclass(frozen=True)
class SelectionResult:
    candidate: dict[str, Any]
    selected_index: int


def _batch_skill_scripts_root() -> Path:
    return Path(__file__).resolve().parents[1] / "skills" / "docapi-batch-runner" / "scripts"


def ensure_batch_skill_scripts_on_path() -> None:
    script_root = _batch_skill_scripts_root()
    script_root_str = str(script_root)
    if script_root_str not in sys.path:
        sys.path.insert(0, script_root_str)


def package_to_relative_path(package_name: str) -> Path:
    package_name = package_name.strip().strip(".")
    if not package_name:
        raise ValueError("Package name cannot be empty.")
    normalized = package_name.replace("\\", ".").replace("/", ".")
    segments = [segment for segment in normalized.split(".") if segment]
    if not segments:
        raise ValueError(f"Invalid package value: {package_name}")
    return Path(*segments)


def add_common_target_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--api", help="Explicit API path target (e.g. /api/example/show)")
    parser.add_argument("--package", help="Java package target (e.g. jp.co.fminc.socia.aplAprList)")
    parser.add_argument("--path", help="Explicit file or directory target")
    parser.add_argument("--back-root", help="Backend Java source root")
    parser.add_argument("--front-root", help="Frontend source root")
    parser.add_argument("--output-dir", help="Directory for generated artifacts")
    parser.add_argument("--output-json", help="Explicit path for scan.json output")
    parser.add_argument("--pick", help="Candidate index or comma-separated indexes to select")
    parser.add_argument("--yes", action="store_true", help="Skip confirmation prompts")
    parser.add_argument("--non-interactive", action="store_true", help="Disable interactive prompts")
    parser.add_argument(
        "--engine",
        choices=sorted(ENGINE_CHOICES),
        default=None,
        help="Analysis engine for analyze/generate stages",
    )
    parser.add_argument(
        "--quality-gate",
        choices=["off", "report", "strict"],
        default=None,
        help="Quality gate mode for generated api_config artifacts",
    )
    parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_CHOICES),
        default=None,
        help="Optional provider override. Defaults to provider config value.",
    )
    parser.add_argument(
        "--provider-config",
        default=None,
        help="Path to provider_config.json (defaults to bundled config).",
    )
    parser.add_argument(
        "--ai-gate",
        choices=sorted(AI_GATE_MODES),
        default=None,
        help="Run approval/export/postcheck gate chain automatically during generate.",
    )
    parser.add_argument("--project-glossary", default=None, help="Path to project_glossary.json")
    parser.add_argument("--verbose", action="store_true", help="Print detailed evidence")


def add_run_directory_argument(parser: argparse.ArgumentParser, *, required: bool = True) -> None:
    parser.add_argument("--run-dir", required=required, help="Existing run directory created by docapi generate")


def add_gate_target_arguments(parser: argparse.ArgumentParser) -> None:
    add_run_directory_argument(parser, required=False)
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Use the newest run directory under the configured output directory.",
    )
    parser.add_argument(
        "--output-dir",
        help="Output root to search when --latest or implicit latest selection is used.",
    )


def resolve_target_spec(args: argparse.Namespace) -> TargetSpec:
    provided = [
        ("api", getattr(args, "api", None)),
        ("package", getattr(args, "package", None)),
        ("path", getattr(args, "path", None)),
    ]
    selected = [(mode, value.strip()) for mode, value in provided if value and value.strip()]
    if not selected:
        raise ValueError("One of --api, --package, or --path must be provided.")
    if len(selected) > 1:
        raise ValueError("Only one of --api, --package, or --path may be provided per command.")

    mode, raw_value = selected[0]
    if mode == "package":
        resolved_value = package_to_relative_path(raw_value).as_posix()
    elif mode == "path":
        resolved_value = str(Path(raw_value).expanduser().resolve())
    else:
        resolved_value = raw_value
    return TargetSpec(mode=mode, raw_value=raw_value, resolved_value=resolved_value)


def default_output_json(args: argparse.Namespace) -> Path:
    if getattr(args, "output_json", None):
        return Path(args.output_json).expanduser().resolve()
    if getattr(args, "output_dir", None):
        return Path(args.output_dir).expanduser().resolve() / SCAN_ARTIFACT
    return Path.cwd() / "output" / SCAN_ARTIFACT


def serialize_scan_inputs(args: argparse.Namespace, target: TargetSpec) -> dict[str, Any]:
    return {
        "mode": target.mode,
        "target": target.raw_value,
        "resolved_target": target.resolved_value,
        "pick": getattr(args, "pick", None),
        "yes": bool(getattr(args, "yes", False)),
        "non_interactive": bool(getattr(args, "non_interactive", False)),
        "verbose": bool(getattr(args, "verbose", False)),
        "engine": getattr(args, "engine", "heuristic"),
        "back_root": str(Path(args.back_root).expanduser().resolve()) if getattr(args, "back_root", None) else None,
        "front_root": str(Path(args.front_root).expanduser().resolve()) if getattr(args, "front_root", None) else None,
        "output_dir": str(Path(args.output_dir).expanduser().resolve()) if getattr(args, "output_dir", None) else None,
        "output_json": str(default_output_json(args)),
    }


def print_scan_table(candidates: Sequence[dict[str, Any]], verbose: bool = False) -> None:
    header = f"{'index':>5}  {'method':<6} {'path':<36} {'summary':<28} {'controller':<36} {'confidence':<10}"
    print(header)
    print("-" * len(header))
    for index, candidate in enumerate(candidates, start=1):
        controller = f"{candidate['controller_class']}.{candidate['controller_method']}"
        summary = candidate["summary"].replace("\n", " ")
        print(
            f"{index:>5}  "
            f"{candidate['method']:<6} "
            f"{_truncate(candidate['path'], 36):<36} "
            f"{_truncate(summary, 28):<28} "
            f"{_truncate(controller, 36):<36} "
            f"{candidate['confidence']:<10}"
        )
        if verbose:
            evidence = json.dumps(candidate.get("evidence", {}), ensure_ascii=False, sort_keys=True)
            print(f"         evidence: {evidence}")
            if candidate.get("warnings"):
                print(f"         warnings: {', '.join(candidate['warnings'])}")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + os.linesep, encoding="utf-8")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sanitize_api_id(api_id: str) -> str:
    sanitized = re.sub(r"[^0-9A-Za-z]+", "_", api_id).strip("_").lower()
    return sanitized or "api"


def parse_pick_indexes(pick_value: Optional[str], *, max_index: int) -> list[int]:
    if pick_value is None:
        return []

    indexes: list[int] = []
    seen: set[int] = set()
    for chunk in pick_value.split(","):
        token = chunk.strip()
        if not token:
            continue
        if not token.isdigit():
            raise ValueError(f"Invalid selection value: {token}")
        selected = int(token)
        if selected < 1 or selected > max_index:
            raise ValueError(f"Selection index out of range: {selected}")
        if selected in seen:
            continue
        seen.add(selected)
        indexes.append(selected)

    if not indexes:
        raise ValueError("Selection cannot be empty.")
    return indexes


def confirm_single_api_target(
    *,
    args: argparse.Namespace,
    target: TargetSpec,
    candidate: dict[str, Any],
) -> None:
    if args.yes or target.mode != "api":
        return

    prompt = (
        f"Generate artifacts for {candidate['method']} {candidate['path']} "
        f"from {candidate['controller_class']}.{candidate['controller_method']}? [y/N]: "
    )
    if args.non_interactive:
        raise ValueError("Use --yes to confirm generation when --api resolves to a single candidate.")

    response = input(prompt).strip().lower()
    if response not in {"y", "yes"}:
        raise ValueError("Selection cancelled by user.")


def select_candidates(
    *,
    args: argparse.Namespace,
    target: TargetSpec,
    candidates: Sequence[dict[str, Any]],
) -> list[SelectionResult]:
    max_index = len(candidates)
    explicit_indexes = parse_pick_indexes(args.pick, max_index=max_index) if args.pick else []

    if explicit_indexes:
        indexes = explicit_indexes
    elif args.non_interactive:
        if max_index > 1:
            raise ValueError("Use --pick with --non-interactive when multiple candidates are discovered.")
        indexes = [1]
    elif max_index == 1:
        indexes = [1]
    else:
        print("")
        selection_raw = input("Select candidate index (comma-separated for multiple, default 1): ").strip()
        indexes = parse_pick_indexes(selection_raw or "1", max_index=max_index)

    if max_index == 1 and indexes == [1]:
        confirm_single_api_target(args=args, target=target, candidate=candidates[0])

    return [
        SelectionResult(candidate=candidates[index - 1], selected_index=index)
        for index in indexes
    ]


def resolve_output_root(args: argparse.Namespace) -> Path:
    if getattr(args, "output_dir", None):
        return Path(args.output_dir).expanduser().resolve()
    return (Path.cwd() / "output").resolve()


def infer_project_root(back_root: Path) -> Path:
    path = back_root.resolve()
    if path.name == "java" and path.parent.name == "main" and path.parent.parent.name == "src":
        return path.parent.parent.parent
    for candidate in [path] + list(path.parents):
        if (candidate / "src" / "main" / "java").exists():
            return candidate
    return path


def resolve_analysis_project_root(back_root: Path, front_root: Optional[Path]) -> Path:
    inferred_back_project = infer_project_root(back_root)
    if inferred_back_project:
        return inferred_back_project
    if front_root:
        return front_root.resolve()
    return back_root.resolve()


def candidate_metadata(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": candidate["id"],
        "method": candidate["method"],
        "path": candidate["path"],
        "summary": candidate["summary"],
        "controller_class": candidate["controller_class"],
        "controller_method": candidate["controller_method"],
        "confidence": candidate["confidence"],
    }


def order_selection_candidates(candidates: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    confidence_rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    return sorted(
        candidates,
        key=lambda candidate: (
            confidence_rank.get(candidate.get("confidence", "LOW"), 9),
            candidate["path"],
            candidate["method"],
            candidate["controller_class"],
            candidate["controller_method"],
        ),
    )


def build_run_directory_name(timestamp: str, candidate: dict[str, Any]) -> str:
    file_timestamp = timestamp.replace("-", "").replace(":", "").replace("T", "-").replace("Z", "")
    return f"{file_timestamp}_{sanitize_api_id(candidate['id'])}"


def build_manifest(
    *,
    args: argparse.Namespace,
    target: TargetSpec,
    selection: SelectionResult,
    started_at: str,
    completed_at: str,
    artifacts: dict[str, str],
    warnings: Sequence[dict[str, Any]],
    provider: dict[str, Any] | None = None,
    pipeline: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    payload = {
        "input_mode": target.mode,
        "selected_api": candidate_metadata(selection.candidate),
        "selected_index": selection.selected_index,
        "tool_version": TOOL_VERSION,
        "started_at": started_at,
        "completed_at": completed_at,
        "artifacts": dict(artifacts),
        "warnings": list(warnings),
        "engine": args.engine,
    }
    if provider is not None:
        payload["provider"] = provider
    if pipeline is not None:
        payload["pipeline"] = list(pipeline)
    return payload


def build_analysis_payload(
    *,
    selection: SelectionResult,
    analysis: dict[str, Any],
    generated_at: str,
    project_root: Path,
    back_root: Path,
    front_root: Optional[Path],
    engine: str,
) -> dict[str, Any]:
    return {
        "selected_api": {
            **candidate_metadata(selection.candidate),
            "selected_index": selection.selected_index,
        },
        "generated_at": generated_at,
        "tool_version": TOOL_VERSION,
        "evidence_roots": {
            "project": str(project_root),
            "back_root": str(back_root),
            "front_root": str(front_root) if front_root else None,
            "engine": engine,
        },
        "analysis": analysis,
    }


def resolve_project_config_path() -> Path | None:
    user_candidate = resolve_user_config_path("project_config.json")
    if user_candidate.exists():
        return user_candidate

    candidate = resolve_config_path("project_config.json")
    if candidate.exists():
        return candidate
    return None


def resolve_cli_config_path() -> Path:
    return resolve_user_config_path(CLI_CONFIG_ARTIFACT)


def load_cli_config() -> dict[str, Any]:
    config_path = resolve_cli_config_path()
    if not config_path.exists():
        return dict(DEFAULT_CLI_CONFIG)

    payload = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Invalid CLI config payload: {config_path}")

    config = dict(DEFAULT_CLI_CONFIG)
    config.update(payload)
    return normalize_cli_config_payload(config)


def save_cli_config(payload: dict[str, Any]) -> Path:
    config_path = resolve_cli_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(config_path, normalize_cli_config_payload(payload))
    return config_path


def apply_cli_config_defaults(args: argparse.Namespace) -> argparse.Namespace:
    config = load_cli_config()
    for field in ("back_root", "front_root", "output_dir", "project_glossary", "provider_config"):
        if hasattr(args, field) and getattr(args, field, None) is None and config.get(field):
            setattr(args, field, config.get(field))

    if hasattr(args, "engine") and getattr(args, "engine", None) is None:
        setattr(args, "engine", str(config.get("engine") or DEFAULT_CLI_CONFIG["engine"]))
    if hasattr(args, "quality_gate") and getattr(args, "quality_gate", None) is None:
        setattr(args, "quality_gate", str(config.get("quality_gate") or DEFAULT_CLI_CONFIG["quality_gate"]))
    if hasattr(args, "ai_gate") and getattr(args, "ai_gate", None) is None:
        setattr(args, "ai_gate", str(config.get("ai_gate") or DEFAULT_CLI_CONFIG["ai_gate"]))
    if hasattr(args, "provider") and getattr(args, "provider", None) is None and config.get("provider") is not None:
        setattr(args, "provider", str(config.get("provider")))
    return args


def build_cli_config_payload(overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    return _build_cli_config_payload(DEFAULT_CLI_CONFIG, overrides)


def normalize_cli_config_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return _normalize_cli_config_payload(
        payload,
        default_cli_config=DEFAULT_CLI_CONFIG,
        engine_choices=ENGINE_CHOICES,
        provider_choices=PROVIDER_CHOICES,
        ai_gate_modes=AI_GATE_MODES,
    )


def detect_provider_recommendation() -> dict[str, Any]:
    from scripts.provider_config import load_provider_config

    try:
        provider_config = load_provider_config(None)
    except Exception:
        return {
            "provider": None,
            "reason": "provider_config_unavailable",
            "details": {},
        }

    provider_name = str(provider_config.get("provider") or "none").strip().lower()
    config_source = str(
        provider_config.get("derived_from") or ("file" if provider_config.get("config_path") else "default")
    ).strip()
    details: dict[str, Any] = {
        "config_path": provider_config.get("config_path"),
        "config_source": config_source,
    }

    if provider_name == "openai":
        openai = provider_config.get("openai", {})
        details.update(
            {
                "base_url": openai.get("base_url"),
                "model": openai.get("model"),
            }
        )
        return {
            "provider": "openai",
            "reason": config_source,
            "details": details,
        }
    if provider_name == "ollama":
        ollama = provider_config.get("ollama", {})
        details.update(
            {
                "base_url": ollama.get("base_url"),
                "model": ollama.get("model"),
            }
        )
        return {
            "provider": "ollama",
            "reason": config_source,
            "details": details,
        }
    return {
        "provider": None,
        "reason": config_source,
        "details": details,
    }


def _normalize_optional_path(value: str | None) -> str | None:
    return _normalize_optional_path_impl(value)


def normalize_optional_path(value: str | None) -> str | None:
    return _normalize_optional_path(value)


def load_aliases_config() -> dict[str, Any]:
    alias_path = resolve_user_config_path("aliases.json")
    if not alias_path.exists():
        return {}
    return load_json(alias_path)


def empty_aliases_config() -> dict[str, Any]:
    return {
        "$schema": "aliases",
        "$description": "User-local docapi aliases and integration defaults.",
        "default_alias": "",
        "roots": {
            "front_root": "",
            "back_root": "",
        },
        "gitnexus": {
            "enabled": False,
            "command": "",
            "front_repo": "",
            "back_repo": "",
        },
        "scopes": {},
    }


def load_aliases_config_or_default() -> dict[str, Any]:
    payload = load_aliases_config()
    if not payload:
        return empty_aliases_config()
    normalized = empty_aliases_config()
    normalized.update(payload)
    normalized["roots"] = {**empty_aliases_config()["roots"], **(payload.get("roots") or {})}
    normalized["gitnexus"] = {**empty_aliases_config()["gitnexus"], **(payload.get("gitnexus") or {})}
    normalized["scopes"] = dict(payload.get("scopes") or {})
    return normalized


def write_aliases_config(payload: dict[str, Any]) -> Path:
    alias_path = resolve_user_config_path("aliases.json")
    alias_path.parent.mkdir(parents=True, exist_ok=True)
    alias_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return alias_path


def default_alias_name(alias_payload: dict[str, Any]) -> str | None:
    value = str(alias_payload.get("default_alias") or "").strip()
    return value or None


def find_candidate_roots(start: Path | None = None) -> dict[str, str | None]:
    cursor = (start or Path.cwd()).expanduser().resolve()
    search_roots = [cursor, *cursor.parents]
    back_root: Path | None = None
    front_root: Path | None = None

    for base in search_roots:
        candidates = [base]
        try:
            candidates.extend(child for child in base.iterdir() if child.is_dir())
        except OSError:
            continue
        for candidate in candidates:
            if back_root is None:
                java_root = candidate / "src" / "main" / "java"
                if java_root.exists():
                    back_root = java_root.resolve()
            if front_root is None:
                for relative in (
                    Path("src"),
                    Path("front") / "src",
                    Path("frontend") / "src",
                    Path("web") / "src",
                ):
                    front_candidate = candidate / relative
                    if front_candidate.exists():
                        front_root = front_candidate.resolve()
                        break
            if back_root and front_root:
                return {
                    "back_root": str(back_root),
                    "front_root": str(front_root),
                }

    return {
        "back_root": str(back_root) if back_root else None,
        "front_root": str(front_root) if front_root else None,
    }


def infer_target_mode(raw_target: str) -> str:
    value = raw_target.strip()
    lowered = value.lower()
    if lowered.startswith("/api/") or lowered.startswith("api/"):
        return "api"
    if any(sep in value for sep in ("\\", "/")) or lowered.endswith(".java"):
        return "path"
    return "package"


def _serialize_capability_default(value: Any) -> Any:
    if value is argparse.SUPPRESS:
        return None
    if value is None:
        return None
    if isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return [_serialize_capability_default(item) for item in value]
    return str(value)


def _serialize_capability_argument(action: argparse.Action) -> dict[str, Any] | None:
    if isinstance(action, (argparse._HelpAction, argparse._VersionAction, argparse._SubParsersAction)):
        return None

    help_text = None if action.help in {None, argparse.SUPPRESS} else str(action.help)
    positional = not bool(action.option_strings)
    choices = None
    if action.choices is not None and not isinstance(action.choices, dict):
        choices = [str(choice) for choice in action.choices]

    return {
        "name": str(action.dest),
        "flags": list(action.option_strings),
        "required": bool(action.required),
        "positional": positional,
        "help": help_text,
        "choices": choices,
        "default": _serialize_capability_default(action.default),
        "nargs": None if action.nargs is None else str(action.nargs),
        "metavar": None if action.metavar is None else str(action.metavar),
    }


def _find_subparsers_action(parser: argparse.ArgumentParser) -> argparse._SubParsersAction | None:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action
    return None


def _serialize_command_capability(
    parser: argparse.ArgumentParser,
    *,
    name: str,
    parent_path: Sequence[str],
    help_text: str | None,
    hidden: bool,
) -> dict[str, Any]:
    path = [*parent_path, name]
    subparsers_action = _find_subparsers_action(parser)
    arguments = [
        payload
        for action in parser._actions
        if (payload := _serialize_capability_argument(action)) is not None
    ]
    subcommands: list[dict[str, Any]] = []
    if subparsers_action is not None:
        hidden_by_name = {
            str(choice.dest): choice.help == argparse.SUPPRESS
            for choice in subparsers_action._choices_actions
        }
        help_by_name = {
            str(choice.dest): None if choice.help == argparse.SUPPRESS else str(choice.help)
            for choice in subparsers_action._choices_actions
        }
        for child_name, child_parser in subparsers_action.choices.items():
            subcommands.append(
                _serialize_command_capability(
                    child_parser,
                    name=child_name,
                    parent_path=path,
                    help_text=help_by_name.get(child_name),
                    hidden=hidden_by_name.get(child_name, False),
                )
            )

    return {
        "name": name,
        "path": path,
        "command": " ".join(path),
        "help": help_text,
        "description": parser.description,
        "hidden": hidden,
        "arguments": arguments,
        "subcommands": subcommands,
        "leaf": len(subcommands) == 0,
    }


def build_capability_matrix(*, include_hidden: bool = False) -> dict[str, Any]:
    parser = build_parser()
    subparsers_action = _find_subparsers_action(parser)
    if subparsers_action is None:
        return {
            "tool_name": TOOL_NAME,
            "tool_version": TOOL_VERSION,
            "commands": [],
            "global_options": [],
        }

    global_options = [
        payload
        for action in parser._actions
        if (payload := _serialize_capability_argument(action)) is not None
    ]
    hidden_by_name = {
        str(choice.dest): choice.help == argparse.SUPPRESS
        for choice in subparsers_action._choices_actions
    }
    help_by_name = {
        str(choice.dest): None if choice.help == argparse.SUPPRESS else str(choice.help)
        for choice in subparsers_action._choices_actions
    }

    commands: list[dict[str, Any]] = []
    for name, child_parser in subparsers_action.choices.items():
        hidden = hidden_by_name.get(name, False)
        if hidden and not include_hidden:
            continue
        commands.append(
            _serialize_command_capability(
                child_parser,
                name=name,
                parent_path=[],
                help_text=help_by_name.get(name),
                hidden=hidden,
            )
        )

    return {
        "tool_name": TOOL_NAME,
        "tool_version": TOOL_VERSION,
        "commands": commands,
        "global_options": global_options,
    }


def build_doctor_report() -> dict[str, Any]:
    health_report = collect_health_report()
    docapi_home = Path(health_report["docapi_home"])
    bin_dir = docapi_home / "bin"
    alias_path = resolve_user_config_path("aliases.json")
    alias_payload = load_aliases_config()
    alias_names = sorted((alias_payload.get("scopes") or {}).keys()) if alias_payload else []
    default_alias = default_alias_name(alias_payload) if alias_payload else None
    detected_roots = find_candidate_roots()

    checks: list[dict[str, Any]] = list(health_report["checks"])
    checks.append(
        {
            "name": "aliases",
            "path": str(alias_path),
            "required": False,
            "status": "pass" if alias_path.exists() else "warn",
        }
    )

    suggestions: list[str] = []
    if not alias_path.exists():
        suggestions.append("Create a portal workspace from the UI or write DOCAPI_HOME/aliases.json.")
    if not detected_roots["back_root"]:
        suggestions.append("Set a backend root in cli_config.json or create a portal workspace alias.")

    status = health_report["status"]
    if status == "pass" and any(check["status"] == "warn" for check in checks):
        status = "warn"

    return {
        "status": status,
        "tool_version": health_report["tool_version"],
        "python_executable": health_report["python_executable"],
        "python_version": health_report["python_version"],
        "runtime_root": health_report["runtime_root"],
        "docapi_home": health_report["docapi_home"],
        "bin_dir": str(bin_dir),
        "detected_roots": detected_roots,
        "aliases": alias_names,
        "default_alias": default_alias,
        "checks": checks,
        "suggestions": suggestions,
    }


def _normalize_choice(value: str | None, *, choices: set[str], field_name: str) -> str | None:
    return _normalize_choice_impl(value, choices=choices, field_name=field_name)


def _prompt_with_default(prompt: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    raw = input(f"{prompt}{suffix}: ").strip()
    if not raw:
        return default or ""
    return raw


def _prompt_choice(prompt: str, *, choices: Sequence[str], default: str | None = None) -> str:
    choice_text = "/".join(choices)
    while True:
        value = _prompt_with_default(f"{prompt} ({choice_text})", default)
        normalized = value.strip().lower()
        if normalized in choices:
            return normalized
        print(f"Invalid value: {value}. Expected one of: {', '.join(choices)}")


def _collect_interactive_cli_config(existing: dict[str, Any]) -> dict[str, Any]:
    recommendation = detect_provider_recommendation()
    output_default = existing.get("output_dir") or str((Path.cwd() / "output").resolve())
    provider_default = existing.get("provider") or recommendation.get("provider")

    print("docapi setup wizard")
    print("Leave a field blank to accept the current default.")
    if recommendation.get("provider") == "openai":
        details = recommendation.get("details") or {}
        print(
            "Detected OpenAI-compatible provider: "
            f"{details.get('model') or '(unknown model)'} @ {details.get('base_url') or '(unknown base_url)'} "
            f"[source={recommendation.get('reason')}]"
        )
    elif recommendation.get("provider") == "ollama":
        details = recommendation.get("details") or {}
        print(
            "Detected Ollama provider: "
            f"{details.get('model') or '(unknown model)'} @ {details.get('base_url') or '(unknown base_url)'} "
            f"[source={recommendation.get('reason')}]"
        )
    return build_cli_config_payload(
        {
            "back_root": _normalize_optional_path(_prompt_with_default("Default backend source root", existing.get("back_root"))),
            "front_root": _normalize_optional_path(_prompt_with_default("Default frontend source root", existing.get("front_root"))),
            "output_dir": _normalize_optional_path(_prompt_with_default("Default output directory", output_default)),
            "engine": _prompt_choice(
                "Default analysis engine",
                choices=sorted(ENGINE_CHOICES),
                default=str(existing.get("engine") or DEFAULT_CLI_CONFIG["engine"]),
            ),
            "provider": _normalize_choice(
                _prompt_with_default("Default AI provider (blank keeps no explicit override)", provider_default),
                choices=PROVIDER_CHOICES,
                field_name="provider",
            ),
            "quality_gate": _prompt_choice(
                "Default quality gate mode",
                choices=["off", "report", "strict"],
                default=str(existing.get("quality_gate") or DEFAULT_CLI_CONFIG["quality_gate"]),
            ),
            "ai_gate": _prompt_choice(
                "Default AI gate mode",
                choices=sorted(AI_GATE_MODES),
                default=str(existing.get("ai_gate") or DEFAULT_CLI_CONFIG["ai_gate"]),
            ),
            "project_glossary": _normalize_optional_path(
                _prompt_with_default("Pinned project glossary JSON (blank = auto)", existing.get("project_glossary"))
            ),
        }
    )


def render_cli_config_summary(cli_config: dict[str, Any]) -> str:
    return _render_cli_config_summary(cli_config)


def render_run_completion_summary(summary: dict[str, Any]) -> str:
    return _render_run_completion_summary(summary)


def render_gate_completion_summary(payload: dict[str, Any]) -> str:
    return _render_gate_completion_summary(payload)


def invoke_with_user_output_mode(
    func,
    *args,
    quiet: bool = False,
    **kwargs,
):
    if not quiet:
        return func(*args, **kwargs)

    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    with contextlib.redirect_stdout(stdout_buffer), contextlib.redirect_stderr(stderr_buffer):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            return func(*args, **kwargs)


def render_user_facing_error(args: argparse.Namespace, message: str) -> str | None:
    command = str(getattr(args, "command", "") or "").strip().lower()
    if command not in USER_FACING_COMMANDS:
        return None

    command_label = f"docapi {command}"

    if command == "run":
        if message == "One of --api, --package, or --path must be provided.":
            return (
                f"{command_label} needs one target.\n"
                "Choose exactly one of `--api`, `--path`, or `--package`.\n"
                "Example: `docapi run --api /api/example/show`"
            )
        if message == "Only one of --api, --package, or --path may be provided per command.":
            return (
                f"{command_label} accepts only one target at a time.\n"
                "Use just one of `--api`, `--path`, or `--package`."
            )
        if message == "Use --pick with --non-interactive when multiple candidates are discovered.":
            return (
                "More than one API matched this target.\n"
                "Re-run with `--pick <n>` or use `docapi scan` first to inspect the candidate list."
            )
        if message == "Use --yes to confirm generation when --api resolves to a single candidate.":
            return (
                "This run needs confirmation before generating artifacts.\n"
                "Add `--yes` to skip the confirmation prompt."
            )
        if message.startswith("Unable to infer --back-root from --path."):
            return (
                "docapi could not infer the backend source root from the provided path.\n"
                "Add `--back-root <...\\src\\main\\java>` or save it once with `docapi config --back-root ...`."
            )
        if message == "--back-root is required when using --api or --package.":
            return (
                "This target needs a backend source root.\n"
                "Add `--back-root <...\\src\\main\\java>` or save it once with `docapi config --back-root ...`."
            )
        if message.startswith("Backend root not found:"):
            return (
                "The configured backend source root does not exist.\n"
                f"Details: {message}"
            )
        if message.startswith("Frontend root not found:"):
            return (
                "The configured frontend source root does not exist.\n"
                f"Details: {message}"
            )
        if message.startswith("Target path not found:"):
            return (
                "The selected path does not exist.\n"
                f"Details: {message}"
            )
        if message.startswith("Package path not found under backend root:"):
            return (
                "The selected package could not be found under the backend source root.\n"
                f"Details: {message}"
            )
        if message.startswith("AI gate blocked generation:"):
            return (
                "Generation stopped because strict AI gate checks did not pass.\n"
                f"Details: {message}"
            )
        if "provider failed" in message:
            return (
                "The configured AI provider could not complete this run.\n"
                f"Details: {message}"
            )

    if command == "gate":
        if message.startswith("Run directory not found:"):
            return (
                "The selected run directory does not exist.\n"
                f"Details: {message}"
            )
        if message.startswith("No run directories were found under:"):
            return (
                "No previous runs were found in the selected output directory.\n"
                "Run `docapi run ...` first, or pass `--run-dir <path>` explicitly.\n"
                f"Details: {message}"
            )
        if "provider failed" in message:
            return (
                "The configured AI provider could not complete this gate check.\n"
                f"Details: {message}"
            )

    if command == "config" and message == "Interactive config wizard requires a terminal.":
        return (
            "The config wizard needs an interactive terminal.\n"
            "Run `docapi config --wizard` in a normal shell, or update fields directly with flags such as `--output-dir`."
        )

    return None


def discover_run_directories(output_root: Path) -> list[Path]:
    return _discover_run_directories(output_root, manifest_artifact=MANIFEST_ARTIFACT)


def resolve_run_dir_for_gate(args: argparse.Namespace) -> Path:
    return _resolve_run_dir(
        run_dir_raw=getattr(args, "run_dir", None),
        output_root=resolve_output_root(args),
        manifest_artifact=MANIFEST_ARTIFACT,
    )


def build_run_summary(run_dir: Path) -> dict[str, Any]:
    return _build_run_summary(
        run_dir,
        load_json=load_json,
        manifest_artifact=MANIFEST_ARTIFACT,
        export_artifact=EXPORT_ARTIFACT,
        approval_gate_artifact=APPROVAL_GATE_ARTIFACT,
        postcheck_gate_artifact=POSTCHECK_GATE_ARTIFACT,
        accepted_comparison_artifact=ACCEPTED_COMPARISON_ARTIFACT,
    )


def _upsert_alias_scope(
    *,
    alias_name: str,
    back_root: str | None,
    front_root: str | None,
    label: str | None,
    portal_visible: bool | None,
    set_default: bool,
) -> dict[str, Any]:
    payload = load_aliases_config_or_default()
    scope = dict(payload["scopes"].get(alias_name) or {})
    roots = dict(scope.get("roots") or {})

    if back_root is not None:
        roots["back_root"] = back_root
    if front_root is not None:
        roots["front_root"] = front_root
    scope["roots"] = roots

    if label is not None:
        scope["display_label"] = label
    elif not scope.get("display_label"):
        scope["display_label"] = alias_name

    if portal_visible is not None:
        scope["portal_visible"] = bool(portal_visible)
    elif "portal_visible" not in scope:
        scope["portal_visible"] = True

    payload["scopes"][alias_name] = scope
    if set_default or not payload.get("default_alias"):
        payload["default_alias"] = alias_name

    alias_path = write_aliases_config(payload)
    return {
        "path": str(alias_path),
        "default_alias": payload.get("default_alias") or None,
        "scope": scope,
    }


def run_alias_list_stage(args: argparse.Namespace) -> int:
    payload = load_aliases_config_or_default()
    aliases = payload.get("scopes") or {}
    result = {
        "aliases": sorted(aliases),
        "default_alias": default_alias_name(payload),
        "path": str(resolve_user_config_path("aliases.json")),
    }
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"aliases file: {result['path']}")
    if not result["aliases"]:
        print("aliases: (none)")
        return 0
    print("aliases:")
    for name in result["aliases"]:
        marker = " (default)" if name == result["default_alias"] else ""
        print(f"- {name}{marker}")
    return 0


def run_alias_show_stage(args: argparse.Namespace) -> int:
    payload = load_aliases_config_or_default()
    alias_name = str(args.name).strip()
    scopes = payload.get("scopes") or {}
    if alias_name not in scopes:
        available = ", ".join(sorted(scopes)) if scopes else "(none)"
        raise ValueError(f"Alias not found: {alias_name}\nAvailable aliases: {available}")
    result = {
        "name": alias_name,
        "default": alias_name == default_alias_name(payload),
        "config": scopes[alias_name],
    }
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"name: {result['name']}")
    print(f"default: {'yes' if result['default'] else 'no'}")
    print(json.dumps(result["config"], ensure_ascii=False, indent=2))
    return 0


def run_alias_use_stage(args: argparse.Namespace) -> int:
    payload = load_aliases_config_or_default()
    alias_name = str(args.name).strip()
    scopes = payload.get("scopes") or {}
    if alias_name not in scopes:
        available = ", ".join(sorted(scopes)) if scopes else "(none)"
        raise ValueError(f"Alias not found: {alias_name}\nAvailable aliases: {available}")
    payload["default_alias"] = alias_name
    alias_path = write_aliases_config(payload)
    result = {
        "status": "completed",
        "default_alias": alias_name,
        "path": str(alias_path),
    }
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"default alias: {alias_name}")
        print(f"aliases file: {alias_path}")
    return 0


def run_init_stage(args: argparse.Namespace) -> int:
    source_config = resolve_config_path("project_config.json")
    target_config = resolve_user_config_path("project_config.json")
    target_config.parent.mkdir(parents=True, exist_ok=True)
    cli_config_path = resolve_cli_config_path()
    had_cli_config = cli_config_path.exists()

    existing_cli_config = load_cli_config()
    interactive = not getattr(args, "json", False) and sys.stdin.isatty()
    explicit_back_root = _normalize_optional_path(getattr(args, "back_root", None))
    explicit_front_root = _normalize_optional_path(getattr(args, "front_root", None))
    explicit_output_dir = _normalize_optional_path(getattr(args, "output_dir", None))

    if (not target_config.exists()) or getattr(args, "force", False):
        shutil.copy2(source_config, target_config)

    if interactive:
        cli_config = _collect_interactive_cli_config(existing_cli_config)
    else:
        cli_config = build_cli_config_payload(
            {
                **existing_cli_config,
                "back_root": explicit_back_root or existing_cli_config.get("back_root"),
                "front_root": explicit_front_root or existing_cli_config.get("front_root"),
                "output_dir": explicit_output_dir
                or existing_cli_config.get("output_dir")
                or str((Path.cwd() / "output").resolve()),
            }
        )
    cli_config_path = save_cli_config(cli_config)

    alias_meta: dict[str, Any] | None = None
    alias_name = str(getattr(args, "alias_name", "") or "").strip()
    if alias_name:
        alias_meta = _upsert_alias_scope(
            alias_name=alias_name,
            back_root=explicit_back_root or cli_config.get("back_root"),
            front_root=explicit_front_root or cli_config.get("front_root"),
            label=str(getattr(args, "label", "") or "").strip() or None,
            portal_visible=getattr(args, "portal_visible", None),
            set_default=bool(getattr(args, "set_default", False)),
        )

    payload = {
        "status": "initialized" if getattr(args, "force", False) or not had_cli_config else "exists",
        "project_config_path": str(target_config),
        "source_config_path": str(source_config),
        "cli_config_path": str(cli_config_path),
        "cli_config": cli_config,
    }
    if alias_meta is not None:
        payload["aliases_path"] = alias_meta["path"]
        payload["default_alias"] = alias_meta["default_alias"]
        payload["alias_name"] = alias_name
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"project config: {target_config}")
        print(f"cli config: {cli_config_path}")
        if alias_meta is not None:
            print(f"aliases: {alias_meta['path']}")
        print("")
        print(render_cli_config_summary(cli_config))
    return 0


def run_config_stage(args: argparse.Namespace) -> int:
    config_path = resolve_cli_config_path()
    current = load_cli_config()

    if getattr(args, "reset", False):
        updated = build_cli_config_payload()
    elif getattr(args, "wizard", False):
        if not sys.stdin.isatty():
            raise ValueError("Interactive config wizard requires a terminal.")
        updated = _collect_interactive_cli_config(current)
    else:
        updated = dict(current)

    change_requested = bool(getattr(args, "reset", False) or getattr(args, "wizard", False))

    for field in CLI_CONFIG_FIELDS:
        if not hasattr(args, field):
            continue
        value = getattr(args, field)
        if value is not None:
            updated[field] = value
            change_requested = True

    for field in getattr(args, "unset", []) or []:
        updated[field] = DEFAULT_CLI_CONFIG[field]
        change_requested = True

    if change_requested:
        updated = normalize_cli_config_payload(updated)
        save_cli_config(updated)
    else:
        updated = current

    payload = {
        "config_path": str(config_path),
        "config": updated,
        "changed": change_requested,
    }
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"cli config: {config_path}")
        print("")
        print(render_cli_config_summary(updated))
    return 0


def prepare_scan_and_selections(
    args: argparse.Namespace,
) -> tuple[TargetSpec, dict[str, Any], list[SelectionResult], Path, Path | None, Path]:
    from scripts.extract_api_inventory import build_scan_artifact

    target = resolve_target_spec(args)
    scan_artifact = build_scan_artifact(
        target_mode=target.mode,
        target_value=target.raw_value,
        resolved_target=target.resolved_value,
        back_root=args.back_root,
        front_root=args.front_root,
        output_json=str(default_output_json(args)),
        verbose=args.verbose,
    )
    ordered_candidates = order_selection_candidates(scan_artifact["candidates"])
    print_scan_table(ordered_candidates, verbose=args.verbose)
    if scan_artifact["warnings"]:
        print("")
        print("Warnings:")
        for warning in scan_artifact["warnings"]:
            print(f"- {warning['message']}")

    selections = select_candidates(args=args, target=target, candidates=ordered_candidates)
    back_root = Path(scan_artifact["scan"]["roots"]["back_root"]).resolve()
    front_root_value = scan_artifact["scan"]["roots"].get("front_root")
    front_root = Path(front_root_value).resolve() if front_root_value else None
    project_root = resolve_analysis_project_root(back_root, front_root)
    return target, scan_artifact, selections, back_root, front_root, project_root


def run_analysis_for_selection(
    *,
    args: argparse.Namespace,
    selection: SelectionResult,
    project_root: Path,
    back_root: Path,
    front_root: Path | None,
) -> dict[str, Any]:
    from scripts.analyze_code import run_analysis

    analysis_result = run_analysis(
        project=str(project_root),
        engine=args.engine,
        url=selection.candidate["path"],
        front_root=str(front_root) if front_root else None,
        back_root=str(back_root),
    )
    generated_at = iso_timestamp()
    return build_analysis_payload(
        selection=selection,
        analysis=analysis_result,
        generated_at=generated_at,
        project_root=project_root,
        back_root=back_root,
        front_root=front_root,
        engine=args.engine,
    )


def build_validated_api_config(
    analysis_payload: dict[str, Any],
    *,
    project_glossary_path: str | None = None,
) -> tuple[dict[str, Any], list[str], dict[str, Any]]:
    from scripts.api_config_schema import validate_api_config
    from scripts.api_quality_gate import evaluate_api_quality
    from scripts.build_api_config_from_analysis import build_api_config
    from scripts.project_glossary import load_project_glossary

    project_config_path = resolve_project_config_path()
    project_config = load_json(project_config_path) if project_config_path else {}
    project_glossary = load_project_glossary(project_glossary_path)
    api_config = build_api_config(analysis_payload, project_config, project_glossary=project_glossary)
    errors, warnings = validate_api_config(api_config)
    if errors:
        raise ValueError("Generated api_config.json is invalid: " + "; ".join(errors))
    quality_report = evaluate_api_quality(api_config, analysis_payload)
    return api_config, warnings, quality_report


def resolve_project_glossary_for_run(
    *,
    args: argparse.Namespace,
    run_dir: Path,
    back_root: Path,
    front_root: Path | None,
) -> tuple[str | None, dict[str, Any], dict[str, str]]:
    explicit_glossary = getattr(args, "project_glossary", None)
    if explicit_glossary:
        glossary_path = str(Path(explicit_glossary).expanduser().resolve())
        return (
            glossary_path,
            {"name": "project_glossary", "status": "completed", "source": "explicit", "path": glossary_path},
            {},
        )

    from scripts.extract_project_glossary import build_glossary_payload

    glossary_path = run_dir / PROJECT_GLOSSARY_ARTIFACT
    glossary_payload = build_glossary_payload(back_root=back_root, front_root=front_root)
    write_json(glossary_path, glossary_payload)
    return (
        str(glossary_path),
        {"name": "project_glossary", "status": "completed", "source": "generated"},
        {"project_glossary": PROJECT_GLOSSARY_ARTIFACT},
    )


def resolve_provider_settings(args: argparse.Namespace) -> dict[str, Any]:
    from scripts.provider_config import load_provider_config
    from scripts.providers.openai_provider import resolve_openai_auth

    provider_config = load_provider_config(getattr(args, "provider_config", None))
    cli_provider = getattr(args, "provider", None)
    effective_provider = cli_provider if cli_provider is not None else provider_config.get("provider", "none")
    effective_provider = str(effective_provider).strip().lower()
    if effective_provider not in {"none", "ollama", "openai"}:
        raise ValueError(f"Unsupported provider '{effective_provider}'.")

    settings = {
        "name": effective_provider,
        "config_path": provider_config.get("config_path"),
        "config_source": provider_config.get(
            "derived_from",
            "file" if provider_config.get("config_path") else "default",
        ),
    }
    if effective_provider == "ollama":
        ollama = provider_config.get("ollama", {})
        settings["ollama"] = {
            "base_url": str(ollama.get("base_url", "http://127.0.0.1:11434")),
            "model": str(ollama.get("model", "llama3.1")),
            "timeout_sec": int(ollama.get("timeout_sec", 30)),
        }
    if effective_provider == "openai":
        openai = provider_config.get("openai", {})
        auth = resolve_openai_auth(openai)
        settings["openai"] = {
            "base_url": str(openai.get("base_url", "https://api.openai.com/v1")),
            "model": str(openai.get("model", "gpt-5-codex")),
            "timeout_sec": int(openai.get("timeout_sec", 60)),
            "api_key_env": str(openai.get("api_key_env", "OPENAI_API_KEY")),
            "organization_env": str(openai.get("organization_env", "OPENAI_ORG_ID")),
            "project_env": str(openai.get("project_env", "OPENAI_PROJECT")),
            "auth_source": str(auth.get("auth_source", "missing")),
            "auth_path": auth.get("auth_path"),
        }
    return settings


def _update_manifest_with_gate_artifacts(
    *,
    run_dir: Path,
    stage: str,
    artifacts_to_add: dict[str, str],
    pipeline_entry: dict[str, Any],
) -> None:
    manifest_path = run_dir / MANIFEST_ARTIFACT
    if not manifest_path.exists():
        return
    manifest = load_json(manifest_path)
    manifest_artifacts = manifest.setdefault("artifacts", {})
    manifest_artifacts.update(artifacts_to_add)
    manifest.setdefault("pipeline", []).append(pipeline_entry)
    write_json(manifest_path, manifest)


def enforce_ai_gate_report(report: dict[str, Any], *, mode: str) -> list[str]:
    if mode not in AI_GATE_MODES:
        raise ValueError(f"Unsupported ai gate mode: {mode}")
    if mode == "off":
        return []

    aggregate = report["aggregate"]
    status = str(aggregate.get("status", "pass"))
    messages = [
        f"{judge_name}:{judge_payload['status']}"
        for judge_name, judge_payload in (aggregate.get("judges") or {}).items()
    ]
    if mode == "strict" and status != "pass":
        raise ValueError(f"AI gate blocked generation: stage={aggregate.get('stage')} status={status} ({', '.join(messages)})")
    return messages


def _build_provider_prompt(selection: SelectionResult, analysis_payload: dict[str, Any]) -> str:
    llm_files = analysis_payload.get("analysis", {}).get("llm_context_files", [])
    entries: list[str] = []
    for item in llm_files[:20]:
        path = str(item.get("path", "")).strip()
        item_type = str(item.get("type", "context")).strip()
        priority = item.get("priority")
        short_name = Path(path).name if path else "(unknown)"
        entries.append(f"- [{item_type}] {short_name} (priority={priority})")

    if not entries:
        entries.append("- (no llm_context_files discovered)")

    return (
        "You are reviewing a deterministic API documentation draft.\n"
        "Return concise improvement suggestions only; do not include markdown code fences.\n\n"
        f"API: {selection.candidate['method']} {selection.candidate['path']}\n"
        f"Summary: {selection.candidate['summary']}\n\n"
        "High-priority context files:\n"
        + "\n".join(entries)
    )


def run_provider_stage(
    *,
    run_dir: Path,
    selection: SelectionResult,
    analysis_payload: dict[str, Any],
    provider_settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    from scripts.provider_audit import write_audit_event, write_stage_artifacts
    from scripts.provider_runtime import create_provider

    if provider_settings["name"] == "none":
        return [{"name": "provider", "status": "skipped", "reason": "provider=none"}], None

    prompt = _build_provider_prompt(selection, analysis_payload)
    provider_name = str(provider_settings["name"])
    provider = create_provider(provider_settings)
    stage_name = "draft_enhancement"
    write_audit_event(run_dir, {"event": "provider_start", "provider": provider_name, "stage": stage_name})
    try:
        response = provider.generate_text(prompt)
    except RuntimeError as exc:
        decision = {"applied": False, "reason": "provider_error", "error": str(exc)}
        write_stage_artifacts(
            run_dir,
            stage=stage_name,
            prompt=prompt,
            response={"error": str(exc)},
            decision=decision,
        )
        write_audit_event(run_dir, {"event": "provider_error", "provider": provider_name, "error": str(exc)})
        raise ValueError(f"{provider_name} provider failed: {exc}") from exc

    decision = {
        "applied": False,
        "reason": "Phase 2 keeps deterministic api_config output and records advisory response only.",
    }
    write_stage_artifacts(
        run_dir,
        stage=stage_name,
        prompt=prompt,
        response=response,
        decision=decision,
    )
    write_audit_event(run_dir, {"event": "provider_complete", "provider": provider_name, "stage": stage_name})
    pipeline_steps = [{"name": "provider", "status": "completed", "provider": provider_name}]
    return pipeline_steps, {
        "prompt": f"llm/prompts/{stage_name}.md",
        "response": f"llm/responses/{stage_name}.json",
        "decision": f"llm/decisions/{stage_name}.json",
        "audit": "audit.jsonl",
    }


def run_scan(args: argparse.Namespace) -> int:
    from scripts.extract_api_inventory import build_scan_artifact

    target = resolve_target_spec(args)
    serialize_scan_inputs(args, target)
    artifact = build_scan_artifact(
        target_mode=target.mode,
        target_value=target.raw_value,
        resolved_target=target.resolved_value,
        back_root=args.back_root,
        front_root=args.front_root,
        output_json=str(default_output_json(args)),
        verbose=args.verbose,
    )
    print_scan_table(artifact["candidates"], verbose=args.verbose)
    if artifact["warnings"]:
        print("")
        print("Warnings:")
        for warning in artifact["warnings"]:
            print(f"- {warning['message']}")

    output_path = Path(artifact["output_json"])
    write_json(output_path, artifact["scan"])
    print("")
    print(f"{SCAN_ARTIFACT}: {output_path}")
    return 0


def run_analysis_stage(args: argparse.Namespace) -> int:
    target, scan_artifact, selections, back_root, front_root, project_root = prepare_scan_and_selections(args)
    output_root = resolve_output_root(args)
    output_root.mkdir(parents=True, exist_ok=True)

    command_name = getattr(args, "command_name", "analyze")
    for selection in selections:
        started_at = iso_timestamp()
        run_dir = output_root / build_run_directory_name(started_at, selection.candidate)
        run_dir.mkdir(parents=True, exist_ok=False)

        write_json(run_dir / SCAN_ARTIFACT, scan_artifact["scan"])

        analysis_payload = run_analysis_for_selection(
            args=args,
            selection=selection,
            project_root=project_root,
            back_root=back_root,
            front_root=front_root,
        )
        write_json(run_dir / ANALYSIS_ARTIFACT, analysis_payload)
        completed_at = iso_timestamp()

        manifest_payload = build_manifest(
            args=args,
            target=target,
            selection=selection,
            started_at=started_at,
            completed_at=completed_at,
            artifacts={
                "scan": SCAN_ARTIFACT,
                "analysis": ANALYSIS_ARTIFACT,
            },
            warnings=scan_artifact["warnings"],
        )
        write_json(run_dir / MANIFEST_ARTIFACT, manifest_payload)

        print("")
        print(f"{command_name}: {run_dir}")
        print(f"- {MANIFEST_ARTIFACT}: {run_dir / MANIFEST_ARTIFACT}")
        print(f"- {SCAN_ARTIFACT}: {run_dir / SCAN_ARTIFACT}")
        print(f"- {ANALYSIS_ARTIFACT}: {run_dir / ANALYSIS_ARTIFACT}")
    return 0


def run_draft_stage(args: argparse.Namespace) -> int:
    from scripts.api_quality_gate import enforce_quality_gate
    from scripts.api_gate import evaluate_approval_gate, evaluate_postcheck_gate
    from scripts.export_api_spec import export_api_workbook
    from scripts.generate_api_spec import build_default_output_name
    from scripts.validate_api_workbook import validate_api_workbook

    target, scan_artifact, selections, back_root, front_root, project_root = prepare_scan_and_selections(args)
    output_root = resolve_output_root(args)
    output_root.mkdir(parents=True, exist_ok=True)
    provider_settings = resolve_provider_settings(args)

    command_name = getattr(args, "command_name", "draft")
    export_enabled = command_name in {"generate", "run"}
    quiet_user_output = command_name == "run" and not getattr(args, "verbose", False)
    for selection in selections:
        started_at = iso_timestamp()
        run_dir = output_root / build_run_directory_name(started_at, selection.candidate)
        run_dir.mkdir(parents=True, exist_ok=False)
        pipeline_steps: list[dict[str, Any]] = []

        write_json(run_dir / SCAN_ARTIFACT, scan_artifact["scan"])
        pipeline_steps.append({"name": "scan", "status": "completed"})
        analysis_payload = invoke_with_user_output_mode(
            run_analysis_for_selection,
            args=args,
            selection=selection,
            project_root=project_root,
            back_root=back_root,
            front_root=front_root,
            quiet=quiet_user_output,
        )
        write_json(run_dir / ANALYSIS_ARTIFACT, analysis_payload)
        pipeline_steps.append({"name": "analysis", "status": "completed"})
        project_glossary_path, glossary_step, glossary_artifacts = resolve_project_glossary_for_run(
            args=args,
            run_dir=run_dir,
            back_root=back_root,
            front_root=front_root,
        )
        pipeline_steps.append(glossary_step)

        api_config, validation_warnings, quality_report = build_validated_api_config(
            analysis_payload,
            project_glossary_path=project_glossary_path,
        )
        write_json(run_dir / API_CONFIG_ARTIFACT, api_config)
        write_json(run_dir / QUALITY_ARTIFACT, quality_report)
        quality_warnings = enforce_quality_gate(quality_report, mode=args.quality_gate)
        pipeline_steps.append({"name": "draft", "status": "completed"})
        pipeline_steps.append({"name": "quality_gate", "status": "completed", "mode": args.quality_gate})

        artifacts = {
            "scan": SCAN_ARTIFACT,
            "analysis": ANALYSIS_ARTIFACT,
            "api_config": API_CONFIG_ARTIFACT,
            "quality_report": QUALITY_ARTIFACT,
        }
        artifacts.update(glossary_artifacts)
        export_warnings: list[str] = []
        auto_gate_warnings: list[str] = []

        if export_enabled:
            if args.ai_gate != "off":
                approval_report = evaluate_approval_gate(
                    run_dir,
                    provider_settings=provider_settings,
                    selection_override=candidate_metadata(selection.candidate),
                )
                write_json(run_dir / APPROVAL_TRUST_ARTIFACT, approval_report["trust"])
                write_json(run_dir / APPROVAL_QUALITY_ARTIFACT, approval_report["quality"])
                write_json(run_dir / APPROVAL_GATE_ARTIFACT, approval_report["aggregate"])
                artifacts["approval_trust"] = APPROVAL_TRUST_ARTIFACT
                artifacts["approval_quality"] = APPROVAL_QUALITY_ARTIFACT
                artifacts["approval_gate"] = APPROVAL_GATE_ARTIFACT
                pipeline_steps.append({"name": "approval_gate", "status": approval_report["aggregate"]["status"], "mode": args.ai_gate})
                auto_gate_warnings.extend(
                    f"approval:{message}" for message in enforce_ai_gate_report(approval_report, mode=args.ai_gate)
                )

            provider_steps, provider_artifacts = run_provider_stage(
                run_dir=run_dir,
                selection=selection,
                analysis_payload=analysis_payload,
                provider_settings=provider_settings,
            )
            pipeline_steps.extend(provider_steps)
            if provider_artifacts:
                artifacts.update(
                    {
                        "llm_prompt": provider_artifacts["prompt"],
                        "llm_response": provider_artifacts["response"],
                        "llm_decision": provider_artifacts["decision"],
                        "audit": provider_artifacts["audit"],
                    }
                )

            export_started = iso_timestamp()
            try:
                export_meta = invoke_with_user_output_mode(
                    export_api_workbook,
                    str(run_dir / API_CONFIG_ARTIFACT),
                    output_path=str(run_dir / WORKBOOK_ARTIFACT),
                    quiet=quiet_user_output,
                )
                workbook_validation = invoke_with_user_output_mode(
                    validate_api_workbook,
                    run_dir / WORKBOOK_ARTIFACT,
                    api_config=api_config,
                    analysis_payload=analysis_payload,
                    quiet=quiet_user_output,
                )
                write_json(run_dir / WORKBOOK_VALIDATION_ARTIFACT, workbook_validation)
                published_name = Path(build_default_output_name(api_config)).name
                published_path = output_root / published_name
                shutil.copy2(run_dir / WORKBOOK_ARTIFACT, published_path)
                export_completed = iso_timestamp()
                export_payload = {
                    **export_meta,
                    "published_output_path": str(published_path),
                    "status": "completed",
                    "started_at": export_started,
                    "completed_at": export_completed,
                }
                write_json(run_dir / EXPORT_ARTIFACT, export_payload)
                artifacts["api_spec"] = WORKBOOK_ARTIFACT
                artifacts["export"] = EXPORT_ARTIFACT
                artifacts["workbook_validation"] = WORKBOOK_VALIDATION_ARTIFACT
                artifacts["published_api_spec"] = published_name
                pipeline_steps.append({"name": "export", "status": "completed"})
                pipeline_steps.append({"name": "workbook_validation", "status": workbook_validation["status"]})
                if args.ai_gate != "off":
                    postcheck_report = evaluate_postcheck_gate(
                        run_dir,
                        provider_settings=provider_settings,
                        selection_override=candidate_metadata(selection.candidate),
                    )
                    write_json(run_dir / POSTCHECK_SNAPSHOT_ARTIFACT, postcheck_report["snapshot"])
                    write_json(run_dir / POSTCHECK_TRUST_ARTIFACT, postcheck_report["trust"])
                    write_json(run_dir / POSTCHECK_QUALITY_ARTIFACT, postcheck_report["quality"])
                    write_json(run_dir / POSTCHECK_GATE_ARTIFACT, postcheck_report["aggregate"])
                    artifacts["postcheck_snapshot"] = POSTCHECK_SNAPSHOT_ARTIFACT
                    artifacts["postcheck_trust"] = POSTCHECK_TRUST_ARTIFACT
                    artifacts["postcheck_quality"] = POSTCHECK_QUALITY_ARTIFACT
                    artifacts["postcheck_gate"] = POSTCHECK_GATE_ARTIFACT
                    pipeline_steps.append({"name": "postcheck_gate", "status": postcheck_report["aggregate"]["status"], "mode": args.ai_gate})
                    auto_gate_warnings.extend(
                        f"postcheck:{message}" for message in enforce_ai_gate_report(postcheck_report, mode=args.ai_gate)
                    )
            except Exception as exc:  # keep multi-pick runs alive even if one export fails
                export_completed = iso_timestamp()
                export_error = str(exc)
                export_payload = {
                    "status": "failed",
                    "error": export_error,
                    "started_at": export_started,
                    "completed_at": export_completed,
                }
                write_json(run_dir / EXPORT_ARTIFACT, export_payload)
                artifacts["export"] = EXPORT_ARTIFACT
                pipeline_steps.append({"name": "export", "status": "failed", "error": export_error})
                export_warnings.append(export_error)

        completed_at = iso_timestamp()

        manifest_warnings = list(scan_artifact["warnings"])
        manifest_warnings.extend(
            {
                "code": "api_config_warning",
                "message": warning,
            }
            for warning in validation_warnings
        )
        manifest_warnings.extend(
            {
                "code": "quality_warning",
                "message": warning,
            }
            for warning in quality_warnings
        )
        manifest_warnings.extend(
            {
                "code": "export_warning",
                "message": warning,
            }
            for warning in export_warnings
        )
        manifest_warnings.extend(
            {
                "code": "ai_gate_warning",
                "message": warning,
            }
            for warning in auto_gate_warnings
        )
        manifest_payload = build_manifest(
            args=args,
            target=target,
            selection=selection,
            started_at=started_at,
            completed_at=completed_at,
            artifacts=artifacts,
            warnings=manifest_warnings,
            provider=provider_settings,
            pipeline=pipeline_steps,
        )
        write_json(run_dir / MANIFEST_ARTIFACT, manifest_payload)
        run_summary = build_run_summary(run_dir)

        print("")
        if command_name == "run":
            print(render_run_completion_summary(run_summary))
        else:
            print(f"{command_name}: {run_dir}")
            print(f"- {MANIFEST_ARTIFACT}: {run_dir / MANIFEST_ARTIFACT}")
            print(f"- {SCAN_ARTIFACT}: {run_dir / SCAN_ARTIFACT}")
            print(f"- {ANALYSIS_ARTIFACT}: {run_dir / ANALYSIS_ARTIFACT}")
            print(f"- {API_CONFIG_ARTIFACT}: {run_dir / API_CONFIG_ARTIFACT}")
            print(f"- {QUALITY_ARTIFACT}: {run_dir / QUALITY_ARTIFACT}")
            if export_enabled:
                print(f"- {WORKBOOK_ARTIFACT}: {run_dir / WORKBOOK_ARTIFACT}")
                print(f"- {EXPORT_ARTIFACT}: {run_dir / EXPORT_ARTIFACT}")
                if (run_dir / WORKBOOK_VALIDATION_ARTIFACT).exists():
                    print(f"- {WORKBOOK_VALIDATION_ARTIFACT}: {run_dir / WORKBOOK_VALIDATION_ARTIFACT}")
    return 0


def _manual_baseline_records(baselines: Sequence[str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for value in baselines:
        baseline_path = Path(value).expanduser().resolve()
        records.append(
            {
                "baseline_path": str(baseline_path),
                "resolved_workbook_path": str(baseline_path),
            }
        )
    return records


def resolve_accepted_baseline_inputs(args: argparse.Namespace, run_dir: Path) -> tuple[list[Path], list[dict[str, Any]], str, str | None]:
    explicit_values = list(getattr(args, "accepted_baseline", []) or getattr(args, "baseline", []) or [])
    if explicit_values:
        return (
            [Path(value).expanduser().resolve() for value in explicit_values],
            _manual_baseline_records(explicit_values),
            "explicit_paths",
            getattr(args, "baseline_family", None),
        )

    from scripts.baseline_family_registry import infer_family_id_from_run, resolve_baseline_family_entries

    family_id = getattr(args, "baseline_family", None) or infer_family_id_from_run(run_dir)
    if not family_id:
        return ([], [], "family_registry_missing_family", None)

    resolved = resolve_baseline_family_entries(
        family_id,
        learning_root=resolve_learning_root_arg(args),
    )
    return (
        [Path(entry["resolved_workbook_path"]).expanduser().resolve() for entry in resolved["entries"]],
        resolved["entries"],
        "family_registry",
        family_id,
    )


def execute_accepted_comparison(
    run_dir: Path,
    baselines: Sequence[str] | Sequence[Path],
    *,
    max_findings: int = 50,
    resolution_mode: str = "explicit_paths",
    family_id: str | None = None,
    baseline_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    from scripts.accepted_workbook_compare import build_report, resolve_candidate_workbook

    baseline_paths = [Path(value).expanduser().resolve() for value in baselines]
    candidate_workbook = resolve_candidate_workbook(run_dir, None)
    report = build_report(
        candidate_workbook=candidate_workbook,
        baselines=baseline_paths,
        run_dir=run_dir,
        max_findings=max_findings,
        resolution_mode=resolution_mode,
        family_id=family_id,
        baseline_records=baseline_records,
    )
    report_path = run_dir / ACCEPTED_COMPARISON_ARTIFACT
    write_json(report_path, report)
    _update_manifest_with_gate_artifacts(
        run_dir=run_dir,
        stage="accepted_comparison",
        artifacts_to_add={"accepted_comparison": ACCEPTED_COMPARISON_ARTIFACT},
        pipeline_entry={"name": "accepted_comparison", "status": report["status"]},
    )
    return {
        "report": report,
        "report_path": report_path,
    }


def resolve_learning_root_arg(args: argparse.Namespace) -> Path:
    from scripts.learning_registry import resolve_learning_root

    return resolve_learning_root(getattr(args, "learning_root", None))


def _print_learning_proposals(payload: dict[str, Any]) -> None:
    print(f"learning_root: {payload['learning_root']}")
    print(f"count: {payload['count']}")
    for item in payload.get("items", []):
        print(
            f"- [{item.get('state')}] {item.get('proposal_id')} "
            f"kind={item.get('target_kind')} scope={item.get('scope_key')}"
        )


def _print_learning_active_aliases(payload: dict[str, Any]) -> None:
    print(f"learning_root: {payload['learning_root']}")
    print(f"count: {payload['count']}")
    for item in payload.get("items", []):
        print(
            f"- {item.get('target_kind')} {item.get('scope_key')} "
            f"active={item.get('active_revision')} previous={item.get('previous_revision')}"
        )


def run_learning_submit_stage(args: argparse.Namespace) -> int:
    from scripts.learning_registry import submit_learning_proposal

    payload = submit_learning_proposal(
        Path(args.proposal_path).expanduser().resolve(),
        learning_root=resolve_learning_root_arg(args),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"submitted: {payload['proposal_id']} "
            f"state={payload['state']} scope={payload['scope_key']}"
        )
    return 0


def run_learning_list_stage(args: argparse.Namespace) -> int:
    from scripts.learning_registry import list_learning_proposals

    payload = list_learning_proposals(
        resolve_learning_root_arg(args),
        state_filter=getattr(args, "state", None),
        target_kind=getattr(args, "target_kind", None),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _print_learning_proposals(payload)
    return 0


def run_learning_validate_stage(args: argparse.Namespace) -> int:
    from scripts.learning_registry import validate_learning_proposal

    payload = validate_learning_proposal(
        args.proposal_id,
        learning_root=resolve_learning_root_arg(args),
        validated_by=args.validated_by,
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"validated: {payload['proposal_id']} state={payload['state']}")
    return 0


def run_learning_approve_stage(args: argparse.Namespace) -> int:
    from scripts.learning_registry import approve_learning_proposal

    payload = approve_learning_proposal(
        args.proposal_id,
        learning_root=resolve_learning_root_arg(args),
        approved_by=args.approved_by,
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"approved: {payload['proposal_id']} state={payload['state']}")
    return 0


def run_learning_promote_stage(args: argparse.Namespace) -> int:
    from scripts.learning_promotions import promote_rule_pack

    payload = promote_rule_pack(
        args.proposal_id,
        learning_root=resolve_learning_root_arg(args),
        promoted_by=args.promoted_by,
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"promoted: {payload['proposal_id']} "
            f"revision={payload.get('promoted_revision')} state={payload['state']}"
        )
    return 0


def run_learning_activate_stage(args: argparse.Namespace) -> int:
    from scripts.learning_promotions import activate_rule_pack

    payload = activate_rule_pack(
        args.proposal_id,
        learning_root=resolve_learning_root_arg(args),
        activated_by=args.activated_by,
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"activated: {payload['target_kind']} {payload['scope_key']} "
            f"active={payload['active_revision']}"
        )
    return 0


def run_learning_rollback_stage(args: argparse.Namespace) -> int:
    from scripts.learning_promotions import rollback_rule_pack

    payload = rollback_rule_pack(
        target_kind=args.target_kind,
        family_id=args.family_id,
        learning_root=resolve_learning_root_arg(args),
        activated_by=args.activated_by,
        to_revision=getattr(args, "to_revision", None),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"rolled_back: {payload['target_kind']} {payload['scope_key']} "
            f"active={payload['active_revision']} previous={payload['previous_revision']}"
        )
    return 0


def run_learning_list_active_stage(args: argparse.Namespace) -> int:
    from scripts.learning_registry import list_active_rule_packs

    payload = list_active_rule_packs(
        resolve_learning_root_arg(args),
        target_kind=getattr(args, "target_kind", None),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _print_learning_active_aliases(payload)
    return 0


def run_baseline_adopt_stage(args: argparse.Namespace) -> int:
    from scripts.baseline_family_registry import adopt_baseline_workbook
    from scripts.learning_registry import iso_timestamp

    payload = adopt_baseline_workbook(
        family_id=args.family_id,
        learning_root=resolve_learning_root_arg(args),
        accepted_by=args.accepted_by,
        acceptance_reason=args.reason,
        approved=bool(args.approved),
        run_dir=getattr(args, "run_dir", None),
        workbook=getattr(args, "workbook", None),
        source_artifact_kind=getattr(args, "source_artifact_kind", "accepted_workbook"),
        proposal_id=getattr(args, "proposal_id", None),
        work_item_id=getattr(args, "work_item_id", None),
        accepted_at=iso_timestamp(),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(
            f"baseline_adopted: {payload['baseline_id']} "
            f"family={payload['family_id']} copied={payload['copied_workbook_path']}"
        )
    return 0


def run_baseline_list_stage(args: argparse.Namespace) -> int:
    from scripts.baseline_family_registry import list_baseline_entries

    payload = list_baseline_entries(
        resolve_learning_root_arg(args),
        family_id=getattr(args, "family_id", None),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"learning_root: {payload['learning_root']}")
        print(f"count: {payload['count']}")
        for item in payload.get("items", []):
            print(
                f"- {item.get('family_id')} r{item.get('entry_revision')} "
                f"approved={item.get('approved')} copied={item.get('copied_workbook_path')}"
            )
    return 0


def run_accepted_compare_stage(args: argparse.Namespace) -> int:
    run_dir = resolve_run_dir_for_gate(args)
    baselines, baseline_records, resolution_mode, family_id = resolve_accepted_baseline_inputs(args, run_dir)
    result = execute_accepted_comparison(
        run_dir,
        baselines,
        max_findings=int(getattr(args, "max_findings", 50)),
        resolution_mode=resolution_mode,
        family_id=family_id,
        baseline_records=baseline_records,
    )
    payload = result["report"]
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"{ACCEPTED_COMPARISON_ARTIFACT}: {result['report_path']}")
        print(f"status={payload['status']} mismatches={payload['mismatch_count']}")
    return 0 if payload["status"] != "fail" else 1


def run_batch_plan_stage(args: argparse.Namespace) -> int:
    ensure_batch_skill_scripts_on_path()
    from plan_docapi_batch import build_plan, collect_targets, emit_ps1

    targets = collect_targets(args)
    plan = build_plan(targets, args)

    if getattr(args, "output_json", None):
        output_json = Path(args.output_json).expanduser().resolve()
        write_json(output_json, plan)

    if getattr(args, "output_ps1", None):
        output_ps1 = Path(args.output_ps1).expanduser().resolve()
        output_ps1.parent.mkdir(parents=True, exist_ok=True)
        emit_ps1(plan, output_ps1)

    if getattr(args, "json", False):
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print(f"execution_root: {plan['execution_root']}")
        print(f"targets: {len(plan['targets'])}")
        print(f"waves: {len(plan['waves'])}")
        if getattr(args, "output_json", None):
            print(f"plan_path: {Path(args.output_json).expanduser().resolve()}")
        if getattr(args, "output_ps1", None):
            print(f"ps1_path: {Path(args.output_ps1).expanduser().resolve()}")
    return 0


def run_batch_execute_stage(args: argparse.Namespace) -> int:
    ensure_batch_skill_scripts_on_path()
    from execute_docapi_batch import default_logs_dir, default_state_path, execute_batch, load_json

    plan_path = Path(args.plan_path).expanduser().resolve()
    plan = load_json(plan_path)
    state_path = Path(args.state_path).expanduser().resolve() if getattr(args, "state_path", None) else default_state_path(plan_path, plan)
    logs_dir = Path(args.logs_dir).expanduser().resolve() if getattr(args, "logs_dir", None) else default_logs_dir(state_path)
    captured_stdout = io.StringIO()
    with contextlib.redirect_stdout(captured_stdout):
        returncode = execute_batch(
            plan_path,
            state_path,
            logs_dir,
            resume=bool(getattr(args, "resume", False)),
            stop_on_failure=bool(getattr(args, "stop_on_failure", False)),
        )
    state_payload = load_json(state_path)
    if getattr(args, "json", False):
        print(json.dumps(state_payload, ensure_ascii=False, indent=2))
    else:
        echoed = captured_stdout.getvalue().strip()
        if echoed:
            print(echoed)
        print(f"state_path: {state_path}")
        print(f"logs_dir: {logs_dir}")
        print(f"state_status: {state_payload.get('status')}")
    return returncode


def run_batch_status_stage(args: argparse.Namespace) -> int:
    ensure_batch_skill_scripts_on_path()
    from batch_control_plane import build_control_plane

    plan_path = Path(args.plan_path).expanduser().resolve()
    output_path = Path(args.output_json).expanduser().resolve() if getattr(args, "output_json", None) else None
    control_plane = build_control_plane(
        plan_path,
        execution_state_path=Path(args.execution_state).expanduser().resolve() if getattr(args, "execution_state", None) else None,
        output_root=Path(args.output_root).expanduser().resolve() if getattr(args, "output_root", None) else None,
    )
    if output_path:
        write_json(output_path, control_plane)

    if getattr(args, "json", False):
        print(json.dumps(control_plane, ensure_ascii=False, indent=2))
    else:
        print(f"batch_status: {control_plane['batch_status']}")
        print(f"targets: {len(control_plane.get('targets', []))}")
        if output_path:
            print(f"control_plane_path: {output_path}")
    return 0


def run_batch_route_stage(args: argparse.Namespace) -> int:
    ensure_batch_skill_scripts_on_path()
    from batch_stage_workflow import build_workflow, load_json as load_control_plane_json, stage_owner_map

    control_plane_path = Path(args.control_plane_path).expanduser().resolve()
    control_plane = load_control_plane_json(control_plane_path)
    control_plane["control_plane_path"] = str(control_plane_path)
    owners = stage_owner_map(Path(args.assignments_json).expanduser().resolve() if getattr(args, "assignments_json", None) else None)
    workflow = build_workflow(control_plane, owners=owners)
    output_path = Path(args.output_json).expanduser().resolve() if getattr(args, "output_json", None) else control_plane_path.with_name("batch-stage-workflow.json")
    write_json(output_path, workflow)

    if getattr(args, "json", False):
        print(json.dumps(workflow, ensure_ascii=False, indent=2))
    else:
        print(f"batch_status: {workflow.get('batch_status')}")
        print(f"stage_workflow_path: {output_path}")
        for owner, queue in sorted((workflow.get("owner_queues") or {}).items()):
            print(f"{owner}: {len(queue)} target(s)")
    return 0


def run_batch_summary_stage(args: argparse.Namespace) -> int:
    ensure_batch_skill_scripts_on_path()
    from summarize_docapi_batch import build_summary, merge_execution_state

    output_root = Path(args.output_root).expanduser().resolve()
    summary = build_summary(output_root)
    if getattr(args, "execution_state", None):
        summary = merge_execution_state(summary, Path(args.execution_state).expanduser().resolve())
    if getattr(args, "output_json", None):
        write_json(Path(args.output_json).expanduser().resolve(), summary)

    if getattr(args, "json", False):
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"output_root: {summary['output_root']}")
        print(f"total_runs: {summary['total_runs']}")
        print(f"counts: pass={summary['counts'].get('pass', 0)} review={summary['counts'].get('review', 0)} fail={summary['counts'].get('fail', 0)}")
    return 0


def run_feedback_work_stage(args: argparse.Namespace) -> int:
    from scripts.feedback_work_items import create_work_items

    payload = create_work_items(
        Path(args.input_path).expanduser().resolve(),
        work_items_dir=Path(args.work_items_dir).expanduser().resolve(),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"work_items_dir: {payload['work_items_dir']}")
        print(f"created: {payload['count']}")
        for item in payload.get("items", []):
            print(
                f"- [{item.get('status')}] {item.get('work_item_id')} "
                f"owner={item.get('owner')} action={item.get('recommended_action')}"
            )
    return 0


def run_work_items_stage(args: argparse.Namespace) -> int:
    from scripts.feedback_work_items import list_work_items, update_work_item_status

    work_items_dir = Path(args.work_items_dir).expanduser().resolve()
    if getattr(args, "work_item_id", None) and getattr(args, "set_status", None):
        payload = update_work_item_status(work_items_dir, args.work_item_id, args.set_status)
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"updated: {payload.get('work_item_id')} status={payload.get('status')}")
        return 0

    payload = list_work_items(
        work_items_dir,
        status_filter=getattr(args, "status", None),
        owner_filter=getattr(args, "owner", None),
    )
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"work_items_dir: {payload['work_items_dir']}")
        print(f"count: {payload['count']}")
        for item in payload.get("items", []):
            print(
                f"- [{item.get('status')}] {item.get('work_item_id')} "
                f"owner={item.get('owner')} issue={item.get('issue_type')}"
            )
    return 0


def run_review_stage(args: argparse.Namespace) -> int:
    from scripts.review_api_run import review_api_run

    run_dir = resolve_run_dir_for_gate(args)
    report = review_api_run(run_dir)
    report_path = run_dir / REVIEW_ARTIFACT
    write_json(report_path, report)
    print(f"{REVIEW_ARTIFACT}: {report_path}")
    print(f"status={report['status']} findings={report['summary']['findings']}")
    return 0


def execute_approval_gate(run_dir: Path, provider_settings: dict[str, Any]) -> dict[str, Any]:
    from scripts.api_gate import (
        APPROVAL_GATE_ARTIFACT,
        APPROVAL_QUALITY_ARTIFACT,
        APPROVAL_TRUST_ARTIFACT,
        evaluate_approval_gate,
    )

    report = evaluate_approval_gate(run_dir, provider_settings=provider_settings)

    trust_path = run_dir / APPROVAL_TRUST_ARTIFACT
    quality_path = run_dir / APPROVAL_QUALITY_ARTIFACT
    aggregate_path = run_dir / APPROVAL_GATE_ARTIFACT
    write_json(trust_path, report["trust"])
    write_json(quality_path, report["quality"])
    write_json(aggregate_path, report["aggregate"])
    _update_manifest_with_gate_artifacts(
        run_dir=run_dir,
        stage="approval_gate",
        artifacts_to_add={
            "approval_trust": APPROVAL_TRUST_ARTIFACT,
            "approval_quality": APPROVAL_QUALITY_ARTIFACT,
            "approval_gate": APPROVAL_GATE_ARTIFACT,
        },
        pipeline_entry={"name": "approval_gate", "status": report["aggregate"]["status"]},
    )
    return {
        "report": report,
        "trust_path": trust_path,
        "quality_path": quality_path,
        "aggregate_path": aggregate_path,
    }


def run_approve_stage(args: argparse.Namespace) -> int:
    run_dir = resolve_run_dir_for_gate(args)
    provider_settings = resolve_provider_settings(args)
    result = execute_approval_gate(run_dir, provider_settings)

    report = result["report"]
    print(f"{APPROVAL_TRUST_ARTIFACT}: {result['trust_path']}")
    print(f"{APPROVAL_QUALITY_ARTIFACT}: {result['quality_path']}")
    print(f"{APPROVAL_GATE_ARTIFACT}: {result['aggregate_path']}")
    print(f"status={report['aggregate']['status']} findings={report['aggregate']['summary']['findings']}")
    return 0 if report["aggregate"]["status"] != "fail" else 1


def execute_postcheck_gate(run_dir: Path, provider_settings: dict[str, Any]) -> dict[str, Any]:
    from scripts.api_gate import (
        POSTCHECK_GATE_ARTIFACT,
        POSTCHECK_QUALITY_ARTIFACT,
        POSTCHECK_SNAPSHOT_ARTIFACT,
        POSTCHECK_TRUST_ARTIFACT,
        evaluate_postcheck_gate,
    )

    report = evaluate_postcheck_gate(run_dir, provider_settings=provider_settings)

    snapshot_path = run_dir / POSTCHECK_SNAPSHOT_ARTIFACT
    trust_path = run_dir / POSTCHECK_TRUST_ARTIFACT
    quality_path = run_dir / POSTCHECK_QUALITY_ARTIFACT
    aggregate_path = run_dir / POSTCHECK_GATE_ARTIFACT
    write_json(snapshot_path, report["snapshot"])
    write_json(trust_path, report["trust"])
    write_json(quality_path, report["quality"])
    write_json(aggregate_path, report["aggregate"])
    _update_manifest_with_gate_artifacts(
        run_dir=run_dir,
        stage="postcheck_gate",
        artifacts_to_add={
            "postcheck_snapshot": POSTCHECK_SNAPSHOT_ARTIFACT,
            "postcheck_trust": POSTCHECK_TRUST_ARTIFACT,
            "postcheck_quality": POSTCHECK_QUALITY_ARTIFACT,
            "postcheck_gate": POSTCHECK_GATE_ARTIFACT,
        },
        pipeline_entry={"name": "postcheck_gate", "status": report["aggregate"]["status"]},
    )
    return {
        "report": report,
        "snapshot_path": snapshot_path,
        "trust_path": trust_path,
        "quality_path": quality_path,
        "aggregate_path": aggregate_path,
    }


def run_postcheck_stage(args: argparse.Namespace) -> int:
    run_dir = resolve_run_dir_for_gate(args)
    provider_settings = resolve_provider_settings(args)
    result = execute_postcheck_gate(run_dir, provider_settings)

    report = result["report"]
    print(f"{POSTCHECK_SNAPSHOT_ARTIFACT}: {result['snapshot_path']}")
    print(f"{POSTCHECK_TRUST_ARTIFACT}: {result['trust_path']}")
    print(f"{POSTCHECK_QUALITY_ARTIFACT}: {result['quality_path']}")
    print(f"{POSTCHECK_GATE_ARTIFACT}: {result['aggregate_path']}")
    print(f"status={report['aggregate']['status']} findings={report['aggregate']['summary']['findings']}")
    return 0 if report["aggregate"]["status"] != "fail" else 1


def run_gate_stage(args: argparse.Namespace) -> int:
    run_dir = resolve_run_dir_for_gate(args)
    provider_settings = resolve_provider_settings(args)
    stage = str(args.stage)
    payload: dict[str, Any] = {
        "run_dir": str(run_dir),
        "stage": stage,
    }

    statuses: list[str] = []
    if stage in {"approval", "both"}:
        approval = execute_approval_gate(run_dir, provider_settings)
        payload["approval"] = approval["report"]["aggregate"]
        statuses.append(str(approval["report"]["aggregate"]["status"]))
    if stage in {"postcheck", "both"}:
        postcheck = execute_postcheck_gate(run_dir, provider_settings)
        payload["postcheck"] = postcheck["report"]["aggregate"]
        statuses.append(str(postcheck["report"]["aggregate"]["status"]))

    baselines, baseline_records, resolution_mode, family_id = resolve_accepted_baseline_inputs(args, run_dir)
    if baselines or resolution_mode.startswith("family_registry"):
        accepted = execute_accepted_comparison(
            run_dir,
            baselines,
            max_findings=int(getattr(args, "max_findings", 50)),
            resolution_mode=resolution_mode,
            family_id=family_id,
            baseline_records=baseline_records,
        )
        payload["accepted_comparison"] = accepted["report"]
        if accepted["report"]["status"] in {"fail", "review", "pass"}:
            statuses.append(str(accepted["report"]["status"]))

    payload["status"] = "fail" if "fail" in statuses else ("review" if "review" in statuses else "pass")
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_gate_completion_summary(payload))
    return 0 if payload["status"] != "fail" else 1


def run_runs_stage(args: argparse.Namespace) -> int:
    output_root = resolve_output_root(args)
    summaries = [build_run_summary(path) for path in discover_run_directories(output_root)]
    if getattr(args, "latest", False):
        summaries = summaries[:1]
    status_filter = getattr(args, "status", None)
    if status_filter:
        summaries = [summary for summary in summaries if summary.get("overall_status") == status_filter]
    api_contains = str(getattr(args, "api_contains", "") or "").strip().lower()
    if api_contains:
        summaries = [
            summary
            for summary in summaries
            if api_contains in str(summary.get("api_path") or "").lower()
            or api_contains in str(summary.get("summary") or "").lower()
            or api_contains in str(summary.get("name") or "").lower()
        ]
    provider_filter = getattr(args, "provider", None)
    if provider_filter:
        summaries = [summary for summary in summaries if summary.get("provider") == provider_filter]
    if getattr(args, "limit", None):
        summaries = summaries[: int(args.limit)]

    if getattr(args, "json", False):
        print(json.dumps({"output_dir": str(output_root), "runs": summaries}, ensure_ascii=False, indent=2))
        return 0

    print(f"output_dir: {output_root}")
    if not summaries:
        if status_filter or api_contains or provider_filter or getattr(args, "latest", False):
            print("No matching runs found.")
        else:
            print("No run directories found.")
        return 0
    for index, summary in enumerate(summaries, start=1):
        print(
            f"{index:>2}. [{summary.get('overall_status')}] {summary['name']}  "
            f"{summary.get('api_path') or '(unknown api)'}  "
            f"export={summary.get('export_status') or '-'}  "
            f"approval={summary.get('approval_status') or '-'}  "
            f"postcheck={summary.get('postcheck_status') or '-'}  "
            f"accepted={summary.get('accepted_comparison_status') or '-'}  "
            f"warnings={summary.get('warnings_count')}"
        )
    return 0


def run_repair_stage(args: argparse.Namespace) -> int:
    from scripts.repair_api_run import repair_api_run
    from scripts.review_api_run import review_api_run
    from scripts.validate_api_workbook import validate_api_workbook

    run_dir = Path(args.run_dir).expanduser().resolve()
    review_path = run_dir / REVIEW_ARTIFACT
    if not review_path.exists():
        review_report = review_api_run(run_dir)
        write_json(review_path, review_report)

    repair_report = repair_api_run(run_dir, findings_path=review_path)
    repair_path = run_dir / REPAIR_ARTIFACT
    write_json(repair_path, repair_report)

    repaired_workbook_path = Path(repair_report["repaired_workbook"])
    workbook_validation = validate_api_workbook(
        repaired_workbook_path,
        api_config=load_json(run_dir / API_CONFIG_ARTIFACT),
        analysis_payload=load_json(run_dir / ANALYSIS_ARTIFACT) if (run_dir / ANALYSIS_ARTIFACT).exists() else {},
    )
    write_json(run_dir / WORKBOOK_VALIDATION_ARTIFACT, workbook_validation)

    manifest_path = run_dir / MANIFEST_ARTIFACT
    if manifest_path.exists():
        manifest = load_json(manifest_path)
        artifacts = manifest.setdefault("artifacts", {})
        artifacts["review_findings"] = REVIEW_ARTIFACT
        artifacts["repair_report"] = REPAIR_ARTIFACT
        artifacts["api_spec_repaired"] = repaired_workbook_path.name
        artifacts["workbook_validation"] = WORKBOOK_VALIDATION_ARTIFACT
        manifest.setdefault("pipeline", []).append({"name": "repair", "status": "completed"})
        write_json(manifest_path, manifest)

    print(f"{REPAIR_ARTIFACT}: {repair_path}")
    print(f"repaired_workbook: {repaired_workbook_path}")
    return 0


def run_health_stage(args: argparse.Namespace) -> int:
    report = collect_health_report()
    if getattr(args, "json", False):
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_health_report(report))
    return 0 if report["status"] != "fail" else 1


def run_self_update_stage(args: argparse.Namespace) -> int:
    from scripts.release_tools import build_update_report, load_release_manifest

    current_version = TOOL_VERSION
    payload: dict[str, Any] = {
        "current_version": current_version,
        "status": "noop",
    }

    if args.spec:
        payload.update(
            {
                "status": "ready",
                "install_spec": args.spec,
                "target_version": None,
                "needs_update": True,
            }
        )
    elif args.manifest:
        manifest, manifest_source = load_release_manifest(args.manifest)
        update_report = build_update_report(current_version, manifest, manifest_source=manifest_source)
        payload.update(
            {
                "status": "ready" if update_report["needs_update"] else "up-to-date",
                "target_version": update_report["latest_version"],
                "needs_update": update_report["needs_update"],
                "install_spec": update_report["install_spec"],
                "manifest_source": manifest_source,
            }
        )
        if args.check:
            if getattr(args, "json", False):
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                if payload["needs_update"]:
                    print(f"Update available: {current_version} -> {payload['target_version']}")
                    print(f"install_spec: {payload['install_spec']}")
                else:
                    print(f"Already up to date: {current_version}")
            return 0
        if not payload["needs_update"]:
            if getattr(args, "json", False):
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                print(f"Already up to date: {current_version}")
            return 0
    else:
        raise ValueError("Use --spec or --manifest with self-update.")

    command = [sys.executable, "-m", "pip", "install", "--upgrade", str(payload["install_spec"])]
    payload["command"] = command

    if args.dry_run:
        payload["status"] = "dry-run"
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print("Dry run:")
            print(" ".join(command))
        return 0

    result = subprocess.run(command, capture_output=True, text=True, check=False)
    payload["returncode"] = result.returncode
    payload["stdout"] = result.stdout
    payload["stderr"] = result.stderr
    payload["status"] = "completed" if result.returncode == 0 else "failed"

    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"self-update status: {payload['status']}")
        if payload.get("target_version"):
            print(f"target_version: {payload['target_version']}")
        print(f"install_spec: {payload['install_spec']}")
    return result.returncode


def run_release_stage(args: argparse.Namespace) -> int:
    from scripts.release_tools import build_release_artifacts

    report = build_release_artifacts(
        output_dir=args.output_dir,
        project_root=getattr(args, "project_root", None),
        base_url=getattr(args, "base_url", None),
        python_executable=getattr(args, "python_executable", None),
    )
    if getattr(args, "json", False):
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"release version: {report['version']}")
        print(f"wheel: {report['wheel_path']}")
        print(f"manifest: {report['manifest_path']}")
        print(f"install script: {report['install_script']}")
        print(f"update script: {report['update_script']}")
    return 0


def run_glossary_stage(args: argparse.Namespace) -> int:
    from scripts.extract_project_glossary import build_glossary_payload

    back_root = Path(args.back_root).expanduser().resolve()
    front_root = Path(args.front_root).expanduser().resolve() if getattr(args, "front_root", None) else None
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = build_glossary_payload(back_root=back_root, front_root=front_root)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + os.linesep, encoding="utf-8")

    if getattr(args, "json", False):
        print(
            json.dumps(
                {
                    "status": "pass",
                    "output_path": str(output_path),
                    "back_root": str(back_root),
                    "front_root": str(front_root) if front_root else None,
                    "table_count": len(payload.get("tables", {})),
                    "column_count": len(payload.get("columns", {})),
                    "field_count": len(payload.get("fields", {})),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"glossary: {output_path}")
        print(f"tables: {len(payload.get('tables', {}))}")
        print(f"columns: {len(payload.get('columns', {}))}")
        print(f"fields: {len(payload.get('fields', {}))}")
    return 0


def run_server_stage(args: argparse.Namespace) -> int:
    from scripts.docapi_portal import serve_portal

    serve_portal(
        host=args.host,
        port=args.port,
        state_dir=args.state_dir,
        artifact_ttl_seconds=args.artifact_ttl_seconds,
    )
    return 0


def run_portal_stage(args: argparse.Namespace) -> int:
    return run_server_stage(args)


def run_cleanup_stage(args: argparse.Namespace) -> int:
    from scripts.workspace_cleanup import apply_cleanup_plan, build_cleanup_plan

    repo_root = (
        Path(args.repo_root).expanduser().resolve()
        if getattr(args, "repo_root", None)
        else Path(__file__).resolve().parents[1]
    )
    plan = build_cleanup_plan(
        repo_root,
        include_output_runs=not getattr(args, "no_output_runs", False),
        prune_versioned_output_dirs=getattr(args, "prune_versioned_output_dirs", False),
        prune_loose_output_files=getattr(args, "prune_loose_output_files", False),
        keep_latest_versioned=getattr(args, "keep_latest_versioned", 1),
    )
    payload: dict[str, Any] = {"plan": plan}

    if getattr(args, "apply", False):
        payload["apply"] = apply_cleanup_plan(plan)

    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"repo_root: {plan['repo_root']}")
        print(f"output_root: {plan['output_root']}")
        print(f"candidate_count: {plan['candidate_count']}")
        for candidate in plan["candidates"]:
            print(f"- {candidate['reason']}: {candidate['path']}")
        if "apply" in payload:
            apply_report = payload["apply"]
            print(f"deleted_count: {apply_report['deleted_count']}")
            print(f"missing_count: {apply_report['missing_count']}")
            print(f"blocked_count: {apply_report['blocked_count']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=TOOL_NAME,
        description=ROOT_DESCRIPTION,
        epilog=ROOT_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {TOOL_VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="Discover candidate APIs for an explicit backend target")
    add_common_target_arguments(scan_parser)
    scan_parser.set_defaults(handler=run_scan, command_name="scan")

    review_parser = subparsers.add_parser("review", help="Review a generated run directory and emit structured findings")
    add_gate_target_arguments(review_parser)
    review_parser.set_defaults(handler=run_review_stage, command_name="review")

    approve_parser = subparsers.add_parser("approve", help="Run approval trust/quality gates on a run directory")
    add_gate_target_arguments(approve_parser)
    approve_parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_CHOICES),
        default=None,
        help="Optional provider override. Defaults to provider config value.",
    )
    approve_parser.add_argument(
        "--provider-config",
        default=None,
        help="Path to provider_config.json (defaults to bundled config).",
    )
    approve_parser.set_defaults(handler=run_approve_stage, command_name="approve")

    postcheck_parser = subparsers.add_parser("postcheck", help="Run postcheck trust/quality gates on a generated workbook")
    add_gate_target_arguments(postcheck_parser)
    postcheck_parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_CHOICES),
        default=None,
        help="Optional provider override. Defaults to provider config value.",
    )
    postcheck_parser.add_argument(
        "--provider-config",
        default=None,
        help="Path to provider_config.json (defaults to bundled config).",
    )
    postcheck_parser.set_defaults(handler=run_postcheck_stage, command_name="postcheck")

    repair_parser = subparsers.add_parser("repair", help="Apply safe config-level fixes from review findings")
    add_run_directory_argument(repair_parser)
    repair_parser.set_defaults(handler=run_repair_stage, command_name="repair")

    health_parser = subparsers.add_parser(
        "health",
        aliases=["doctor"],
        help="Verify packaged assets, config, and runtime health",
        description="Check runtime assets, user config paths, and installation health.",
    )
    health_parser.add_argument("--json", action="store_true", help="Render the health report as JSON")
    health_parser.set_defaults(handler=run_health_stage, command_name="health")

    init_parser = subparsers.add_parser(
        "init",
        help="Initialize editable user config under DOCAPI_HOME",
        description="Bootstrap project and CLI defaults under DOCAPI_HOME. In a normal terminal this behaves like a lightweight setup wizard.",
    )
    init_parser.add_argument("--back-root", help="Optional backend root to store in cli_config and aliases.json")
    init_parser.add_argument("--front-root", help="Optional frontend root to store in cli_config and aliases.json")
    init_parser.add_argument("--output-dir", help="Optional output directory to store in cli_config")
    init_parser.add_argument("--alias-name", default=None, help="Optional workspace alias to create/update in aliases.json")
    init_parser.add_argument("--label", default=None, help="Human-friendly label stored with the alias for portal display")
    visibility_group = init_parser.add_mutually_exclusive_group()
    visibility_group.add_argument("--portal-visible", dest="portal_visible", action="store_true", help="Expose the alias in the portal workspace list")
    visibility_group.add_argument("--portal-hidden", dest="portal_visible", action="store_false", help="Hide the alias from the portal workspace list")
    init_parser.set_defaults(portal_visible=None)
    init_parser.add_argument("--set-default", action="store_true", help="Set the created alias as the default alias")
    init_parser.add_argument("--force", action="store_true", help="Overwrite existing user project_config.json")
    init_parser.add_argument("--json", action="store_true", help="Render the init result as JSON")
    init_parser.set_defaults(handler=run_init_stage, command_name="init")

    alias_parser = subparsers.add_parser(
        "alias",
        help="Manage saved portal workspace aliases",
        description="Inspect or change DOCAPI_HOME/aliases.json.",
    )
    alias_subparsers = alias_parser.add_subparsers(dest="alias_command", required=True)

    alias_list_parser = alias_subparsers.add_parser("list", help="List saved aliases")
    alias_list_parser.add_argument("--json", action="store_true", help="Render aliases as JSON")
    alias_list_parser.set_defaults(handler=run_alias_list_stage, command_name="alias")

    alias_show_parser = alias_subparsers.add_parser("show", help="Show a saved alias")
    alias_show_parser.add_argument("name", help="Alias name")
    alias_show_parser.add_argument("--json", action="store_true", help="Render alias config as JSON")
    alias_show_parser.set_defaults(handler=run_alias_show_stage, command_name="alias")

    alias_use_parser = alias_subparsers.add_parser("use", help="Set the default alias")
    alias_use_parser.add_argument("name", help="Alias name")
    alias_use_parser.add_argument("--json", action="store_true", help="Render the update result as JSON")
    alias_use_parser.set_defaults(handler=run_alias_use_stage, command_name="alias")

    config_parser = subparsers.add_parser(
        "config",
        help="View or update reusable CLI defaults",
        description="Inspect or update saved CLI defaults in DOCAPI_HOME/cli_config.json.",
    )
    config_parser.add_argument("--back-root", help="Set default backend source root")
    config_parser.add_argument("--front-root", help="Set default frontend source root")
    config_parser.add_argument("--output-dir", help="Set default output directory")
    config_parser.add_argument(
        "--engine",
        choices=sorted(ENGINE_CHOICES),
        default=None,
        help="Set default analysis engine",
    )
    config_parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_CHOICES),
        default=None,
        help="Set default provider override",
    )
    config_parser.add_argument(
        "--quality-gate",
        choices=["off", "report", "strict"],
        default=None,
        help="Set default quality gate mode",
    )
    config_parser.add_argument(
        "--ai-gate",
        choices=sorted(AI_GATE_MODES),
        default=None,
        help="Set default AI gate mode",
    )
    config_parser.add_argument("--project-glossary", help="Set pinned default project glossary JSON path")
    config_parser.add_argument(
        "--unset",
        action="append",
        choices=sorted(CLI_CONFIG_FIELDS),
        help="Clear one stored field back to its default value. Repeatable.",
    )
    config_parser.add_argument("--reset", action="store_true", help="Reset all CLI defaults to built-in defaults")
    config_parser.add_argument("--wizard", action="store_true", help="Re-run the interactive setup wizard for CLI defaults")
    config_parser.add_argument("--json", action="store_true", help="Render the config payload as JSON")
    config_parser.set_defaults(handler=run_config_stage, command_name="config")

    server_parser = subparsers.add_parser(
        "server",
        help="Start the internal docapi portal server",
        description="Serve the integrated portal backend and static portal UI bundle.",
    )
    server_parser.add_argument("--host", default="0.0.0.0", help="Bind address for the docapi server")
    server_parser.add_argument("--port", type=int, default=7777, help="Bind port for the docapi server")
    server_parser.add_argument("--state-dir", default=None, help="Directory for portal SQLite state and retained artifacts")
    server_parser.add_argument("--artifact-ttl-seconds", type=int, default=0, help="Expiry TTL for non-retained artifacts")
    server_parser.set_defaults(handler=run_server_stage, command_name="server")

    portal_parser = subparsers.add_parser(
        "portal",
        help=argparse.SUPPRESS,
    )
    portal_parser.add_argument("--host", default="0.0.0.0", help=argparse.SUPPRESS)
    portal_parser.add_argument("--port", type=int, default=7777, help=argparse.SUPPRESS)
    portal_parser.add_argument("--state-dir", default=None, help=argparse.SUPPRESS)
    portal_parser.add_argument("--artifact-ttl-seconds", type=int, default=0, help=argparse.SUPPRESS)
    portal_parser.set_defaults(handler=run_portal_stage, command_name="portal")

    runs_parser = subparsers.add_parser(
        "runs",
        help="List recent generate/run output directories",
        description="List recent run directories discovered under the configured output root.",
    )
    runs_parser.add_argument("--output-dir", help="Output root to inspect for run directories")
    runs_parser.add_argument("--limit", type=int, default=10, help="Maximum number of runs to list")
    runs_parser.add_argument("--latest", action="store_true", help="Only show the newest run")
    runs_parser.add_argument(
        "--status",
        choices=["pass", "review", "fail", "pending"],
        help="Filter runs by overall status",
    )
    runs_parser.add_argument("--api-contains", help="Filter runs by API path, summary, or run name substring")
    runs_parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_CHOICES),
        default=None,
        help="Filter runs by provider name",
    )
    runs_parser.add_argument("--json", action="store_true", help="Render the run list as JSON")
    runs_parser.set_defaults(handler=run_runs_stage, command_name="runs")

    batch_plan_parser = subparsers.add_parser(
        "batch-plan",
        help="Build a deterministic batch plan for multiple docapi targets",
        description="Plan a batched operator workflow over API, package, or path targets.",
    )
    batch_plan_parser.add_argument("--target", action="append", default=[], help="Explicit target: api:/api/x, package:jp.x, or path:C:\\path")
    batch_plan_parser.add_argument("--targets-file", help="Path to a text or JSON file containing targets")
    batch_plan_parser.add_argument("--default-mode", choices=["api", "package", "path"], default="api", help="Mode for unqualified targets")
    batch_plan_parser.add_argument("--default-pick", type=int, help="Default --pick value for targets that need deterministic selection")
    batch_plan_parser.add_argument("--back-root", help="Backend root passed through to docapi")
    batch_plan_parser.add_argument("--front-root", help="Frontend root passed through to docapi")
    batch_plan_parser.add_argument("--output-dir", help="Shared output directory for generated runs")
    batch_plan_parser.add_argument("--project-glossary", help="Optional glossary path passed through to docapi")
    batch_plan_parser.add_argument("--engine", choices=sorted(ENGINE_CHOICES), default=None, help="Analysis engine for generated runs")
    batch_plan_parser.add_argument("--quality-gate", choices=["off", "report", "strict"], default=None, help="Quality gate mode")
    batch_plan_parser.add_argument("--ai-gate", choices=sorted(AI_GATE_MODES), default=None, help="AI gate mode")
    batch_plan_parser.add_argument("--provider", choices=sorted(PROVIDER_CHOICES), default=None, help="Provider override")
    batch_plan_parser.add_argument("--extra-arg", action="append", default=[], help="Additional raw arg appended to every generated command")
    batch_plan_parser.add_argument("--max-wave-size", type=int, default=3, help="Maximum non-serial targets per wave")
    batch_plan_parser.add_argument("--output-json", help="Optional path to save batch-plan.json")
    batch_plan_parser.add_argument("--output-ps1", help="Optional path to save a PowerShell script")
    batch_plan_parser.add_argument("--json", action="store_true", help="Render the plan as JSON")
    batch_plan_parser.set_defaults(handler=run_batch_plan_stage, command_name="batch-plan")

    batch_execute_parser = subparsers.add_parser(
        "batch-execute",
        help="Execute a planned batch and persist resumable state",
    )
    batch_execute_parser.add_argument("plan_path", help="Path to batch-plan JSON")
    batch_execute_parser.add_argument("--state-path", help="Explicit execution state JSON path")
    batch_execute_parser.add_argument("--logs-dir", help="Directory for per-target stdout/stderr logs")
    batch_execute_parser.add_argument("--resume", action="store_true", help="Resume from an existing execution state if present")
    batch_execute_parser.add_argument("--stop-on-failure", action="store_true", help="Stop after the first failed target")
    batch_execute_parser.add_argument("--json", action="store_true", help="Render the execution state as JSON")
    batch_execute_parser.set_defaults(handler=run_batch_execute_stage, command_name="batch-execute")

    batch_status_parser = subparsers.add_parser(
        "batch-status",
        help="Build a shared control-plane view for a planned batch",
    )
    batch_status_parser.add_argument("plan_path", help="Path to batch-plan JSON")
    batch_status_parser.add_argument("--execution-state", help="Optional execution state JSON path")
    batch_status_parser.add_argument("--output-root", help="Optional output root for run directories")
    batch_status_parser.add_argument("--output-json", help="Optional path to save batch-control-plane.json")
    batch_status_parser.add_argument("--json", action="store_true", help="Render the control plane as JSON")
    batch_status_parser.set_defaults(handler=run_batch_status_stage, command_name="batch-status")

    batch_route_parser = subparsers.add_parser(
        "batch-route",
        help="Route the next actionable stage owner for each batch target",
    )
    batch_route_parser.add_argument("control_plane_path", help="Path to batch-control-plane.json")
    batch_route_parser.add_argument("--assignments-json", help="Optional JSON overriding default stage owners")
    batch_route_parser.add_argument("--output-json", help="Optional path to save batch-stage-workflow.json")
    batch_route_parser.add_argument("--json", action="store_true", help="Render the owner-routing workflow as JSON")
    batch_route_parser.set_defaults(handler=run_batch_route_stage, command_name="batch-route")

    batch_summary_parser = subparsers.add_parser(
        "batch-summary",
        help="Summarize run directories under an output root",
    )
    batch_summary_parser.add_argument("output_root", help="Directory containing docapi run folders")
    batch_summary_parser.add_argument("--execution-state", help="Optional execution state JSON to merge into the summary")
    batch_summary_parser.add_argument("--output-json", help="Optional path to save batch-summary.json")
    batch_summary_parser.add_argument("--json", action="store_true", help="Render the batch summary as JSON")
    batch_summary_parser.set_defaults(handler=run_batch_summary_stage, command_name="batch-summary")

    cleanup_parser = subparsers.add_parser(
        "cleanup",
        help="Plan or apply safe workspace cleanup for transient outputs",
    )
    cleanup_parser.add_argument("--repo-root", default=None, help="Repository root to clean. Defaults to the current promoted repo root.")
    cleanup_parser.add_argument("--no-output-runs", action="store_true", help="Do not delete timestamped raw run directories under output/.")
    cleanup_parser.add_argument(
        "--prune-versioned-output-dirs",
        action="store_true",
        help="Delete older output directories whose names end with _<number>, keeping the latest version per prefix.",
    )
    cleanup_parser.add_argument(
        "--prune-loose-output-files",
        action="store_true",
        help="Delete known loose output files and duplicate root-published workbooks when canonical copies already exist under structured output directories.",
    )
    cleanup_parser.add_argument(
        "--keep-latest-versioned",
        type=int,
        default=1,
        help="How many versioned output directories to keep per prefix when pruning is enabled.",
    )
    cleanup_parser.add_argument("--apply", action="store_true", help="Actually delete the planned candidates.")
    cleanup_parser.add_argument("--json", action="store_true", help="Render the cleanup plan/result as JSON")
    cleanup_parser.set_defaults(handler=run_cleanup_stage, command_name="cleanup")

    learning_submit_parser = subparsers.add_parser(
        "learning-submit",
        help="Submit a governed writer/gate learning proposal",
    )
    learning_submit_parser.add_argument("proposal_path", help="Path to a learning proposal JSON document")
    learning_submit_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_submit_parser.add_argument("--json", action="store_true", help="Render the proposal record as JSON")
    learning_submit_parser.set_defaults(handler=run_learning_submit_stage, command_name="learning-submit")

    learning_list_parser = subparsers.add_parser(
        "learning-list",
        help="List stored learning proposals",
    )
    learning_list_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_list_parser.add_argument("--state", choices=["submitted", "validated", "approved", "promoted", "activated"], help="Filter by proposal state")
    learning_list_parser.add_argument("--target-kind", choices=["writer_rule_pack", "gate_rule_pack"], help="Filter by target kind")
    learning_list_parser.add_argument("--json", action="store_true", help="Render the proposal list as JSON")
    learning_list_parser.set_defaults(handler=run_learning_list_stage, command_name="learning-list")

    learning_validate_parser = subparsers.add_parser(
        "learning-validate",
        help="Re-run strict validation for a stored proposal",
    )
    learning_validate_parser.add_argument("--proposal-id", required=True, help="Proposal ID to validate")
    learning_validate_parser.add_argument("--validated-by", default="validator", help="Operator recording the validation event")
    learning_validate_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_validate_parser.add_argument("--json", action="store_true", help="Render the updated proposal record as JSON")
    learning_validate_parser.set_defaults(handler=run_learning_validate_stage, command_name="learning-validate")

    learning_approve_parser = subparsers.add_parser(
        "learning-approve",
        help="Approve a validated learning proposal",
    )
    learning_approve_parser.add_argument("--proposal-id", required=True, help="Proposal ID to approve")
    learning_approve_parser.add_argument("--approved-by", required=True, help="Operator recording the approval event")
    learning_approve_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_approve_parser.add_argument("--json", action="store_true", help="Render the updated proposal record as JSON")
    learning_approve_parser.set_defaults(handler=run_learning_approve_stage, command_name="learning-approve")

    learning_promote_parser = subparsers.add_parser(
        "learning-promote",
        help="Promote an approved proposal into immutable rule-pack storage",
    )
    learning_promote_parser.add_argument("--proposal-id", required=True, help="Proposal ID to promote")
    learning_promote_parser.add_argument("--promoted-by", required=True, help="Operator recording the promotion event")
    learning_promote_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_promote_parser.add_argument("--json", action="store_true", help="Render the updated proposal record as JSON")
    learning_promote_parser.set_defaults(handler=run_learning_promote_stage, command_name="learning-promote")

    learning_activate_parser = subparsers.add_parser(
        "learning-activate",
        help="Activate a promoted proposal by updating active alias metadata",
    )
    learning_activate_parser.add_argument("--proposal-id", required=True, help="Proposal ID to activate")
    learning_activate_parser.add_argument("--activated-by", required=True, help="Operator recording the activation event")
    learning_activate_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_activate_parser.add_argument("--json", action="store_true", help="Render the active alias record as JSON")
    learning_activate_parser.set_defaults(handler=run_learning_activate_stage, command_name="learning-activate")

    learning_rollback_parser = subparsers.add_parser(
        "learning-rollback",
        help="Rollback a writer/gate active alias to a prior promoted revision",
    )
    learning_rollback_parser.add_argument("--target-kind", required=True, choices=["writer_rule_pack", "gate_rule_pack"], help="Rule-pack target kind")
    learning_rollback_parser.add_argument("--family-id", required=True, help="Family identifier or global")
    learning_rollback_parser.add_argument("--activated-by", required=True, help="Operator recording the rollback event")
    learning_rollback_parser.add_argument("--to-revision", type=int, default=None, help="Optional explicit target revision")
    learning_rollback_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_rollback_parser.add_argument("--json", action="store_true", help="Render the active alias record as JSON")
    learning_rollback_parser.set_defaults(handler=run_learning_rollback_stage, command_name="learning-rollback")

    learning_list_active_parser = subparsers.add_parser(
        "learning-list-active",
        help="Inspect active writer/gate rule-pack aliases",
    )
    learning_list_active_parser.add_argument("--learning-root", default=None, help="Local root for learning registry and rule-pack storage")
    learning_list_active_parser.add_argument("--target-kind", choices=["writer_rule_pack", "gate_rule_pack"], help="Filter by target kind")
    learning_list_active_parser.add_argument("--json", action="store_true", help="Render the active alias list as JSON")
    learning_list_active_parser.set_defaults(handler=run_learning_list_active_stage, command_name="learning-list-active")

    baseline_adopt_parser = subparsers.add_parser(
        "baseline-adopt",
        help="Adopt an approved workbook into curated baseline-family storage",
    )
    baseline_adopt_parser.add_argument("--family-id", required=True, help="Baseline family identifier")
    baseline_adopt_parser.add_argument("--run-dir", default=None, help="Run directory that owns the workbook")
    baseline_adopt_parser.add_argument("--workbook", default=None, help="Explicit workbook path under the provided run directory")
    baseline_adopt_parser.add_argument("--accepted-by", required=True, help="Operator approving the curated baseline")
    baseline_adopt_parser.add_argument("--reason", required=True, help="Acceptance rationale")
    baseline_adopt_parser.add_argument("--approved", action="store_true", help="Required explicit approval flag for curated adoption")
    baseline_adopt_parser.add_argument("--source-artifact-kind", default="accepted_workbook", help="Artifact kind label recorded in provenance")
    baseline_adopt_parser.add_argument("--proposal-id", default=None, help="Optional linked learning proposal ID")
    baseline_adopt_parser.add_argument("--work-item-id", default=None, help="Optional linked work item ID")
    baseline_adopt_parser.add_argument("--learning-root", default=None, help="Local root for baseline-family storage")
    baseline_adopt_parser.add_argument("--json", action="store_true", help="Render the adopted entry as JSON")
    baseline_adopt_parser.set_defaults(handler=run_baseline_adopt_stage, command_name="baseline-adopt")

    baseline_list_parser = subparsers.add_parser(
        "baseline-list",
        help="List curated accepted-baseline family entries",
    )
    baseline_list_parser.add_argument("--family-id", default=None, help="Optional family filter")
    baseline_list_parser.add_argument("--learning-root", default=None, help="Local root for baseline-family storage")
    baseline_list_parser.add_argument("--json", action="store_true", help="Render the baseline-family entries as JSON")
    baseline_list_parser.set_defaults(handler=run_baseline_list_stage, command_name="baseline-list")

    gate_parser = subparsers.add_parser(
        "gate",
        help="Run approval and/or postcheck on a run directory",
        description="Run approval, postcheck, or both against a specific run directory or the latest run.",
    )
    add_gate_target_arguments(gate_parser)
    gate_parser.add_argument(
        "--stage",
        choices=["approval", "postcheck", "both"],
        default="both",
        help="Which gate stage to execute.",
    )
    gate_parser.add_argument(
        "--provider",
        choices=sorted(PROVIDER_CHOICES),
        default=None,
        help="Optional provider override. Defaults to provider config value.",
    )
    gate_parser.add_argument(
        "--provider-config",
        default=None,
        help="Path to provider_config.json (defaults to bundled config).",
    )
    gate_parser.add_argument("--accepted-baseline", action="append", default=[], help="Accepted historical workbook baseline. Repeatable.")
    gate_parser.add_argument("--baseline-family", default=None, help="Optional curated baseline family override")
    gate_parser.add_argument("--learning-root", default=None, help="Local root for baseline-family storage")
    gate_parser.add_argument("--max-findings", type=int, default=50, help="Maximum accepted-comparison findings to store")
    gate_parser.add_argument("--json", action="store_true", help="Render the gate summary as JSON")
    gate_parser.set_defaults(handler=run_gate_stage, command_name="gate")

    accepted_compare_parser = subparsers.add_parser(
        "accepted-compare",
        help="Compare a generated workbook against accepted historical baselines",
    )
    add_gate_target_arguments(accepted_compare_parser)
    accepted_compare_parser.add_argument("--baseline", action="append", default=[], dest="accepted_baseline", help="Accepted baseline workbook path. Repeatable.")
    accepted_compare_parser.add_argument("--baseline-family", default=None, help="Optional curated baseline family override")
    accepted_compare_parser.add_argument("--learning-root", default=None, help="Local root for baseline-family storage")
    accepted_compare_parser.add_argument("--max-findings", type=int, default=50, help="Maximum findings to store")
    accepted_compare_parser.add_argument("--json", action="store_true", help="Render the accepted-comparison report as JSON")
    accepted_compare_parser.set_defaults(handler=run_accepted_compare_stage, command_name="accepted-compare")

    feedback_work_parser = subparsers.add_parser(
        "feedback-work",
        help="Create durable hardening work items from classification JSON",
    )
    feedback_work_parser.add_argument("input_path", help="Classification JSON file or directory")
    feedback_work_parser.add_argument("--work-items-dir", default=str((Path.cwd() / "feedback" / "work-items").resolve()), help="Directory for work item JSON files")
    feedback_work_parser.add_argument("--json", action="store_true", help="Render created work items as JSON")
    feedback_work_parser.set_defaults(handler=run_feedback_work_stage, command_name="feedback-work")

    work_items_parser = subparsers.add_parser(
        "work-items",
        help="Inspect or update queued hardening work items",
    )
    work_items_parser.add_argument("--work-items-dir", default=str((Path.cwd() / "feedback" / "work-items").resolve()), help="Directory for work item JSON files")
    work_items_parser.add_argument("--status", choices=["ready", "in_progress", "completed", "blocked"], help="Filter by work item status")
    work_items_parser.add_argument("--owner", choices=["writer", "gate", "regression", "operator"], help="Filter by owner")
    work_items_parser.add_argument("--work-item-id", help="Specific work item ID to update")
    work_items_parser.add_argument("--set-status", choices=["ready", "in_progress", "completed", "blocked"], help="Update the selected work item to a new status")
    work_items_parser.add_argument("--json", action="store_true", help="Render the work item result as JSON")
    work_items_parser.set_defaults(handler=run_work_items_stage, command_name="work-items")

    self_update_parser = subparsers.add_parser("self-update", help="Check for or apply a CLI update")
    self_update_parser.add_argument("--manifest", default=None, help="Release manifest path or URL")
    self_update_parser.add_argument("--spec", default=None, help="Explicit pip install spec to upgrade to")
    self_update_parser.add_argument("--check", action="store_true", help="Only check whether an update is available")
    self_update_parser.add_argument("--dry-run", action="store_true", help="Print the update command without executing it")
    self_update_parser.add_argument("--json", action="store_true", help="Render the update result as JSON")
    self_update_parser.set_defaults(handler=run_self_update_stage, command_name="self-update")

    release_parser = subparsers.add_parser("release", help="Build release artifacts for install/update distribution")
    release_parser.add_argument("--output-dir", default="dist/release", help="Directory for wheel, manifest, and installer scripts")
    release_parser.add_argument("--project-root", default=None, help="Explicit docapi source project root")
    release_parser.add_argument("--base-url", default=None, help="Published base URL for generated install/update metadata")
    release_parser.add_argument("--python-executable", default=None, help="Python executable to use for wheel building")
    release_parser.add_argument("--json", action="store_true", help="Render the release report as JSON")
    release_parser.set_defaults(handler=run_release_stage, command_name="release")

    glossary_parser = subparsers.add_parser("glossary", help="Extract project glossary JSON from DDL and source comments")
    glossary_parser.add_argument("--back-root", required=True, help="Backend Java source root")
    glossary_parser.add_argument("--front-root", default=None, help="Frontend source root")
    glossary_parser.add_argument("-o", "--output", required=True, help="Output glossary JSON path")
    glossary_parser.add_argument("--json", action="store_true", help="Render the glossary result as JSON")
    glossary_parser.set_defaults(handler=run_glossary_stage, command_name="glossary")

    for name, help_text in (
        ("analyze", "Analyze a selected API target"),
        ("draft", "Create a deterministic api_config draft"),
        ("generate", "Run the end-to-end API documentation flow"),
        ("run", "User-facing alias for the end-to-end API documentation flow"),
    ):
        subparser = subparsers.add_parser(name, help=help_text)
        add_common_target_arguments(subparser)
        if name in {"draft", "generate", "run"}:
            subparser.set_defaults(handler=run_draft_stage, command_name=name)
        else:
            subparser.set_defaults(handler=run_analysis_stage, command_name=name)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "command", None) not in {"init", "config"}:
        args = apply_cli_config_defaults(args)
    try:
        return args.handler(args)
    except ValueError as exc:
        friendly_error = render_user_facing_error(args, str(exc))
        if friendly_error:
            parser.exit(2, f"{TOOL_NAME}: error: {friendly_error}\n")
        parser.error(str(exc))
    return 0


def _truncate(value: str, width: int) -> str:
    if len(value) <= width:
        return value
    if width <= 3:
        return value[:width]
    return value[: width - 3] + "..."


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
