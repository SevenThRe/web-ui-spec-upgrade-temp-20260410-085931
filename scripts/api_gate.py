from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from scripts.api_quality_gate import evaluate_api_quality
from scripts.provider_audit import write_audit_event, write_stage_artifacts
from scripts.provider_runtime import create_provider
from scripts.validate_api_workbook import validate_api_workbook


APPROVAL_TRUST_ARTIFACT = "approval_trust.json"
APPROVAL_QUALITY_ARTIFACT = "approval_quality.json"
APPROVAL_GATE_ARTIFACT = "approval_gate.json"
POSTCHECK_TRUST_ARTIFACT = "postcheck_trust.json"
POSTCHECK_QUALITY_ARTIFACT = "postcheck_quality.json"
POSTCHECK_GATE_ARTIFACT = "postcheck_gate.json"
POSTCHECK_SNAPSHOT_ARTIFACT = "postcheck_snapshot.json"

TRUST_QUALITY_CODES = {
    "unresolved_text",
    "analysis_uncertain",
    "analysis_param_missing",
    "analysis_param_extra",
}

POSTCHECK_TRUST_CODES = {
    "missing_sheet",
    "db_table_visibility",
    "sql_rendering",
}

POSTCHECK_QUALITY_CODES = {
    "request_layout",
    "response_layout",
    "japanese_detail",
}

SKILL_ROOT = Path(__file__).resolve().parents[1] / "skills"


def _timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _artifact_sources(run_dir: Path) -> dict[str, Path | None]:
    paths = {
        "manifest": run_dir / "manifest.json",
        "analysis": run_dir / "analysis.json",
        "api_config": run_dir / "api_config.json",
        "quality_report": run_dir / "quality_report.json",
        "workbook": run_dir / "api_spec.xlsx",
        "workbook_validation": run_dir / "workbook_validation.json",
    }
    return {key: path if path.exists() else None for key, path in paths.items()}


def _classify_issue(issue: dict[str, Any], *, axis_codes: set[str]) -> bool:
    return str(issue.get("code") or "").strip() in axis_codes


def _build_finding(
    issue: dict[str, Any],
    *,
    source: str,
    stage: str,
    axis: str,
) -> dict[str, Any]:
    return {
        "stage": stage,
        "axis": axis,
        "source": source,
        "severity": issue.get("severity", "warning"),
        "code": issue.get("code", "unknown"),
        "message": issue.get("message", ""),
        "path": issue.get("path") or issue.get("sheet"),
        "repairable": bool(issue.get("repairable", False)),
    }


def _build_gate_report(
    *,
    run_dir: Path,
    stage: str,
    axis: str,
    findings: list[dict[str, Any]],
    sources: dict[str, str | None],
    extras: dict[str, Any] | None = None,
) -> dict[str, Any]:
    error_count = sum(1 for item in findings if item.get("severity") == "error")
    warning_count = sum(1 for item in findings if item.get("severity") == "warning")
    status = "pass"
    if error_count:
        status = "fail"
    elif warning_count:
        status = "review"

    payload = {
        "generated_at": _timestamp(),
        "run_dir": str(run_dir),
        "stage": stage,
        "axis": axis,
        "status": status,
        "blocking": status == "fail",
        "summary": {
            "errors": error_count,
            "warnings": warning_count,
            "findings": len(findings),
        },
        "sources": sources,
        "findings": findings,
    }
    if extras:
        payload.update(extras)
    return payload


def _aggregate_gate_report(
    *,
    run_dir: Path,
    stage: str,
    trust_report: dict[str, Any],
    quality_report: dict[str, Any],
) -> dict[str, Any]:
    trust_status = trust_report["status"]
    quality_status = quality_report["status"]
    if "fail" in {trust_status, quality_status}:
        status = "fail"
    elif "review" in {trust_status, quality_status}:
        status = "review"
    else:
        status = "pass"

    return {
        "generated_at": _timestamp(),
        "run_dir": str(run_dir),
        "stage": stage,
        "status": status,
        "blocking": status == "fail",
        "judges": {
            "trust": {
                "status": trust_status,
                "artifact": APPROVAL_TRUST_ARTIFACT if stage == "approval" else POSTCHECK_TRUST_ARTIFACT,
            },
            "quality": {
                "status": quality_status,
                "artifact": APPROVAL_QUALITY_ARTIFACT if stage == "approval" else POSTCHECK_QUALITY_ARTIFACT,
            },
        },
        "summary": {
            "errors": trust_report["summary"]["errors"] + quality_report["summary"]["errors"],
            "warnings": trust_report["summary"]["warnings"] + quality_report["summary"]["warnings"],
            "findings": trust_report["summary"]["findings"] + quality_report["summary"]["findings"],
        },
    }


