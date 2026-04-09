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
import sys
import warnings
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence

from scripts.runtime_support import (
    DEFAULT_TOOL_VERSION,
    collect_health_report,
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

Advanced commands:
  scan, analyze, draft, generate, review, repair

Maintenance commands:
  doctor, health, self-update, release, glossary
"""
USER_FACING_COMMANDS = {"run", "gate", "runs", "init", "config", "doctor", "health"}


@dataclass(frozen=True)
class TargetSpec:
    mode: str
    raw_value: str
    resolved_value: str


@dataclass(frozen=True)
class SelectionResult:
    candidate: dict[str, Any]
    selected_index: int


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
    payload = dict(DEFAULT_CLI_CONFIG)
    if overrides:
        payload.update(overrides)
    return payload


def normalize_cli_config_payload(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = build_cli_config_payload(payload)
    normalized["back_root"] = _normalize_optional_path(normalized.get("back_root"))
    normalized["front_root"] = _normalize_optional_path(normalized.get("front_root"))
    normalized["output_dir"] = _normalize_optional_path(normalized.get("output_dir"))
    normalized["project_glossary"] = _normalize_optional_path(normalized.get("project_glossary"))
    normalized["engine"] = _normalize_choice(
        str(normalized.get("engine") or DEFAULT_CLI_CONFIG["engine"]),
        choices=ENGINE_CHOICES,
        field_name="engine",
    ) or DEFAULT_CLI_CONFIG["engine"]
    normalized["provider"] = _normalize_choice(
        normalized.get("provider"),
        choices=PROVIDER_CHOICES,
        field_name="provider",
    )
    normalized["quality_gate"] = _normalize_choice(
        str(normalized.get("quality_gate") or DEFAULT_CLI_CONFIG["quality_gate"]),
        choices={"off", "report", "strict"},
        field_name="quality_gate",
    ) or DEFAULT_CLI_CONFIG["quality_gate"]
    normalized["ai_gate"] = _normalize_choice(
        str(normalized.get("ai_gate") or DEFAULT_CLI_CONFIG["ai_gate"]),
        choices=AI_GATE_MODES,
        field_name="ai_gate",
    ) or DEFAULT_CLI_CONFIG["ai_gate"]
    return normalized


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
    if value is None:
        return None
    stripped = str(value).strip()
    if not stripped:
        return None
    return str(Path(stripped).expanduser().resolve())


def _normalize_choice(value: str | None, *, choices: set[str], field_name: str) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if not normalized:
        return None
    if normalized not in choices:
        raise ValueError(f"Unsupported {field_name} '{value}'. Expected one of: {', '.join(sorted(choices))}.")
    return normalized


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
    lines = [
        "Saved defaults:",
        f"- back_root: {cli_config.get('back_root') or '(unset)'}",
        f"- front_root: {cli_config.get('front_root') or '(unset)'}",
        f"- output_dir: {cli_config.get('output_dir') or '(unset)'}",
        f"- engine: {cli_config.get('engine') or '(unset)'}",
        f"- provider: {cli_config.get('provider') or '(none)'}",
        f"- quality_gate: {cli_config.get('quality_gate') or '(unset)'}",
        f"- ai_gate: {cli_config.get('ai_gate') or '(unset)'}",
        f"- project_glossary: {cli_config.get('project_glossary') or '(auto)'}",
        "",
        "Next commands:",
        "- docapi run --api /api/example/show",
        "- docapi runs",
        "- docapi gate --latest",
    ]
    return "\n".join(lines)


def render_run_completion_summary(summary: dict[str, Any]) -> str:
    lines = [
        "Run completed.",
        f"- API: {summary.get('api_path') or '(unknown api)'}",
        f"- Run status: {summary.get('overall_status') or '(unknown)'}",
        f"- Run directory: {summary.get('run_dir') or '(unknown)'}",
        f"- Published workbook: {summary.get('published_api_spec') or '(not published)'}",
    ]
    if summary.get("approval_status"):
        lines.append(f"- Approval gate: {summary['approval_status']}")
    if summary.get("postcheck_status"):
        lines.append(f"- Postcheck gate: {summary['postcheck_status']}")
    lines.extend(
        [
            "",
            "Next commands:",
            "- docapi runs --latest",
            "- docapi gate --latest",
        ]
    )
    return "\n".join(lines)


def render_gate_completion_summary(payload: dict[str, Any]) -> str:
    lines = [
        "Gate completed.",
        f"- Run directory: {payload.get('run_dir') or '(unknown)'}",
        f"- Overall gate status: {payload.get('status') or '(unknown)'}",
    ]
    approval = payload.get("approval")
    if isinstance(approval, dict):
        approval_findings = ((approval.get("summary") or {}).get("findings"))
        lines.append(
            f"- Approval gate: {approval.get('status') or '(unknown)'}"
            + (f" (findings: {approval_findings})" if approval_findings is not None else "")
        )
    postcheck = payload.get("postcheck")
    if isinstance(postcheck, dict):
        postcheck_findings = ((postcheck.get("summary") or {}).get("findings"))
        lines.append(
            f"- Postcheck gate: {postcheck.get('status') or '(unknown)'}"
            + (f" (findings: {postcheck_findings})" if postcheck_findings is not None else "")
        )
    lines.extend(
        [
            "",
            "Next commands:",
            "- docapi runs --latest",
            "- docapi gate --latest --json",
        ]
    )
    return "\n".join(lines)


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
    if not output_root.exists():
        return []
    run_dirs = [
        path
        for path in output_root.iterdir()
        if path.is_dir() and (path / MANIFEST_ARTIFACT).exists()
    ]
    return sorted(run_dirs, key=lambda path: path.name, reverse=True)


def resolve_run_dir_for_gate(args: argparse.Namespace) -> Path:
    run_dir_raw = getattr(args, "run_dir", None)
    if run_dir_raw:
        run_dir = Path(run_dir_raw).expanduser().resolve()
        if not run_dir.exists():
            raise ValueError(f"Run directory not found: {run_dir}")
        return run_dir

    output_root = resolve_output_root(args)
    candidates = discover_run_directories(output_root)
    if not candidates:
        raise ValueError(f"No run directories were found under: {output_root}")
    return candidates[0]


def build_run_summary(run_dir: Path) -> dict[str, Any]:
    manifest = load_json(run_dir / MANIFEST_ARTIFACT)
    export_status = None
    if (run_dir / EXPORT_ARTIFACT).exists():
        export_status = load_json(run_dir / EXPORT_ARTIFACT).get("status")

    approval_status = None
    if (run_dir / APPROVAL_GATE_ARTIFACT).exists():
        approval_status = load_json(run_dir / APPROVAL_GATE_ARTIFACT).get("status")

    postcheck_status = None
    if (run_dir / POSTCHECK_GATE_ARTIFACT).exists():
        postcheck_status = load_json(run_dir / POSTCHECK_GATE_ARTIFACT).get("status")

    statuses = [status for status in (export_status, approval_status, postcheck_status) if status]
    if export_status == "failed" or "fail" in statuses:
        overall_status = "fail"
    elif "review" in statuses:
        overall_status = "review"
    elif export_status != "completed":
        overall_status = "pending"
    elif not approval_status or not postcheck_status:
        overall_status = "pending"
    else:
        overall_status = "pass"

    return {
        "run_dir": str(run_dir),
        "name": run_dir.name,
        "started_at": manifest.get("started_at"),
        "completed_at": manifest.get("completed_at"),
        "api_path": (manifest.get("selected_api") or {}).get("path"),
        "summary": (manifest.get("selected_api") or {}).get("summary"),
        "provider": (manifest.get("provider") or {}).get("name"),
        "export_status": export_status,
        "approval_status": approval_status,
        "postcheck_status": postcheck_status,
        "overall_status": overall_status,
        "warnings_count": len(manifest.get("warnings") or []),
        "published_api_spec": (manifest.get("artifacts") or {}).get("published_api_spec"),
    }


def run_init_stage(args: argparse.Namespace) -> int:
    source_config = resolve_config_path("project_config.json")
    target_config = resolve_user_config_path("project_config.json")
    target_config.parent.mkdir(parents=True, exist_ok=True)
    cli_config_path = resolve_cli_config_path()
    had_cli_config = cli_config_path.exists()

    existing_cli_config = load_cli_config()
    interactive = not getattr(args, "json", False) and sys.stdin.isatty()

    if (not target_config.exists()) or getattr(args, "force", False):
        shutil.copy2(source_config, target_config)

    if interactive:
        cli_config = _collect_interactive_cli_config(existing_cli_config)
    else:
        cli_config = build_cli_config_payload(
            {
                **existing_cli_config,
                "output_dir": existing_cli_config.get("output_dir") or str((Path.cwd() / "output").resolve()),
            }
        )
    cli_config_path = save_cli_config(cli_config)

    payload = {
        "status": "initialized" if getattr(args, "force", False) or not had_cli_config else "exists",
        "project_config_path": str(target_config),
        "source_config_path": str(source_config),
        "cli_config_path": str(cli_config_path),
        "cli_config": cli_config,
    }
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"project config: {target_config}")
        print(f"cli config: {cli_config_path}")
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
    init_parser.add_argument("--force", action="store_true", help="Overwrite existing user project_config.json")
    init_parser.add_argument("--json", action="store_true", help="Render the init result as JSON")
    init_parser.set_defaults(handler=run_init_stage, command_name="init")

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
    gate_parser.add_argument("--json", action="store_true", help="Render the gate summary as JSON")
    gate_parser.set_defaults(handler=run_gate_stage, command_name="gate")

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
