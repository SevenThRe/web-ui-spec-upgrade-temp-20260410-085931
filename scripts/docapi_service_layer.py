from __future__ import annotations

import json
import mimetypes
import re
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from scripts.docapi_common import (
    ANALYSIS_ARTIFACT,
    API_CONFIG_ARTIFACT,
    EXPORT_ARTIFACT,
    MANIFEST_ARTIFACT,
    QUALITY_ARTIFACT,
    REVIEW_ARTIFACT,
    REPAIR_ARTIFACT,
    SCAN_ARTIFACT,
    SelectionResult,
    WORKBOOK_ARTIFACT,
    WORKBOOK_VALIDATION_ARTIFACT,
)
from scripts.runtime_support import resolve_config_path, resolve_user_config_path

PIPELINE_LOG_ARTIFACT = "pipeline_log.jsonl"


@dataclass(frozen=True)
class WorkspaceProfile:
    alias: str
    label: str
    back_root: str | None
    front_root: str | None
    front_repo: str | None
    back_repo: str | None
    portal_visible: bool
    is_default: bool


class GeneratePipelineError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        run_dir: str,
        artifact_root: str,
        result: dict[str, Any],
    ) -> None:
        super().__init__(message)
        self.run_dir = run_dir
        self.artifact_root = artifact_root
        self.result = result


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def iso_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sanitize_api_id(api_id: str) -> str:
    sanitized = re.sub(r"[^0-9A-Za-z]+", "_", api_id).strip("_").lower()
    return sanitized or "api"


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
    input_mode: str,
    engine: str,
    selection: SelectionResult,
    started_at: str,
    completed_at: str,
    artifacts: dict[str, str],
    warnings: Sequence[dict[str, Any]],
    provider: dict[str, Any] | None = None,
    pipeline: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    payload = {
        "input_mode": input_mode,
        "selected_api": candidate_metadata(selection.candidate),
        "selected_index": selection.selected_index,
        "started_at": started_at,
        "completed_at": completed_at,
        "artifacts": dict(artifacts),
        "warnings": list(warnings),
        "engine": engine,
    }
    if provider is not None:
        payload["provider"] = provider
    if pipeline is not None:
        payload["pipeline"] = list(pipeline)
    return payload


def package_to_relative_path(package_name: str) -> Path:
    package_name = package_name.strip().strip(".")
    if not package_name:
        raise ValueError("Package name cannot be empty.")
    normalized = package_name.replace("\\", ".").replace("/", ".")
    segments = [segment for segment in normalized.split(".") if segment]
    if not segments:
        raise ValueError(f"Invalid package value: {package_name}")
    return Path(*segments)


def resolve_path_target(raw_value: str, back_root: str | None) -> str:
    raw_path = Path(raw_value).expanduser()
    if raw_path.is_absolute():
        return str(raw_path.resolve())
    if back_root:
        return str((Path(back_root).expanduser().resolve() / raw_path).resolve())
    return str(raw_path.resolve())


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
        "evidence_roots": {
            "project": str(project_root),
            "back_root": str(back_root),
            "front_root": str(front_root) if front_root else None,
            "engine": engine,
        },
        "analysis": analysis,
    }


def run_analysis_for_candidate(
    *,
    engine: str,
    selection: SelectionResult,
    project_root: Path,
    back_root: Path,
    front_root: Path | None,
) -> dict[str, Any]:
    from scripts.analyze_code import run_analysis

    analysis_result = run_analysis(
        project=str(project_root),
        engine=engine,
        url=selection.candidate["path"],
        front_root=str(front_root) if front_root else None,
        back_root=str(back_root),
    )
    return build_analysis_payload(
        selection=selection,
        analysis=analysis_result,
        generated_at=iso_timestamp(),
        project_root=project_root,
        back_root=back_root,
        front_root=front_root,
        engine=engine,
    )