def _read_workbook_snapshot(workbook_path: Path) -> dict[str, Any]:
    wb = load_workbook(workbook_path)
    try:
        snapshot: dict[str, Any] = {
            "workbook_path": str(workbook_path),
            "sheet_names": list(wb.sheetnames),
        }
        if "表紙" in wb.sheetnames:
            ws = wb["表紙"]
            snapshot["cover"] = {
                "C7": ws["C7"].value,
                "C8": ws["C8"].value,
                "C11": ws["C11"].value,
                "C12": ws["C12"].value,
                "C13": ws["C13"].value,
                "C14": ws["C14"].value,
            }
        if "APIシーケンス&DFD" in wb.sheetnames:
            ws = wb["APIシーケンス&DFD"]
            snapshot["sequence"] = {
                "A9": ws["A9"].value,
                "C9": ws["C9"].value,
                "A10": ws["A10"].value,
                "C10": ws["C10"].value,
                "A11": ws["A11"].value,
                "B11": ws["B11"].value,
                "C11": ws["C11"].value,
                "E11": ws["E11"].value,
            }
        if "リクエストAPIパラメーター" in wb.sheetnames:
            ws = wb["リクエストAPIパラメーター"]
            snapshot["request"] = {
                "A8": ws["A8"].value,
                "B8": ws["B8"].value,
                "J8": ws["J8"].value,
            }
        if "レスポンスAPIパラメーター" in wb.sheetnames:
            ws = wb["レスポンスAPIパラメーター"]
            snapshot["response"] = {
                "A8": ws["A8"].value,
                "B8": ws["B8"].value,
                "Q8": ws["Q8"].value,
            }
        return snapshot
    finally:
        wb.close()


