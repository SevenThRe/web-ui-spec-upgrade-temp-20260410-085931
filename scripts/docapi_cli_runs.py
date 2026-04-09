from __future__ import annotations

from pathlib import Path
from typing import Any, Callable


def discover_run_directories(output_root: Path, *, manifest_artifact: str) -> list[Path]:
    if not output_root.exists():
        return []
    run_dirs = [
        path
        for path in output_root.iterdir()
        if path.is_dir() and (path / manifest_artifact).exists()
    ]
    return sorted(run_dirs, key=lambda path: path.name, reverse=True)


def resolve_run_dir(
    *,
    run_dir_raw: str | None,
    output_root: Path,
    manifest_artifact: str,
) -> Path:
    if run_dir_raw:
        run_dir = Path(run_dir_raw).expanduser().resolve()
        if not run_dir.exists():
            raise ValueError(f"Run directory not found: {run_dir}")
        return run_dir

    candidates = discover_run_directories(output_root, manifest_artifact=manifest_artifact)
    if not candidates:
        raise ValueError(f"No run directories were found under: {output_root}")
    return candidates[0]


def build_run_summary(
    run_dir: Path,
    *,
    load_json: Callable[[Path], dict[str, Any]],
    manifest_artifact: str,
    export_artifact: str,
    approval_gate_artifact: str,
    postcheck_gate_artifact: str,
    accepted_comparison_artifact: str,
) -> dict[str, Any]:
    manifest = load_json(run_dir / manifest_artifact)
    export_status = None
    if (run_dir / export_artifact).exists():
        export_status = load_json(run_dir / export_artifact).get("status")

    approval_status = None
    if (run_dir / approval_gate_artifact).exists():
        approval_status = load_json(run_dir / approval_gate_artifact).get("status")

    postcheck_status = None
    if (run_dir / postcheck_gate_artifact).exists():
        postcheck_status = load_json(run_dir / postcheck_gate_artifact).get("status")

    accepted_comparison_status = None
    if (run_dir / accepted_comparison_artifact).exists():
        accepted_comparison_status = load_json(run_dir / accepted_comparison_artifact).get("status")

    statuses = [
        status for status in (export_status, approval_status, postcheck_status, accepted_comparison_status) if status
    ]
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
        "accepted_comparison_status": accepted_comparison_status,
        "overall_status": overall_status,
        "warnings_count": len(manifest.get("warnings") or []),
        "published_api_spec": (manifest.get("artifacts") or {}).get("published_api_spec"),
    }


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
    accepted = payload.get("accepted_comparison")
    if isinstance(accepted, dict):
        drift_count = accepted.get("mismatch_count")
        lines.append(
            f"- Accepted baseline comparison: {accepted.get('status') or '(unknown)'}"
            + (f" (drifts: {drift_count})" if drift_count is not None else "")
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
