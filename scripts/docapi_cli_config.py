from __future__ import annotations

from pathlib import Path
from typing import Any


QUALITY_GATE_CHOICES = {"off", "report", "strict"}


def build_cli_config_payload(
    default_cli_config: dict[str, Any],
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = dict(default_cli_config)
    if overrides:
        payload.update(overrides)
    return payload


def normalize_optional_path(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = str(value).strip()
    if not stripped:
        return None
    return str(Path(stripped).expanduser().resolve())


def normalize_choice(value: str | None, *, choices: set[str], field_name: str) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if not normalized:
        return None
    if normalized not in choices:
        raise ValueError(f"Unsupported {field_name} '{value}'. Expected one of: {', '.join(sorted(choices))}.")
    return normalized


def normalize_cli_config_payload(
    payload: dict[str, Any],
    *,
    default_cli_config: dict[str, Any],
    engine_choices: set[str],
    provider_choices: set[str],
    ai_gate_modes: set[str],
) -> dict[str, Any]:
    normalized = build_cli_config_payload(default_cli_config, payload)
    normalized["back_root"] = normalize_optional_path(normalized.get("back_root"))
    normalized["front_root"] = normalize_optional_path(normalized.get("front_root"))
    normalized["output_dir"] = normalize_optional_path(normalized.get("output_dir"))
    normalized["project_glossary"] = normalize_optional_path(normalized.get("project_glossary"))
    normalized["engine"] = normalize_choice(
        str(normalized.get("engine") or default_cli_config["engine"]),
        choices=engine_choices,
        field_name="engine",
    ) or default_cli_config["engine"]
    normalized["provider"] = normalize_choice(
        normalized.get("provider"),
        choices=provider_choices,
        field_name="provider",
    )
    normalized["quality_gate"] = normalize_choice(
        str(normalized.get("quality_gate") or default_cli_config["quality_gate"]),
        choices=QUALITY_GATE_CHOICES,
        field_name="quality_gate",
    ) or default_cli_config["quality_gate"]
    normalized["ai_gate"] = normalize_choice(
        str(normalized.get("ai_gate") or default_cli_config["ai_gate"]),
        choices=ai_gate_modes,
        field_name="ai_gate",
    ) or default_cli_config["ai_gate"]
    return normalized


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
