#!/usr/bin/env python3
"""Validate docapi workbooks against multiple expectation profiles."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from docapi_runtime_bridge import ensure_snapshot_on_path  # noqa: E402


SNAPSHOT_ROOT = ensure_snapshot_on_path()

from scripts.validate_api_workbook import validate_api_workbook  # noqa: E402


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def load_optional_json(path: Path | None) -> dict[str, Any] | None:
    if not path or not path.exists():
        return None
    return load_json(path)


def default_output_path(workbook_path: Path, run_dir: Path | None) -> Path:
    if run_dir:
        return run_dir / "multi-pattern-validation.json"
    return workbook_path.with_suffix(".multi-pattern-validation.json")


def resolve_run_inputs(run_dir: Path) -> dict[str, Path | None]:
    manifest_path = run_dir / "manifest.json"
    artifacts = load_optional_json(manifest_path)
    workbook_path = run_dir / "api_spec.xlsx"
    if workbook_path.exists():
        resolved_workbook = workbook_path
    else:
        resolved_workbook = None

    api_config_path = run_dir / "api_config.json"
    analysis_path = run_dir / "analysis.json"
    return {
        "workbook_path": resolved_workbook,
        "api_config_path": api_config_path if api_config_path.exists() else None,
        "analysis_path": analysis_path if analysis_path.exists() else None,
        "manifest_path": manifest_path if artifacts else None,
    }


def collect_param_names(payload: dict[str, Any] | None, field: str) -> list[str]:
    results: list[str] = []
    if not payload:
        return results

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            for key in ("name", "param_name", "field_name"):
                value = clean_text(node.get(key))
                if value:
                    results.append(value.lstrip("・"))
            for child_key, child_value in node.items():
                if child_key in {"name", "param_name", "field_name"}:
                    continue
                visit(child_value)
        elif isinstance(node, list):
            for item in node:
                visit(item)

    source = payload.get(field)
    if source is None and "analysis" in payload and isinstance(payload["analysis"], dict):
        source = payload["analysis"].get(field)
    visit(source)
    deduped: list[str] = []
    seen: set[str] = set()
    for item in results:
        lowered = item.lower()
        if lowered in seen:
            continue
        deduped.append(item)
        seen.add(lowered)
    return deduped


def build_builtin_profiles(
    *,
    manifest: dict[str, Any] | None,
    api_config: dict[str, Any] | None,
    analysis_payload: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    selected_api = ((manifest or {}).get("selected_api") or {})
    api_path = clean_text(selected_api.get("path"))
    api_summary = clean_text(selected_api.get("summary"))
    if api_path:
        trimmed_path = api_path.lstrip("/")
        cover_api_id = trimmed_path if trimmed_path.startswith("api/") else f"api/{trimmed_path}"
        sequence_path = api_path
        if sequence_path.startswith("/api/"):
            sequence_path = sequence_path[len("/api/") :]
        else:
            sequence_path = sequence_path.lstrip("/")
        profiles.append(
            {
                "id": "manifest_alignment",
                "label": "Manifest-derived identity checks",
                "source": "builtin",
                "checks": [
                    {
                        "type": "equals",
                        "sheet": "表紙",
                        "cell": "C8",
                        "expected": cover_api_id,
                        "severity": "warning",
                        "code": "cover_api_id_alignment",
                        "message": "表紙の API ID が manifest の selected_api.path と一致していません。",
                    },
                    {
                        "type": "equals",
                        "sheet": "APIシーケンス&DFD",
                        "cell": "C9",
                        "expected": sequence_path,
                        "severity": "warning",
                        "code": "sequence_path_alignment",
                        "message": "APIシーケンス&DFD の物理 API path が manifest と一致していません。",
                    },
                ],
            }
        )
        if api_summary:
            profiles[-1]["checks"].append(
                {
                    "type": "contains",
                    "sheet": "APIシーケンス&DFD",
                    "cell": "C10",
                    "expected": api_summary,
                    "severity": "warning",
                    "code": "sequence_summary_alignment",
                    "message": "APIシーケンス&DFD のタイトルが manifest の summary を反映していません。",
                }
            )

    request_params = collect_param_names(api_config, "request_params") or collect_param_names(analysis_payload, "request_params")
    if request_params:
        profiles.append(
            {
                "id": "request_parameter_coverage",
                "label": "Request parameter coverage",
                "source": "builtin",
                "checks": [
                    {
                        "type": "sheet_contains",
                        "sheet": "リクエストAPIパラメーター",
                        "expected": param,
                        "severity": "warning",
                        "code": "request_parameter_missing",
                        "message": f"リクエストAPIパラメーターに `{param}` が見つかりません。",
                    }
                    for param in request_params
                ],
            }
        )

    response_params = collect_param_names(api_config, "response_params") or collect_param_names(analysis_payload, "response_params")
    if response_params:
        profiles.append(
            {
                "id": "response_parameter_coverage",
                "label": "Response parameter coverage",
                "source": "builtin",
                "checks": [
                    {
                        "type": "sheet_contains",
                        "sheet": "レスポンスAPIパラメーター",
                        "expected": param,
                        "severity": "warning",
                        "code": "response_parameter_missing",
                        "message": f"レスポンスAPIパラメーターに `{param}` が見つかりません。",
                    }
                    for param in response_params
                ],
            }
        )
    return profiles


def normalize_profile(profile: dict[str, Any], *, source_path: Path | None = None) -> dict[str, Any]:
    profile_id = clean_text(profile.get("id")) or f"profile_{abs(hash(json.dumps(profile, ensure_ascii=False, sort_keys=True)))}"
    resolved_source_path = str(source_path) if source_path else clean_text(profile.get("source_path")) or None
    return {
        "id": profile_id,
        "label": clean_text(profile.get("label")) or profile_id,
        "source": clean_text(profile.get("source")) or ("file" if source_path else "builtin"),
        "source_path": resolved_source_path,
        "checks": profile.get("checks") or [],
    }


def load_profile_files(paths: list[Path]) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    for path in paths:
        payload = load_json(path)
        profile_items = payload.get("profiles") if isinstance(payload, dict) else None
        if isinstance(profile_items, list):
            for item in profile_items:
                if isinstance(item, dict):
                    profiles.append(normalize_profile(item, source_path=path))
        elif isinstance(payload, dict):
            profiles.append(normalize_profile(payload, source_path=path))
    return profiles


def sheet_text(ws) -> str:
    parts: list[str] = []
    for row in ws.iter_rows(values_only=True):
        for value in row:
            text = clean_text(value)
            if text:
                parts.append(text)
    return "\n".join(parts)


def evaluate_check(workbook, profile_id: str, check: dict[str, Any]) -> dict[str, Any] | None:
    sheet_name = clean_text(check.get("sheet")) or "workbook"
    severity = clean_text(check.get("severity")) or "warning"
    check_type = clean_text(check.get("type")) or "equals"
    code = clean_text(check.get("code")) or f"{profile_id}_{check_type}"
    message = clean_text(check.get("message")) or f"Pattern check `{code}` failed."
    expected = clean_text(check.get("expected"))
    cell_ref = clean_text(check.get("cell"))

    if check_type == "sheet_exists":
        if sheet_name in workbook.sheetnames:
            return None
        return {
            "severity": severity,
            "code": code,
            "message": message or f"必須シート `{sheet_name}` がありません。",
            "sheet": sheet_name,
            "pattern_id": profile_id,
        }

    if sheet_name not in workbook.sheetnames:
        return {
            "severity": "error",
            "code": "missing_sheet_for_pattern",
            "message": f"Pattern `{profile_id}` requires sheet `{sheet_name}`.",
            "sheet": sheet_name,
            "pattern_id": profile_id,
        }

    ws = workbook[sheet_name]
    actual = ""
    if check_type in {"equals", "contains", "regex", "present"}:
        actual = clean_text(ws[cell_ref].value if cell_ref else "")
    elif check_type == "sheet_contains":
        actual = sheet_text(ws)

    matched = True
    if check_type == "equals":
        matched = actual == expected
    elif check_type == "contains":
        matched = expected in actual
    elif check_type == "regex":
        matched = bool(re.search(expected, actual))
    elif check_type == "present":
        matched = bool(actual)
    elif check_type == "sheet_contains":
        matched = expected in actual

    if matched:
        return None

    issue = {
        "severity": severity,
        "code": code,
        "message": message,
        "sheet": sheet_name,
        "pattern_id": profile_id,
        "expected": expected,
        "actual": actual,
    }
    if cell_ref:
        issue["cell"] = cell_ref
    return issue


def profile_status(issues: list[dict[str, Any]]) -> str:
    if any(issue.get("severity") == "error" for issue in issues):
        return "fail"
    if issues:
        return "review"
    return "pass"


def summarize_status(*statuses: str) -> str:
    lowered = [status.lower() for status in statuses if status]
    if "fail" in lowered:
        return "fail"
    if "review" in lowered:
        return "review"
    return "pass"


def validate_workbook_with_patterns(
    workbook_path: str | Path,
    *,
    api_config: dict[str, Any] | None = None,
    analysis_payload: dict[str, Any] | None = None,
    manifest: dict[str, Any] | None = None,
    profile_specs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    workbook_file = Path(workbook_path).expanduser().resolve()
    baseline = validate_api_workbook(
        workbook_file,
        api_config=api_config,
        analysis_payload=analysis_payload,
    )

    profiles = profile_specs or []
    pattern_results: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = list(baseline.get("issues") or [])

    wb = load_workbook(workbook_file, data_only=True)
    try:
        for profile in profiles:
            normalized = normalize_profile(profile)
            result_issues: list[dict[str, Any]] = []
            for check in normalized.get("checks", []):
                issue = evaluate_check(wb, normalized["id"], check)
                if issue:
                    result_issues.append(issue)
            status = profile_status(result_issues)
            issues.extend(result_issues)
            pattern_results.append(
                {
                    "id": normalized["id"],
                    "label": normalized["label"],
                    "source": normalized.get("source"),
                    "source_path": normalized.get("source_path"),
                    "status": status,
                    "checks_evaluated": len(normalized.get("checks", [])),
                    "issues": result_issues,
                }
            )
    finally:
        wb.close()

    status = summarize_status(
        clean_text(baseline.get("status")) or "pass",
        *(result["status"] for result in pattern_results),
    )
    return {
        "schema_version": 1,
        "generated_at": iso_timestamp(),
        "status": status,
        "workbook_path": str(workbook_file),
        "baseline_validation": baseline,
        "pattern_results": pattern_results,
        "issues": issues,
        "profiles_evaluated": len(pattern_results),
        "selected_api": ((manifest or {}).get("selected_api") or None),
    }


def print_text(report: dict[str, Any], output_path: Path) -> None:
    print(f"status: {report.get('status')}")
    baseline = report.get("baseline_validation") or {}
    print(f"baseline_status: {baseline.get('status')}")
    print(f"profiles: {report.get('profiles_evaluated', 0)}")
    print("")
    for result in report.get("pattern_results", []):
        print(f"{result.get('id')}: {result.get('status')} ({result.get('checks_evaluated')} checks)")
        for issue in result.get("issues", []):
            location = issue.get("sheet") or "workbook"
            if issue.get("cell"):
                location = f"{location}!{issue['cell']}"
            print(f"  - [{issue.get('severity')}] {location} {issue.get('message')}")
        if result.get("issues"):
            print("")
    print(f"output: {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate docapi workbooks against multiple expectation profiles.")
    parser.add_argument("workbook", nargs="?", help="Workbook path")
    parser.add_argument("--run-dir", help="Run directory containing api_spec.xlsx and related artifacts")
    parser.add_argument("--api-config", help="api_config.json path")
    parser.add_argument("--analysis", help="analysis.json path")
    parser.add_argument("--manifest", help="manifest.json path")
    parser.add_argument("--patterns-json", action="append", default=[], help="Custom pattern profile JSON path")
    parser.add_argument("--output", help="Optional output path")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).expanduser().resolve() if args.run_dir else None
    run_inputs = resolve_run_inputs(run_dir) if run_dir else {}

    workbook_path = (
        Path(args.workbook).expanduser().resolve()
        if args.workbook
        else run_inputs.get("workbook_path")
    )
    if not workbook_path or not Path(workbook_path).exists():
        print("workbook not found", file=sys.stderr)
        return 1

    api_config_path = Path(args.api_config).expanduser().resolve() if args.api_config else run_inputs.get("api_config_path")
    analysis_path = Path(args.analysis).expanduser().resolve() if args.analysis else run_inputs.get("analysis_path")
    manifest_path = Path(args.manifest).expanduser().resolve() if args.manifest else run_inputs.get("manifest_path")

    api_config = load_optional_json(api_config_path)
    analysis_payload = load_optional_json(analysis_path)
    manifest = load_optional_json(manifest_path)

    profiles = build_builtin_profiles(
        manifest=manifest,
        api_config=api_config,
        analysis_payload=analysis_payload,
    )
    profiles.extend(load_profile_files([Path(path).expanduser().resolve() for path in args.patterns_json]))

    report = validate_workbook_with_patterns(
        workbook_path,
        api_config=api_config,
        analysis_payload=analysis_payload,
        manifest=manifest,
        profile_specs=profiles,
    )
    output_path = Path(args.output).expanduser().resolve() if args.output else default_output_path(Path(workbook_path), run_dir)
    write_json(output_path, report)

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_text(report, output_path)
    return 0 if report["status"] != "fail" else 1


if __name__ == "__main__":
    raise SystemExit(main())
