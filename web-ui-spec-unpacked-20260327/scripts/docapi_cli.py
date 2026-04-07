#!/usr/bin/env python3
"""docapi console entrypoint."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence


TOOL_NAME = "docapi"
TOOL_VERSION = "0.1.0"


@dataclass(frozen=True)
class TargetSpec:
    mode: str
    raw_value: str
    resolved_value: str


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
    parser.add_argument("--non-interactive", action="store_true", help="Disable interactive prompts")
    parser.add_argument("--verbose", action="store_true", help="Print detailed evidence")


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
        return Path(args.output_dir).expanduser().resolve() / "scan.json"
    return Path.cwd() / "scan.json"


def serialize_scan_inputs(args: argparse.Namespace, target: TargetSpec) -> dict[str, Any]:
    return {
        "mode": target.mode,
        "target": target.raw_value,
        "resolved_target": target.resolved_value,
        "non_interactive": bool(getattr(args, "non_interactive", False)),
        "verbose": bool(getattr(args, "verbose", False)),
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


def run_scan(args: argparse.Namespace) -> int:
    from scripts.extract_api_inventory import build_scan_artifact

    target = resolve_target_spec(args)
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
    print(f"scan.json: {output_path}")
    return 0


def run_stub(args: argparse.Namespace) -> int:
    target = resolve_target_spec(args)
    command = getattr(args, "command_name", "command")
    raise SystemExit(
        f"{TOOL_NAME} {command} is not implemented in plan 01-01. "
        f"Resolved target: {target.mode}={target.resolved_value}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=TOOL_NAME, description="Deterministic API documentation tooling.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {TOOL_VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="Discover candidate APIs for an explicit backend target")
    add_common_target_arguments(scan_parser)
    scan_parser.set_defaults(handler=run_scan, command_name="scan")

    for name, help_text in (
        ("analyze", "Analyze a selected API target"),
        ("draft", "Create a deterministic api_config draft"),
        ("generate", "Run the end-to-end API documentation flow"),
    ):
        subparser = subparsers.add_parser(name, help=help_text)
        add_common_target_arguments(subparser)
        subparser.set_defaults(handler=run_stub, command_name=name)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except ValueError as exc:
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