def build_validated_api_config(analysis_payload: dict[str, Any]) -> tuple[dict[str, Any], list[str], dict[str, Any]]:
    from scripts.api_config_schema import validate_api_config
    from scripts.api_quality_gate import evaluate_api_quality
    from scripts.build_api_config_from_analysis import build_api_config

    project_config_path = resolve_config_path("project_config.json")
    project_config = load_json(project_config_path) if project_config_path.exists() else {}
    api_config = build_api_config(analysis_payload, project_config)
    errors, warnings = validate_api_config(api_config)
    if errors:
        raise ValueError("Generated api_config.json is invalid: " + "; ".join(errors))
    quality_report = evaluate_api_quality(api_config, analysis_payload)
    return api_config, warnings, quality_report


def resolve_provider_settings(*, cli_provider: str | None, provider_config_path: str | None) -> dict[str, Any]:
    from scripts.provider_config import load_provider_config

    provider_config = load_provider_config(provider_config_path)
    # Portal generation stays deterministic by default. Advisory providers are opt-in.
    effective_provider = cli_provider if cli_provider is not None else "none"
    effective_provider = str(effective_provider).strip().lower()
    if effective_provider not in {"none", "ollama", "openai"}:
        raise ValueError(f"Unsupported provider '{effective_provider}'.")

    settings = {
        "name": effective_provider,
        "config_path": provider_config.get("config_path"),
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
        settings["openai"] = {
            "base_url": str(openai.get("base_url", "https://api.openai.com/v1")),
            "model": str(openai.get("model", "gpt-5.4")),
            "timeout_sec": int(openai.get("timeout_sec", 60)),
            "api_key_env": str(openai.get("api_key_env", "OPENAI_API_KEY")),
            "organization_env": str(openai.get("organization_env", "OPENAI_ORG_ID")),
            "project_env": str(openai.get("project_env", "OPENAI_PROJECT")),
        }
    return settings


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
    from scripts.providers.openai_provider import OpenAIProvider
    from scripts.providers.ollama_provider import OllamaProvider

    if provider_settings["name"] == "none":
        return [{"name": "provider", "status": "skipped", "reason": "provider=none"}], None

    prompt = _build_provider_prompt(selection, analysis_payload)
    provider_name = str(provider_settings["name"])
    if provider_name == "ollama":
        ollama_settings = provider_settings["ollama"]
        provider = OllamaProvider(
            base_url=ollama_settings["base_url"],
            model=ollama_settings["model"],
            timeout_sec=ollama_settings["timeout_sec"],
        )
    elif provider_name == "openai":
        openai_settings = provider_settings["openai"]
        provider = OpenAIProvider(
            base_url=openai_settings["base_url"],
            model=openai_settings["model"],
            timeout_sec=openai_settings["timeout_sec"],
            api_key_env=openai_settings["api_key_env"],
            organization_env=openai_settings["organization_env"],
            project_env=openai_settings["project_env"],
        )
    else:
        raise ValueError(f"Unsupported provider '{provider_name}'.")
    stage_name = "draft_enhancement"
    write_audit_event(run_dir, {"event": "provider_start", "provider": provider_name, "stage": stage_name})
    try:
        response = provider.generate_text(prompt)
    except RuntimeError as exc:
        decision = {"applied": False, "reason": "provider_error", "error": str(exc)}
        write_stage_artifacts(run_dir, stage=stage_name, prompt=prompt, response={"error": str(exc)}, decision=decision)
        write_audit_event(run_dir, {"event": "provider_error", "provider": provider_name, "error": str(exc)})
        raise ValueError(f"{provider_name} provider failed: {exc}") from exc
    decision = {
        "applied": False,
        "reason": "Deterministic api_config output is preserved and advisory response is recorded only.",
    }
    write_stage_artifacts(run_dir, stage=stage_name, prompt=prompt, response=response, decision=decision)
    write_audit_event(run_dir, {"event": "provider_complete", "provider": provider_name, "stage": stage_name})
    return [{"name": "provider", "status": "completed", "provider": provider_name}], {
        "prompt": f"llm/prompts/{stage_name}.md",
        "response": f"llm/responses/{stage_name}.json",
        "decision": f"llm/decisions/{stage_name}.json",
        "audit": "audit.jsonl",
    }


def _load_alias_payload() -> dict[str, Any]:
    alias_path = resolve_user_config_path("aliases.json")
    if not alias_path.exists():
        return {}
    return json.loads(alias_path.read_text(encoding="utf-8"))


def list_workspace_profiles(*, include_hidden: bool = False) -> list[WorkspaceProfile]:
    payload = _load_alias_payload()
    scopes = payload.get("scopes") or {}
    default_alias = str(payload.get("default_alias") or "").strip()
    workspaces: list[WorkspaceProfile] = []
    for alias_name in sorted(scopes):
        scope = scopes.get(alias_name) or {}
        roots = scope.get("roots") or {}
        gitnexus = scope.get("gitnexus") or {}
        back_root = str(roots.get("back_root") or "").strip() or None
        front_root = str(roots.get("front_root") or "").strip() or None
        portal_visible = bool(scope.get("portal_visible", True))
        if not include_hidden and not portal_visible:
            continue
        if not back_root:
            continue
        workspaces.append(
            WorkspaceProfile(
                alias=alias_name,
                label=str(scope.get("display_label") or scope.get("label") or alias_name),
                back_root=back_root,
                front_root=front_root,
                front_repo=str(gitnexus.get("front_repo") or "").strip() or None,
                back_repo=str(gitnexus.get("back_repo") or "").strip() or None,
                portal_visible=portal_visible,
                is_default=alias_name == default_alias,
            )
        )
    return workspaces


def get_workspace_profile(alias_name: str) -> WorkspaceProfile:
    for workspace in list_workspace_profiles(include_hidden=True):
        if workspace.alias == alias_name:
            return workspace
    available = ", ".join(workspace.alias for workspace in list_workspace_profiles(include_hidden=True)) or "(none)"
    raise ValueError(f"Workspace alias is not configured for server use: {alias_name}. Available aliases: {available}")


def discover_scan_candidates(
    *,
    workspace_alias: str,
    target_mode: str,
    target_value: str,
    engine: str,
    quality_gate: str,
) -> dict[str, Any]:
    from scripts.extract_api_inventory import build_scan_artifact

    workspace = get_workspace_profile(workspace_alias)
    if target_mode == "package":
        resolved_target = package_to_relative_path(target_value).as_posix()
    elif target_mode == "path":
        resolved_target = resolve_path_target(target_value, workspace.back_root)
    else:
        resolved_target = target_value
    scan_artifact = build_scan_artifact(
        target_mode=target_mode,
        target_value=target_value,
        resolved_target=resolved_target,
        back_root=workspace.back_root,
        front_root=workspace.front_root,
        output_json=str(Path.cwd() / "output" / SCAN_ARTIFACT),
        verbose=False,
    )
    ordered_candidates = order_selection_candidates(scan_artifact["candidates"])
    back_root_path = Path(scan_artifact["scan"]["roots"]["back_root"]).resolve()
    front_root_value = scan_artifact["scan"]["roots"].get("front_root")
    front_root_path = Path(front_root_value).resolve() if front_root_value else None
    project_root = resolve_analysis_project_root(back_root_path, front_root_path)
    return {
        "workspace": asdict(workspace),
        "target": {"mode": target_mode, "raw_value": target_value, "resolved_value": resolved_target},
        "scan": scan_artifact["scan"],
        "candidates": ordered_candidates,
        "warnings": scan_artifact["warnings"],
        "roots": {
            "back_root": str(back_root_path),
            "front_root": str(front_root_path) if front_root_path else None,
            "project_root": str(project_root),
        },
        "engine": engine,
        "quality_gate": quality_gate,
    }


def _select_candidate(candidates: list[dict[str, Any]], candidate_index: int) -> SelectionResult:
    if candidate_index < 1 or candidate_index > len(candidates):
        raise ValueError(f"Candidate index out of range: {candidate_index}")
    return SelectionResult(candidate=candidates[candidate_index - 1], selected_index=candidate_index)


def _collect_artifact_paths(run_dir: Path, output_root: Path, manifest: dict[str, Any]) -> dict[str, Path]:
    artifacts: dict[str, Path] = {}
    for name, relative_name in (manifest.get("artifacts") or {}).items():
        relative_value = str(relative_name).strip()
        if not relative_value:
            continue
        candidate_path = output_root / relative_value if name == "published_api_spec" else run_dir / relative_value
        if candidate_path.exists():
            artifacts[name] = candidate_path.resolve()
    for extra_name in (REVIEW_ARTIFACT, REPAIR_ARTIFACT):
        extra_path = run_dir / extra_name
        if extra_path.exists():
            artifacts[Path(extra_name).stem] = extra_path.resolve()
    return artifacts


def describe_artifact(path: Path) -> dict[str, Any]:
    content_type, _ = mimetypes.guess_type(str(path))
    return {
        "path": str(path.resolve()),
        "file_name": path.name,
        "size_bytes": path.stat().st_size,
        "content_type": content_type or "application/octet-stream",
    }


def append_pipeline_log(run_dir: Path, event: dict[str, Any]) -> None:
    payload = {"ts": iso_timestamp(), **event}
    path = run_dir / PIPELINE_LOG_ARTIFACT
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def run_generate_pipeline(
    *,
    workspace_alias: str,
    target_mode: str,
    target_value: str,
    engine: str,
    quality_gate: str,
    candidate_index: int,
    output_dir: str,
    scan_payload: dict[str, Any],
    candidates: list[dict[str, Any]],
    warnings: list[dict[str, Any]] | None = None,
    provider: str | None = None,
    provider_config: str | None = None,
) -> dict[str, Any]:
    from scripts.api_quality_gate import enforce_quality_gate
    from scripts.export_api_spec import export_api_workbook
    from scripts.generate_api_spec import build_default_output_name
    from scripts.validate_api_workbook import validate_api_workbook

    output_root = Path(output_dir).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    provider_settings = resolve_provider_settings(cli_provider=provider, provider_config_path=provider_config)
    selection = _select_candidate(candidates, candidate_index)
    started_at = iso_timestamp()
    run_dir = output_root / build_run_directory_name(started_at, selection.candidate)
    run_dir.mkdir(parents=True, exist_ok=False)
    pipeline_steps: list[dict[str, Any]] = []
    manifest_artifacts = {
        "pipeline_log": PIPELINE_LOG_ARTIFACT,
        "scan": SCAN_ARTIFACT,
    }
    validation_warnings: list[str] = []
    quality_warnings: list[str] = []
    export_warnings: list[str] = []
    export_payload: dict[str, Any] = {"status": "not_started"}
    analysis_payload: dict[str, Any] = {}
    api_config: dict[str, Any] = {}
    quality_report: dict[str, Any] = {}

    append_pipeline_log(
        run_dir,
        {
            "event": "pipeline_started",
            "workspace_alias": workspace_alias,
            "target_mode": target_mode,
            "target_value": target_value,
            "engine": engine,
            "quality_gate": quality_gate,
            "provider": provider_settings["name"],
            "selected_candidate": candidate_metadata(selection.candidate),
            "artifact_root": str(output_root),
        },
    )
    try:
        write_json(run_dir / SCAN_ARTIFACT, scan_payload)
        pipeline_steps.append({"name": "scan", "status": "completed"})
        append_pipeline_log(run_dir, {"event": "stage_completed", "stage": "scan"})

        roots = scan_payload.get("roots") or {}
        back_root = Path(str(roots.get("back_root"))).resolve()
        front_root_value = roots.get("front_root")
        front_root = Path(str(front_root_value)).resolve() if front_root_value else None
        project_root = resolve_analysis_project_root(back_root, front_root)

        append_pipeline_log(
            run_dir,
            {
                "event": "stage_started",
                "stage": "analysis",
                "back_root": str(back_root),
                "front_root": str(front_root) if front_root else None,
                "project_root": str(project_root),
            },
        )
        analysis_payload = run_analysis_for_candidate(
            engine=engine,
            selection=selection,
            project_root=project_root,
            back_root=back_root,
            front_root=front_root,
        )
        write_json(run_dir / ANALYSIS_ARTIFACT, analysis_payload)
        manifest_artifacts["analysis"] = ANALYSIS_ARTIFACT
        pipeline_steps.append({"name": "analysis", "status": "completed"})
        append_pipeline_log(run_dir, {"event": "stage_completed", "stage": "analysis"})

        append_pipeline_log(run_dir, {"event": "stage_started", "stage": "draft"})
        api_config, validation_warnings, quality_report = build_validated_api_config(analysis_payload)
        write_json(run_dir / API_CONFIG_ARTIFACT, api_config)
        write_json(run_dir / QUALITY_ARTIFACT, quality_report)
        manifest_artifacts["api_config"] = API_CONFIG_ARTIFACT
        manifest_artifacts["quality_report"] = QUALITY_ARTIFACT
        quality_warnings = enforce_quality_gate(quality_report, mode=quality_gate)
        pipeline_steps.append({"name": "draft", "status": "completed"})
        pipeline_steps.append({"name": "quality_gate", "status": "completed", "mode": quality_gate})
        append_pipeline_log(
            run_dir,
            {
                "event": "stage_completed",
                "stage": "draft",
                "quality_status": quality_report.get("status"),
                "quality_score": quality_report.get("score"),
                "validation_warnings": validation_warnings,
                "quality_warnings": quality_warnings,
            },
        )

        append_pipeline_log(
            run_dir,
            {"event": "stage_started", "stage": "provider", "provider": provider_settings["name"]},
        )
        provider_steps, provider_artifacts = run_provider_stage(
            run_dir=run_dir,
            selection=selection,
            analysis_payload=analysis_payload,
            provider_settings=provider_settings,
        )
        pipeline_steps.extend(provider_steps)
        if provider_artifacts:
            manifest_artifacts.update(
                {
                    "llm_prompt": provider_artifacts["prompt"],
                    "llm_response": provider_artifacts["response"],
                    "llm_decision": provider_artifacts["decision"],
                    "audit": provider_artifacts["audit"],
                }
            )
        append_pipeline_log(run_dir, {"event": "stage_completed", "stage": "provider"})

        export_started = iso_timestamp()
        append_pipeline_log(run_dir, {"event": "stage_started", "stage": "export"})
        try:
            export_meta = export_api_workbook(str(run_dir / API_CONFIG_ARTIFACT), output_path=str(run_dir / WORKBOOK_ARTIFACT))
            workbook_validation = validate_api_workbook(run_dir / WORKBOOK_ARTIFACT, api_config=api_config, analysis_payload=analysis_payload)
            write_json(run_dir / WORKBOOK_VALIDATION_ARTIFACT, workbook_validation)
            published_name = str(export_meta.get("published_file_name") or Path(build_default_output_name(api_config)).name)
            published_path = output_root / published_name
            shutil.copy2(run_dir / WORKBOOK_ARTIFACT, published_path)
            export_payload = {
                **export_meta,
                "published_output_path": str(published_path),
                "status": "completed",
                "started_at": export_started,
                "completed_at": iso_timestamp(),
            }
            write_json(run_dir / EXPORT_ARTIFACT, export_payload)
            manifest_artifacts["api_spec"] = WORKBOOK_ARTIFACT
            manifest_artifacts["export"] = EXPORT_ARTIFACT
            manifest_artifacts["workbook_validation"] = WORKBOOK_VALIDATION_ARTIFACT
            manifest_artifacts["published_api_spec"] = published_name
            pipeline_steps.append({"name": "export", "status": "completed"})
            pipeline_steps.append({"name": "workbook_validation", "status": workbook_validation["status"]})
            append_pipeline_log(
                run_dir,
                {
                    "event": "stage_completed",
                    "stage": "export",
                    "published_output_path": str(published_path),
                    "workbook_validation_status": workbook_validation["status"],
                },
            )
        except Exception as exc:
            export_payload = {
                "status": "failed",
                "error": str(exc),
                "started_at": export_started,
                "completed_at": iso_timestamp(),
            }
            write_json(run_dir / EXPORT_ARTIFACT, export_payload)
            manifest_artifacts["export"] = EXPORT_ARTIFACT
            pipeline_steps.append({"name": "export", "status": "failed", "error": str(exc)})
            export_warnings.append(str(exc))
            append_pipeline_log(run_dir, {"event": "stage_failed", "stage": "export", "error": str(exc)})
    except Exception as exc:
        append_pipeline_log(run_dir, {"event": "pipeline_failed", "error": str(exc)})
        pipeline_steps.append({"name": "pipeline", "status": "failed", "error": str(exc)})
        manifest_warnings = list(warnings or [])
        manifest_warnings.extend({"code": "api_config_warning", "message": item} for item in validation_warnings)
        manifest_warnings.extend({"code": "quality_warning", "message": item} for item in quality_warnings)
        manifest_warnings.extend({"code": "export_warning", "message": item} for item in export_warnings)
        manifest = build_manifest(
            input_mode=target_mode,
            engine=engine,
            selection=selection,
            started_at=started_at,
            completed_at=iso_timestamp(),
            artifacts=manifest_artifacts,
            warnings=manifest_warnings,
            provider=provider_settings,
            pipeline=pipeline_steps,
        )
        write_json(run_dir / MANIFEST_ARTIFACT, manifest)
        indexed_artifacts = _collect_artifact_paths(run_dir, output_root, manifest)
        artifact_descriptions = {name: describe_artifact(path) for name, path in indexed_artifacts.items()}
        failure_result = {
            "workspace": asdict(get_workspace_profile(workspace_alias)),
            "run_dir": str(run_dir),
            "artifact_root": str(output_root),
            "selected_candidate": candidate_metadata(selection.candidate),
            "selected_index": candidate_index,
            "manifest": manifest,
            "analysis": analysis_payload,
            "api_config": api_config,
            "quality_report": quality_report,
            "export": export_payload,
            "warnings": manifest_warnings,
            "artifacts": artifact_descriptions,
        }
        raise GeneratePipelineError(
            str(exc),
            run_dir=str(run_dir),
            artifact_root=str(output_root),
            result=failure_result,
        ) from exc

    manifest_warnings = list(warnings or [])
    manifest_warnings.extend({"code": "api_config_warning", "message": item} for item in validation_warnings)
    manifest_warnings.extend({"code": "quality_warning", "message": item} for item in quality_warnings)
    manifest_warnings.extend({"code": "export_warning", "message": item} for item in export_warnings)
    manifest = build_manifest(
        input_mode=target_mode,
        engine=engine,
        selection=selection,
        started_at=started_at,
        completed_at=iso_timestamp(),
        artifacts=manifest_artifacts,
        warnings=manifest_warnings,
        provider=provider_settings,
        pipeline=pipeline_steps,
    )
    write_json(run_dir / MANIFEST_ARTIFACT, manifest)
    append_pipeline_log(run_dir, {"event": "pipeline_completed", "warnings": manifest_warnings})

    indexed_artifacts = _collect_artifact_paths(run_dir, output_root, manifest)
    artifact_descriptions = {name: describe_artifact(path) for name, path in indexed_artifacts.items()}
    return {
        "workspace": asdict(get_workspace_profile(workspace_alias)),
        "run_dir": str(run_dir),
        "artifact_root": str(output_root),
        "selected_candidate": candidate_metadata(selection.candidate),
        "selected_index": candidate_index,
        "manifest": manifest,
        "analysis": analysis_payload,
        "api_config": api_config,
        "quality_report": quality_report,
        "export": export_payload,
        "warnings": manifest_warnings,
        "artifacts": artifact_descriptions,
    }