def _postcheck_contract_findings(
    *,
    api_config: dict[str, Any],
    workbook_snapshot: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    trust_findings: list[dict[str, Any]] = []
    quality_findings: list[dict[str, Any]] = []

    cover = (api_config.get("cover") or {})
    api_info = (api_config.get("api_info") or {})
    sequence = (api_config.get("sequence") or {})

    snapshot_cover = workbook_snapshot.get("cover") or {}
    expected_api_id = str(cover.get("api_id") or "").strip()
    actual_api_id = str(snapshot_cover.get("C8") or "").strip()
    if expected_api_id and actual_api_id != expected_api_id:
        trust_findings.append(
            {
                "severity": "error",
                "code": "cover_api_id_mismatch",
                "message": f"表紙 APIID が api_config と一致しません: expected={expected_api_id} actual={actual_api_id}",
                "path": "表紙!C8",
                "repairable": False,
            }
        )

    snapshot_request = workbook_snapshot.get("request") or {}
    expected_method = str(api_info.get("method") or "").strip()
    actual_method = str(snapshot_request.get("A8") or "").strip()
    if expected_method and actual_method != expected_method:
        trust_findings.append(
            {
                "severity": "error",
                "code": "request_method_mismatch",
                "message": f"リクエストシートのメソッドが api_config と一致しません: expected={expected_method} actual={actual_method}",
                "path": "リクエストAPIパラメーター!A8",
                "repairable": False,
            }
        )

    expected_url = str(api_info.get("url") or "").strip().lstrip("/")
    actual_url = str(snapshot_request.get("B8") or "").strip()
    if expected_url and actual_url != expected_url:
        trust_findings.append(
            {
                "severity": "error",
                "code": "request_url_mismatch",
                "message": f"リクエストシートの URL が api_config と一致しません: expected={expected_url} actual={actual_url}",
                "path": "リクエストAPIパラメーター!B8",
                "repairable": False,
            }
        )

    snapshot_sequence = workbook_snapshot.get("sequence") or {}
    expected_sequence_title = str(sequence.get("api_title") or "").strip()
    if expected_sequence_title and str(snapshot_sequence.get("C10") or "").strip() != expected_sequence_title:
        trust_findings.append(
            {
                "severity": "error",
                "code": "sequence_title_mismatch",
                "message": "APIシーケンス&DFD の API タイトルが api_config と一致しません。",
                "path": "APIシーケンス&DFD!C10",
                "repairable": False,
            }
        )

    steps = list(sequence.get("steps") or [])
    request_step = next((step for step in steps if isinstance(step, dict) and step.get("type") == "request"), None)
    if request_step:
        expected_comm = str(request_step.get("communication") or "").strip()
        actual_comm = str(snapshot_sequence.get("C11") or "").strip()
        if expected_comm and actual_comm != expected_comm:
            trust_findings.append(
                {
                    "severity": "error",
                    "code": "sequence_request_communication_mismatch",
                    "message": "APIシーケンス&DFD の request communication が api_config と一致しません。",
                    "path": "APIシーケンス&DFD!C11",
                    "repairable": False,
                }
            )

    if not str(snapshot_sequence.get("C9") or "").strip():
        quality_findings.append(
            {
                "severity": "warning",
                "code": "sequence_api_id_blank",
                "message": "APIシーケンス&DFD の API 物理パスヘッダが空白です。",
                "path": "APIシーケンス&DFD!C9",
                "repairable": False,
            }
        )
    if not str(snapshot_sequence.get("A10") or "").strip():
        quality_findings.append(
            {
                "severity": "warning",
                "code": "sequence_client_component_blank",
                "message": "APIシーケンス&DFD の呼出元画面ヘッダが空白です。",
                "path": "APIシーケンス&DFD!A10",
                "repairable": False,
            }
        )
    return trust_findings, quality_findings


def _load_skill_bundle(axis: str) -> dict[str, str]:
    skill_dir = SKILL_ROOT / f"api-spec-gate-{axis}"
    skill_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8") if (skill_dir / "SKILL.md").exists() else ""
    refs: list[str] = []
    references_dir = skill_dir / "references"
    if references_dir.exists():
        for path in sorted(references_dir.glob("*.md")):
            refs.append(f"# {path.name}\n\n{path.read_text(encoding='utf-8')}")
    return {
        "skill_path": str(skill_dir / "SKILL.md"),
        "skill_text": skill_text,
        "references": "\n\n".join(refs),
    }


def _selection_from_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    return dict(manifest.get("selected_api") or {})


def _build_gate_provider_prompt(
    *,
    stage: str,
    axis: str,
    selection: dict[str, Any],
    report: dict[str, Any],
    run_dir: Path,
    workbook_snapshot: dict[str, Any] | None = None,
) -> str:
    skill_bundle = _load_skill_bundle(axis)
    findings_json = json.dumps(report.get("findings", []), ensure_ascii=False, indent=2)
    workbook_snapshot_json = (
        json.dumps(workbook_snapshot, ensure_ascii=False, indent=2)
        if workbook_snapshot is not None
        else "(no workbook snapshot for this stage)"
    )
    return (
        f"You are an independent {axis} judge for the {stage} gate of an API specification pipeline.\n"
        "Do not rewrite the workbook. Return JSON only with keys: status, blocking, summary, findings.\n"
        "Each finding must include: severity, code, message, path, repairable.\n"
        "Judge strictly against the supplied skill and references.\n\n"
        f"Selected API:\n{json.dumps(selection, ensure_ascii=False, indent=2)}\n\n"
        f"Run directory: {run_dir}\n\n"
        f"Skill path: {skill_bundle['skill_path']}\n\n"
        f"Skill instructions:\n{skill_bundle['skill_text']}\n\n"
        f"Skill references:\n{skill_bundle['references']}\n\n"
        f"Deterministic {axis} report:\n{json.dumps(report, ensure_ascii=False, indent=2)}\n\n"
        f"Workbook snapshot:\n{workbook_snapshot_json}\n\n"
        f"Current deterministic findings only:\n{findings_json}\n"
    )


def _run_gate_provider(
    *,
    run_dir: Path,
    stage: str,
    axis: str,
    report: dict[str, Any],
    provider_settings: dict[str, Any],
    selection: dict[str, Any],
    workbook_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    if provider_settings["name"] == "none":
        return None

    provider_name = str(provider_settings["name"])
    stage_name = f"{stage}_{axis}_judge"
    prompt = _build_gate_provider_prompt(
        stage=stage,
        axis=axis,
        selection=selection,
        report=report,
        run_dir=run_dir,
        workbook_snapshot=workbook_snapshot,
    )
    provider = create_provider(provider_settings)
    write_audit_event(run_dir, {"event": "provider_start", "provider": provider_name, "stage": stage_name})
    try:
        response = provider.generate_text(prompt)
        decision = {
            "applied": False,
            "reason": "Gate provider results are advisory only in phase 1.",
            "stage": stage,
            "axis": axis,
        }
        write_stage_artifacts(
            run_dir,
            stage=stage_name,
            prompt=prompt,
            response=response,
            decision=decision,
        )
        write_audit_event(run_dir, {"event": "provider_complete", "provider": provider_name, "stage": stage_name})
        return {
            "prompt": f"llm/prompts/{stage_name}.md",
            "response": f"llm/responses/{stage_name}.json",
            "decision": f"llm/decisions/{stage_name}.json",
        }
    except RuntimeError as exc:
        decision = {
            "applied": False,
            "reason": "provider_error",
            "stage": stage,
            "axis": axis,
            "error": str(exc),
        }
        write_stage_artifacts(
            run_dir,
            stage=stage_name,
            prompt=prompt,
            response={"error": str(exc)},
            decision=decision,
        )
        write_audit_event(run_dir, {"event": "provider_error", "provider": provider_name, "stage": stage_name, "error": str(exc)})
        raise ValueError(f"{provider_name} provider failed during {stage}/{axis}: {exc}") from exc


def evaluate_approval_gate(
    run_dir: str | Path,
    *,
    provider_settings: dict[str, Any] | None = None,
    selection_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    run_path = Path(run_dir).expanduser().resolve()
    sources = _artifact_sources(run_path)
    if not sources["api_config"]:
        raise ValueError(f"api_config.json not found in run dir: {run_path}")

    manifest = load_json(sources["manifest"]) if sources["manifest"] else {}
    selection = selection_override or _selection_from_manifest(manifest)
    analysis_payload = load_json(sources["analysis"]) if sources["analysis"] else {}
    api_config = load_json(sources["api_config"])
    quality_report = evaluate_api_quality(api_config, analysis_payload)

    trust_findings = [
        _build_finding(issue, source="api_quality_gate", stage="approval", axis="trust")
        for issue in quality_report.get("issues", [])
        if _classify_issue(issue, axis_codes=TRUST_QUALITY_CODES)
    ]
    quality_findings = [
        _build_finding(issue, source="api_quality_gate", stage="approval", axis="quality")
        for issue in quality_report.get("issues", [])
        if not _classify_issue(issue, axis_codes=TRUST_QUALITY_CODES)
    ]

    source_refs = {key: str(path) if path else None for key, path in sources.items()}
    trust_report = _build_gate_report(
        run_dir=run_path,
        stage="approval",
        axis="trust",
        findings=trust_findings,
        sources=source_refs,
    )
    quality_report_payload = _build_gate_report(
        run_dir=run_path,
        stage="approval",
        axis="quality",
        findings=quality_findings,
        sources=source_refs,
    )

    provider_artifacts: dict[str, Any] = {}
    if provider_settings:
        trust_provider = _run_gate_provider(
            run_dir=run_path,
            stage="approval",
            axis="trust",
            report=trust_report,
            provider_settings=provider_settings,
            selection=selection,
        )
        quality_provider = _run_gate_provider(
            run_dir=run_path,
            stage="approval",
            axis="quality",
            report=quality_report_payload,
            provider_settings=provider_settings,
            selection=selection,
        )
        if trust_provider:
            provider_artifacts["approval_trust_llm"] = trust_provider
        if quality_provider:
            provider_artifacts["approval_quality_llm"] = quality_provider

    aggregate = _aggregate_gate_report(
        run_dir=run_path,
        stage="approval",
        trust_report=trust_report,
        quality_report=quality_report_payload,
    )
    if provider_artifacts:
        aggregate["provider_artifacts"] = provider_artifacts

    return {
        "trust": trust_report,
        "quality": quality_report_payload,
        "aggregate": aggregate,
    }


def evaluate_postcheck_gate(
    run_dir: str | Path,
    *,
    provider_settings: dict[str, Any] | None = None,
    selection_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    run_path = Path(run_dir).expanduser().resolve()
    sources = _artifact_sources(run_path)
    if not sources["api_config"]:
        raise ValueError(f"api_config.json not found in run dir: {run_path}")
    if not sources["workbook"]:
        raise ValueError(f"api_spec.xlsx not found in run dir: {run_path}")

    manifest = load_json(sources["manifest"]) if sources["manifest"] else {}
    selection = selection_override or _selection_from_manifest(manifest)
    analysis_payload = load_json(sources["analysis"]) if sources["analysis"] else {}
    api_config = load_json(sources["api_config"])
    workbook_validation = validate_api_workbook(
        sources["workbook"],
        api_config=api_config,
        analysis_payload=analysis_payload,
    )
    workbook_snapshot = _read_workbook_snapshot(sources["workbook"])

    trust_findings = [
        _build_finding(issue, source="api_workbook_validator", stage="postcheck", axis="trust")
        for issue in workbook_validation.get("issues", [])
        if _classify_issue(issue, axis_codes=POSTCHECK_TRUST_CODES)
    ]
    quality_findings = [
        _build_finding(issue, source="api_workbook_validator", stage="postcheck", axis="quality")
        for issue in workbook_validation.get("issues", [])
        if _classify_issue(issue, axis_codes=POSTCHECK_QUALITY_CODES)
    ]

    contract_trust, contract_quality = _postcheck_contract_findings(
        api_config=api_config,
        workbook_snapshot=workbook_snapshot,
    )
    trust_findings.extend(
        _build_finding(issue, source="workbook_contract", stage="postcheck", axis="trust")
        for issue in contract_trust
    )
    quality_findings.extend(
        _build_finding(issue, source="workbook_contract", stage="postcheck", axis="quality")
        for issue in contract_quality
    )

    source_refs = {key: str(path) if path else None for key, path in sources.items()}
    source_refs["workbook_snapshot"] = str(run_path / POSTCHECK_SNAPSHOT_ARTIFACT)

    trust_report = _build_gate_report(
        run_dir=run_path,
        stage="postcheck",
        axis="trust",
        findings=trust_findings,
        sources=source_refs,
        extras={"workbook_snapshot": workbook_snapshot},
    )
    quality_report_payload = _build_gate_report(
        run_dir=run_path,
        stage="postcheck",
        axis="quality",
        findings=quality_findings,
        sources=source_refs,
        extras={"workbook_snapshot": workbook_snapshot},
    )

    provider_artifacts: dict[str, Any] = {}
    if provider_settings:
        trust_provider = _run_gate_provider(
            run_dir=run_path,
            stage="postcheck",
            axis="trust",
            report=trust_report,
            provider_settings=provider_settings,
            selection=selection,
            workbook_snapshot=workbook_snapshot,
        )
        quality_provider = _run_gate_provider(
            run_dir=run_path,
            stage="postcheck",
            axis="quality",
            report=quality_report_payload,
            provider_settings=provider_settings,
            selection=selection,
            workbook_snapshot=workbook_snapshot,
        )
        if trust_provider:
            provider_artifacts["postcheck_trust_llm"] = trust_provider
        if quality_provider:
            provider_artifacts["postcheck_quality_llm"] = quality_provider

    aggregate = _aggregate_gate_report(
        run_dir=run_path,
        stage="postcheck",
        trust_report=trust_report,
        quality_report=quality_report_payload,
    )
    if provider_artifacts:
        aggregate["provider_artifacts"] = provider_artifacts

    return {
        "snapshot": workbook_snapshot,
        "trust": trust_report,
        "quality": quality_report_payload,
        "aggregate": aggregate,
    }
