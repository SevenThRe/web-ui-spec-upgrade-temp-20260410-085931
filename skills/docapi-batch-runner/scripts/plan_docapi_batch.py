#!/usr/bin/env python3
"""Build a deterministic batch plan for docapi generate runs."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


VALID_MODES = {"api", "package", "path"}
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from docapi_runtime_bridge import primary_docapi_command, repo_root  # noqa: E402


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_mode(value: str) -> str:
    mode = value.strip().lower()
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported target mode: {value}")
    return mode


def infer_mode(raw: str, default_mode: str) -> str:
    text = raw.strip()
    lowered = text.lower()
    if lowered.startswith("/api/"):
        return "api"
    candidate_path = Path(text).expanduser()
    if candidate_path.exists():
        return "path"
    if "\\" in text or "/" in text:
        return "path"
    if "." in text:
        return "package"
    return default_mode


def parse_prefixed_target(raw: str, default_mode: str) -> dict[str, Any]:
    text = raw.strip()
    if not text:
        raise ValueError("Empty target value is not allowed")

    if ":" in text:
        prefix, rest = text.split(":", 1)
        lowered_prefix = prefix.strip().lower()
        if lowered_prefix in VALID_MODES:
            return {"mode": lowered_prefix, "value": rest.strip()}

    return {"mode": infer_mode(text, default_mode), "value": text}


def load_targets_from_text(path: Path, default_mode: str) -> list[dict[str, Any]]:
    targets: list[dict[str, Any]] = []
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        if len(parts) == 2 and parts[0].lower() in VALID_MODES:
            targets.append({"mode": parts[0].lower(), "value": parts[1].strip(), "source_line": line_no})
        else:
            parsed = parse_prefixed_target(line, default_mode)
            parsed["source_line"] = line_no
            targets.append(parsed)
    return targets


def load_targets_from_json(path: Path, default_mode: str) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("JSON target file must contain an array")

    targets: list[dict[str, Any]] = []
    for index, item in enumerate(payload, start=1):
        if isinstance(item, str):
            parsed = parse_prefixed_target(item, default_mode)
            parsed["source_index"] = index
            targets.append(parsed)
            continue
        if isinstance(item, dict):
            mode_value = item.get("mode")
            value = item.get("value")
            if not mode_value or not value:
                raise ValueError(f"JSON target entry #{index} must include mode and value")
            parsed = {
                "mode": normalize_mode(str(mode_value)),
                "value": str(value).strip(),
                "serial": bool(item.get("serial", False)),
                "pick": item.get("pick"),
                "label": str(item.get("label", "")).strip() or None,
                "source_index": index,
            }
            targets.append(parsed)
            continue
        raise ValueError(f"Unsupported JSON target entry at index {index}: {type(item).__name__}")
    return targets


def load_targets_from_file(path: Path, default_mode: str) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".json":
        return load_targets_from_json(path, default_mode)
    return load_targets_from_text(path, default_mode)


def collect_targets(args: argparse.Namespace) -> list[dict[str, Any]]:
    targets: list[dict[str, Any]] = []

    for raw in args.target:
        targets.append(parse_prefixed_target(raw, args.default_mode))

    if args.targets_file:
        targets.extend(load_targets_from_file(Path(args.targets_file).expanduser().resolve(), args.default_mode))

    if not targets:
        raise ValueError("At least one target is required. Use --target or --targets-file.")
    return targets


def is_fragile_target(mode: str, value: str) -> bool:
    lowered = value.lower()
    return "gaibudatatorikomi" in lowered


def normalize_target(index: int, item: dict[str, Any]) -> dict[str, Any]:
    mode = normalize_mode(str(item["mode"]))
    value = str(item["value"]).strip()
    if not value:
        raise ValueError(f"Target #{index} is empty")

    serial = bool(item.get("serial", False) or is_fragile_target(mode, value))
    reason = "fragile_family" if serial and not bool(item.get("serial", False)) else None
    label = item.get("label") or value
    pick = item.get("pick")
    if pick is not None:
        pick = int(pick)
        if pick < 1:
            raise ValueError(f"Target #{index} has invalid pick value: {pick}")

    return {
        "index": index,
        "mode": mode,
        "value": value,
        "label": label,
        "pick": pick,
        "serial": serial,
        "serial_reason": reason,
    }


def build_command_parts(target: dict[str, Any], args: argparse.Namespace) -> list[str]:
    parts = [*primary_docapi_command("generate"), f"--{target['mode']}", target["value"]]

    if args.back_root:
        parts.extend(["--back-root", str(Path(args.back_root).expanduser().resolve())])
    if args.front_root:
        parts.extend(["--front-root", str(Path(args.front_root).expanduser().resolve())])
    if args.output_dir:
        parts.extend(["--output-dir", str(Path(args.output_dir).expanduser().resolve())])
    pick = target.get("pick")
    if pick is not None:
        parts.extend(["--pick", str(pick)])

    parts.extend(["--engine", args.engine])
    parts.extend(["--quality-gate", args.quality_gate])
    parts.extend(["--ai-gate", args.ai_gate])

    if args.provider:
        parts.extend(["--provider", args.provider])
    if args.project_glossary:
        parts.extend(["--project-glossary", str(Path(args.project_glossary).expanduser().resolve())])

    parts.extend(["--yes", "--non-interactive"])

    for extra in args.extra_arg:
        parts.append(extra)

    return parts


def windows_command(parts: list[str]) -> str:
    return subprocess.list2cmdline(parts)


def assign_waves(targets: list[dict[str, Any]], max_wave_size: int) -> list[list[dict[str, Any]]]:
    waves: list[list[dict[str, Any]]] = []
    current_wave: list[dict[str, Any]] = []

    def flush_current() -> None:
        nonlocal current_wave
        if current_wave:
            waves.append(current_wave)
            current_wave = []

    for target in targets:
        if target["serial"]:
            flush_current()
            waves.append([target])
            continue
        current_wave.append(target)
        if len(current_wave) >= max_wave_size:
            flush_current()

    flush_current()
    return waves


def build_plan(targets: list[dict[str, Any]], args: argparse.Namespace) -> dict[str, Any]:
    enriched_targets = []
    for item in targets:
        cloned = dict(item)
        if cloned.get("pick") is None and args.default_pick is not None:
            cloned["pick"] = args.default_pick
        enriched_targets.append(cloned)

    normalized = [normalize_target(index, item) for index, item in enumerate(enriched_targets, start=1)]

    for target in normalized:
        parts = build_command_parts(target, args)
        target["command_parts"] = parts
        target["command"] = windows_command(parts)

    waves = assign_waves(normalized, args.max_wave_size)
    wave_payload: list[dict[str, Any]] = []
    for wave_index, wave_targets in enumerate(waves, start=1):
        wave_payload.append(
            {
                "wave": wave_index,
                "serial": len(wave_targets) == 1 and wave_targets[0]["serial"],
                "targets": [
                    {
                        "index": target["index"],
                        "mode": target["mode"],
                        "value": target["value"],
                        "label": target["label"],
                        "command": target["command"],
                    }
                    for target in wave_targets
                ],
            }
        )

    return {
        "generated_at": iso_timestamp(),
        "execution_root": str(repo_root().resolve()),
        "defaults": {
            "engine": args.engine,
            "quality_gate": args.quality_gate,
            "ai_gate": args.ai_gate,
            "provider": args.provider,
            "output_dir": str(Path(args.output_dir).expanduser().resolve()) if args.output_dir else None,
            "max_wave_size": args.max_wave_size,
        },
        "targets": normalized,
        "waves": wave_payload,
    }


def emit_ps1(plan: dict[str, Any], output_path: Path) -> None:
    lines: list[str] = []
    execution_root = plan["execution_root"]
    lines.append("$ErrorActionPreference = 'Stop'")
    lines.append(f"Set-Location '{execution_root}'")
    lines.append("")
    for wave in plan["waves"]:
        lines.append(f"# Wave {wave['wave']}")
        if wave["serial"]:
            lines.append("# Serial wave")
        else:
            lines.append("# Commands in this wave are grouped together. Run them in parallel manually if needed.")
        for target in wave["targets"]:
            lines.append(target["command"])
        lines.append("")
    output_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def print_text(plan: dict[str, Any]) -> None:
    print(f"execution_root: {plan['execution_root']}")
    print(f"targets: {len(plan['targets'])}")
    print(f"waves: {len(plan['waves'])}")
    print("")
    for wave in plan["waves"]:
        print(f"Wave {wave['wave']}:")
        for target in wave["targets"]:
            print(f"  - [{target['mode']}] {target['value']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Plan a batch of docapi generate commands.")
    parser.add_argument("--target", action="append", default=[], help="Explicit target: api:/api/x, package:jp.x, or path:C:\\path")
    parser.add_argument("--targets-file", help="Path to a text or JSON file containing targets")
    parser.add_argument("--default-mode", choices=sorted(VALID_MODES), default="api", help="Mode for unqualified targets")
    parser.add_argument("--default-pick", type=int, help="Default --pick value for targets that need deterministic candidate selection")
    parser.add_argument("--back-root", help="Backend root passed through to docapi")
    parser.add_argument("--front-root", help="Frontend root passed through to docapi")
    parser.add_argument("--output-dir", help="Shared output directory for generated runs")
    parser.add_argument("--project-glossary", help="Optional glossary path passed through to docapi")
    parser.add_argument("--engine", choices=["heuristic", "gitnexus", "hybrid"], default="heuristic")
    parser.add_argument("--quality-gate", choices=["off", "report", "strict"], default="off")
    parser.add_argument("--ai-gate", choices=["off", "report", "strict"], default="report")
    parser.add_argument("--provider", choices=["none", "ollama", "openai"], default=None)
    parser.add_argument("--extra-arg", action="append", default=[], help="Additional raw CLI arg appended to every command")
    parser.add_argument("--max-wave-size", type=int, default=3, help="Maximum non-serial targets per wave")
    parser.add_argument("--output-json", help="Optional path to save the plan JSON")
    parser.add_argument("--output-ps1", help="Optional path to save a wave-ordered PowerShell script")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Console output format")
    args = parser.parse_args()

    if args.max_wave_size < 1:
        raise SystemExit("--max-wave-size must be at least 1")

    targets = collect_targets(args)
    plan = build_plan(targets, args)

    if args.output_json:
        output_json = Path(args.output_json).expanduser().resolve()
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.output_ps1:
        output_ps1 = Path(args.output_ps1).expanduser().resolve()
        output_ps1.parent.mkdir(parents=True, exist_ok=True)
        emit_ps1(plan, output_ps1)

    if args.format == "json":
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print_text(plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
