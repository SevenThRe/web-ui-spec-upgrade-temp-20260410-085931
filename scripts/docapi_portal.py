from __future__ import annotations

import ipaddress
import os
import re
import socket
import threading
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.responses import FileResponse, JSONResponse

from scripts.docapi_cli import (
    build_capability_matrix,
    build_doctor_report,
    find_candidate_roots,
    infer_target_mode,
    load_aliases_config_or_default,
    normalize_optional_path,
    write_aliases_config,
)
from scripts.docapi_common import REPAIR_ARTIFACT, REVIEW_ARTIFACT, WORKBOOK_VALIDATION_ARTIFACT
from scripts.docapi_portal_store import ArtifactRecord, FeedbackRecord, PortalStore, TaskRecord, utc_now_iso
from scripts.docapi_service_layer import (
    GeneratePipelineError,
    describe_artifact,
    WorkspaceProfile,
    discover_scan_candidates,
    get_workspace_profile,
    list_workspace_profiles,
    run_generate_pipeline,
)
from scripts.runtime_support import resolve_docapi_home, resolve_user_config_path


def _static_path() -> Path:
    return Path(__file__).resolve().with_name("static")


def _portal_ui_path() -> Path:
    return _static_path() / "portal-ui"


def summarize_warnings(payload: list[dict[str, Any]]) -> str | None:
    if not payload:
        return None
    return "; ".join(str(item.get("message") or item.get("code") or "warning") for item in payload[:5])


def resolve_ui_locale(request: Request) -> tuple[str, str]:
    _ = request
    return "zh", "zh-CN"


def _normalize_workspace_alias(alias_name: str) -> str:
    alias = alias_name.strip()
    if not alias:
        raise ValueError("Workspace alias cannot be empty.")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", alias):
        raise ValueError("Workspace alias can only use letters, numbers, dot, underscore, or dash.")
    return alias


def _normalize_existing_dir(value: str | None, *, field_name: str, required: bool) -> str | None:
    normalized = normalize_optional_path(value)
    if not normalized:
        if required:
            raise ValueError(f"{field_name} is required.")
        return None

    path = Path(normalized).expanduser()
    if not path.is_absolute():
        raise ValueError(f"{field_name} must be an absolute path on the server host.")

    resolved = path.resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise ValueError(f"{field_name} does not exist on the server host: {resolved}")
    return str(resolved)


def _slugify_alias(value: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-._").lower()
    return normalized or "workspace"


def _is_front_root_candidate(path: Path) -> bool:
    if not path.exists() or not path.is_dir():
        return False
    if (path / "main" / "java").exists():
        return False
    parent = path.parent
    if (parent / "package.json").exists() or (parent / "vite.config.ts").exists() or (parent / "vite.config.js").exists():
        return True
    return any(
        (path / name).exists()
        for name in ("main.ts", "main.tsx", "main.js", "main.jsx", "App.vue", "app.ts", "app.tsx", "pages", "components")
    )


def _resolve_front_root_near(back_root: Path) -> tuple[Path | None, Path]:
    project_root = back_root.parent.parent.parent
    allow_group_level_pairing = project_root.parent.name.lower() in {"back", "backend"}
    nearby_roots = [
        project_root.parent / "front" / "src",
        project_root.parent / "front" / "front" / "src",
        project_root.parent / "frontend" / "src",
        project_root.parent / "web" / "src",
        project_root / "src",
        project_root.parent / "src",
    ]
    if allow_group_level_pairing:
        nearby_roots.extend(
            [
                project_root.parent.parent / "front" / "src",
                project_root.parent.parent / "front" / "front" / "src",
                project_root.parent.parent / "frontend" / "src",
                project_root.parent.parent / "web" / "src",
            ]
        )
    for candidate in nearby_roots:
        if _is_front_root_candidate(candidate):
            common_root = Path(os.path.commonpath([str(project_root), str(candidate)])).resolve()
            bundle_root = common_root
            if bundle_root.name.lower() in {"back", "backend", "front", "frontend", "web"} and bundle_root.parent != bundle_root:
                bundle_root = bundle_root.parent.resolve()
            return candidate.resolve(), bundle_root.resolve()
    return None, project_root.resolve()


def _iter_search_bases() -> list[Path]:
    candidates = [
        Path.cwd(),
        Path.cwd().parent,
        resolve_docapi_home().parent,
        Path.home() / "Desktop",
        Path.home() / "WorkSpace",
        Path.home() / "workspace",
    ]
    deduped: list[Path] = []
    seen: set[Path] = set()
    for raw in candidates:
        try:
            path = raw.expanduser().resolve()
        except OSError:
            continue
        if not path.exists() or not path.is_dir() or path in seen:
            continue
        seen.add(path)
        deduped.append(path)
    return deduped


def _iter_backend_project_roots(base_dir: Path, *, max_depth: int) -> list[Path]:
    results: list[Path] = []
    skip_names = {".git", ".hg", ".svn", "node_modules", "dist", "build", ".venv", "__pycache__"}
    for current, dirnames, _ in os.walk(base_dir):
        current_path = Path(current)
        try:
            depth = len(current_path.relative_to(base_dir).parts)
        except ValueError:
            depth = max_depth + 1
        if depth > max_depth:
            dirnames[:] = []
            continue
        dirnames[:] = [name for name in dirnames if name not in skip_names and not name.startswith(".")]
        java_root = current_path / "src" / "main" / "java"
        if java_root.exists() and java_root.is_dir():
            results.append(current_path.resolve())
            dirnames[:] = []
    return results


def discover_workspace_candidates(*, max_results: int = 8) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    seen_back_roots: set[str] = set()
    alias_payload = load_aliases_config_or_default()
    existing_aliases = set((alias_payload.get("scopes") or {}).keys())

    for base_dir in _iter_search_bases():
        for project_root in _iter_backend_project_roots(base_dir, max_depth=4):
            back_root = (project_root / "src" / "main" / "java").resolve()
            back_root_key = str(back_root)
            if back_root_key in seen_back_roots:
                continue
            seen_back_roots.add(back_root_key)

            front_root, bundle_root = _resolve_front_root_near(back_root)
            alias_seed = bundle_root.name if bundle_root.name and bundle_root.name != project_root.name else project_root.name
            alias_name = _slugify_alias(alias_seed)
            if alias_name in existing_aliases:
                alias_name = _slugify_alias(f"{alias_seed}-{len(items) + 1}")

            score = 2
            if front_root:
                score += 2
            if bundle_root != project_root:
                score += 1

            items.append(
                {
                    "alias_name": alias_name,
                    "label": bundle_root.name or project_root.name,
                    "project_root": str(bundle_root),
                    "back_root": str(back_root),
                    "front_root": str(front_root) if front_root else None,
                    "has_front_root": bool(front_root),
                    "source_base": str(base_dir),
                    "score": score,
                }
            )

    items.sort(key=lambda item: (-int(item["score"]), len(str(item["project_root"])), str(item["label"]).lower()))
    return items[:max_results]


def portal_setup_snapshot() -> dict[str, Any]:
    alias_payload = load_aliases_config_or_default()
    guessed_roots = find_candidate_roots()
    visible_workspaces = list_workspace_profiles()
    all_workspaces = list_workspace_profiles(include_hidden=True)
    return {
        "docapi_home": str(resolve_docapi_home()),
        "alias_config_path": str(resolve_user_config_path("aliases.json")),
        "default_alias": str(alias_payload.get("default_alias") or "").strip() or None,
        "suggested_back_root": guessed_roots.get("back_root"),
        "suggested_front_root": guessed_roots.get("front_root"),
        "visible_workspace_count": len(visible_workspaces),
        "hidden_workspace_count": max(0, len(all_workspaces) - len(visible_workspaces)),
        "has_visible_workspaces": bool(visible_workspaces),
        "detected_projects": discover_workspace_candidates(),
    }


def create_or_update_workspace_alias(
    *,
    alias_name: str,
    label: str | None,
    back_root: str,
    front_root: str | None,
    front_repo: str | None,
    back_repo: str | None,
    portal_visible: bool,
    set_default: bool,
) -> dict[str, Any]:
    normalized_alias = _normalize_workspace_alias(alias_name)
    normalized_label = str(label or "").strip() or normalized_alias
    normalized_back_root = _normalize_existing_dir(back_root, field_name="Backend root", required=True)
    normalized_front_root = _normalize_existing_dir(front_root, field_name="Frontend root", required=False)
    normalized_front_repo = str(front_repo or "").strip()
    normalized_back_repo = str(back_repo or "").strip()

    aliases_payload = load_aliases_config_or_default()
    alias_exists = normalized_alias in (aliases_payload.get("scopes") or {})
    scopes = aliases_payload.setdefault("scopes", {})
    existing_scope = dict(scopes.get(normalized_alias) or {})
    existing_scope["roots"] = {
        "back_root": normalized_back_root or "",
        "front_root": normalized_front_root or "",
    }
    existing_scope["gitnexus"] = {
        "front_repo": normalized_front_repo,
        "back_repo": normalized_back_repo,
    }
    existing_scope["display_label"] = normalized_label
    existing_scope["portal_visible"] = bool(portal_visible)
    scopes[normalized_alias] = existing_scope

    current_default = str(aliases_payload.get("default_alias") or "").strip()
    if set_default or not current_default:
        aliases_payload["default_alias"] = normalized_alias

    alias_path = write_aliases_config(aliases_payload)
    workspace = get_workspace_profile(normalized_alias)
    return {
        "workspace": serialize_workspace(workspace),
        "alias_config_path": str(alias_path),
        "created": not alias_exists,
        "default_alias": str(aliases_payload.get("default_alias") or "").strip() or None,
    }


def update_workspace_alias(
    *,
    alias_name: str,
    label: str | None = None,
    back_root: str | None = None,
    front_root: str | None = None,
    front_repo: str | None = None,
    back_repo: str | None = None,
    portal_visible: bool | None = None,
    set_default: bool = False,
) -> dict[str, Any]:
    normalized_alias = _normalize_workspace_alias(alias_name)
    aliases_payload = load_aliases_config_or_default()
    scopes = aliases_payload.setdefault("scopes", {})
    if normalized_alias not in scopes:
        available = ", ".join(sorted(scopes)) if scopes else "(none)"
        raise ValueError(f"Workspace alias is not configured for server use: {normalized_alias}. Available aliases: {available}")

    scope_payload = dict(scopes.get(normalized_alias) or {})
    roots_payload = dict(scope_payload.get("roots") or {})
    gitnexus_payload = dict(scope_payload.get("gitnexus") or {})

    if label is not None:
        normalized_label = str(label).strip() or normalized_alias
        scope_payload["display_label"] = normalized_label

    if back_root is not None:
        roots_payload["back_root"] = _normalize_existing_dir(back_root, field_name="Backend root", required=True) or ""
    if front_root is not None:
        roots_payload["front_root"] = _normalize_existing_dir(front_root, field_name="Frontend root", required=False) or ""

    effective_back_root = str(roots_payload.get("back_root") or "").strip()
    if not effective_back_root:
        raise ValueError("Backend root is required.")

    if front_repo is not None:
        gitnexus_payload["front_repo"] = str(front_repo).strip()
    if back_repo is not None:
        gitnexus_payload["back_repo"] = str(back_repo).strip()
    if portal_visible is not None:
        scope_payload["portal_visible"] = bool(portal_visible)

    scope_payload["roots"] = roots_payload
    scope_payload["gitnexus"] = gitnexus_payload
    if not scope_payload.get("display_label"):
        scope_payload["display_label"] = normalized_alias
    if "portal_visible" not in scope_payload:
        scope_payload["portal_visible"] = True

    scopes[normalized_alias] = scope_payload
    current_default = str(aliases_payload.get("default_alias") or "").strip()
    if set_default or not current_default:
        aliases_payload["default_alias"] = normalized_alias

    alias_path = write_aliases_config(aliases_payload)
    workspace = get_workspace_profile(normalized_alias)
    return {
        "workspace": serialize_workspace(workspace),
        "alias_config_path": str(alias_path),
        "created": False,
        "default_alias": str(aliases_payload.get("default_alias") or "").strip() or None,
    }


def normalize_portal_target(target_mode: str, target_value: str) -> tuple[str, str]:
    normalized_value = str(target_value or "").strip()
    if not normalized_value:
        raise ValueError("Target value cannot be empty.")

    requested_mode = str(target_mode or "").strip().lower()
    effective_mode = infer_target_mode(normalized_value) if requested_mode in {"", "auto"} else requested_mode
    if effective_mode not in {"api", "package", "path"}:
        raise ValueError(f"Unsupported target mode: {target_mode}")

    if effective_mode == "api":
        from scripts.extract_api_inventory import normalize_api_path

        normalized_value = normalize_api_path(normalized_value)

    return effective_mode, normalized_value


def _is_usable_ipv4(host: str) -> bool:
    try:
        address = ipaddress.IPv4Address(host)
    except ipaddress.AddressValueError:
        return False
    return not (
        address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_unspecified
    )


def _detect_primary_ipv4() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            host = str(sock.getsockname()[0])
    except OSError:
        return None
    return host if _is_usable_ipv4(host) else None


def detect_local_ipv4s() -> list[str]:
    primary = _detect_primary_ipv4()
    if primary:
        return [primary]

    addresses: set[str] = set()
    try:
        hostname = socket.gethostname()
        for family, _, _, _, sockaddr in socket.getaddrinfo(hostname, None, socket.AF_INET):
            if family != socket.AF_INET:
                continue
            host = str(sockaddr[0])
            if _is_usable_ipv4(host):
                addresses.add(host)
    except OSError:
        return []
    return sorted(addresses)


def build_access_urls(*, request: Request, display_port: int) -> list[str]:
    scheme = request.url.scheme or "http"
    current_host = request.url.hostname or "127.0.0.1"
    urls = [f"{scheme}://{current_host}:{display_port}"]
    for address in detect_local_ipv4s():
        urls.append(f"{scheme}://{address}:{display_port}")
    deduped: list[str] = []
    seen: set[str] = set()
    for item in urls:
        if item in seen:
            continue
        seen.add(item)
        deduped.append(item)
    return deduped


def summarize_task_stage(task: TaskRecord) -> str:
    if task.task_kind == "scan":
        mapping = {
            "queued": "Queued for scan",
            "running": "Scanning workspace",
            "completed": "Ready for candidate selection",
            "failed": "Scan failed",
            "expired": "Scan archived",
            "cancelled": "Scan cancelled",
        }
        return mapping.get(task.status, task.status)
    mapping = {
        "queued": "Queued for generation",
        "running": "Generating artifacts",
        "completed": "Artifacts ready",
        "failed": "Generation failed",
        "expired": "Artifacts expired",
        "cancelled": "Generation cancelled",
    }
    return mapping.get(task.status, task.status)


def build_task_progress(task: TaskRecord, child_tasks: list[TaskRecord], artifact_count: int) -> list[dict[str, str]]:
    latest_child = child_tasks[-1] if child_tasks else None
    if task.task_kind == "scan":
        return [
            {"name": "Submitted", "status": "done"},
            {
                "name": "Scan",
                "status": "error"
                if task.status == "failed"
                else ("current" if task.status in {"queued", "running"} else "done"),
            },
            {
                "name": "Candidate",
                "status": "done" if latest_child else ("ready" if task.status == "completed" else "pending"),
            },
            {
                "name": "Generate",
                "status": "done"
                if latest_child and latest_child.status == "completed"
                else (
                    "error"
                    if latest_child and latest_child.status == "failed"
                    else ("current" if latest_child and latest_child.status in {"queued", "running"} else "pending")
                ),
            },
            {
                "name": "Download",
                "status": "done"
                if latest_child and latest_child.status == "completed" and artifact_count > 0
                else ("expired" if latest_child and latest_child.status == "expired" else "pending"),
            },
        ]
    return [
        {"name": "Selected", "status": "done"},
        {
            "name": "Generate",
            "status": "error"
            if task.status == "failed"
            else ("current" if task.status in {"queued", "running"} else "done"),
        },
        {
            "name": "Artifacts",
            "status": "done"
            if task.status == "completed" and artifact_count > 0
            else ("expired" if task.status == "expired" else "pending"),
        },
        {"name": "History", "status": "done"},
    ]


def serialize_workspace(workspace: WorkspaceProfile) -> dict[str, Any]:
    return asdict(workspace)


def serialize_artifact(artifact: ArtifactRecord) -> dict[str, Any]:
    return {
        "id": artifact.id,
        "task_id": artifact.task_id,
        "artifact_name": artifact.artifact_name,
        "file_name": artifact.file_name,
        "content_type": artifact.content_type,
        "size_bytes": artifact.size_bytes,
        "available": artifact.available,
        "retained": artifact.retained,
        "expires_at": artifact.expires_at,
        "created_at": artifact.created_at,
        "download_url": f"/artifacts/{artifact.task_id}/{artifact.artifact_name}",
    }


def serialize_feedback(feedback: FeedbackRecord) -> dict[str, Any]:
    return {
        "id": feedback.id,
        "task_id": feedback.task_id,
        "category": feedback.category,
        "severity": feedback.severity,
        "summary": feedback.summary,
        "detail": feedback.detail,
        "created_at": feedback.created_at,
    }


def serialize_task(store: PortalStore, task: TaskRecord, *, include_detail: bool) -> dict[str, Any]:
    child_tasks = store.list_child_tasks(task.id)
    artifacts = store.list_artifacts(task.id)
    payload = {
        "id": task.id,
        "uid": task.public_uid,
        "task_kind": task.task_kind,
        "status": task.status,
        "task_stage": summarize_task_stage(task),
        "is_active": task.is_active,
        "workspace_alias": task.workspace_alias,
        "workspace_label": task.workspace_label,
        "target_mode": task.target_mode,
        "target_value": task.target_value,
        "engine": task.engine,
        "quality_gate": task.quality_gate,
        "retain_artifacts": task.retain_artifacts,
        "parent_task_id": task.parent_task_id,
        "parent_task_uid": store.get_task(task.parent_task_id).public_uid if task.parent_task_id and store.get_task(task.parent_task_id) else None,
        "selected_candidate_index": task.selected_candidate_index,
        "selected_candidate": task.selected_candidate,
        "scan_candidates": task.scan_candidates,
        "candidate_count": len(task.scan_candidates),
        "result": task.result,
        "warning_summary": task.warning_summary,
        "error_summary": task.error_summary,
        "run_dir": task.run_dir,
        "artifact_root": task.artifact_root,
        "created_at": task.created_at,
        "started_at": task.started_at,
        "completed_at": task.completed_at,
        "expires_at": task.expires_at,
        "updated_at": task.updated_at,
        "artifact_count": len(artifacts),
        "progress_steps": build_task_progress(task, child_tasks, len(artifacts)),
    }
    if include_detail:
        payload["artifacts"] = [serialize_artifact(item) for item in artifacts]
        payload["child_tasks"] = [serialize_task(store, item, include_detail=False) for item in child_tasks]
        payload["review_report"] = task.result.get("review_report")
        payload["repair_report"] = task.result.get("repair_report")
        payload["workbook_validation_report"] = task.result.get("workbook_validation_report")
        payload["feedback_items"] = [serialize_feedback(item) for item in store.list_feedback(task.id)]
    return payload


def portal_summary(*, request: Request, runtime: "PortalRuntime", display_port: int) -> dict[str, Any]:
    status_counts = runtime.store.count_tasks_by_status()
    doctor_report = build_doctor_report()
    ui_language, locale = resolve_ui_locale(request)
    return {
        "access_urls": build_access_urls(request=request, display_port=display_port),
        "workspaces": [serialize_workspace(item) for item in list_workspace_profiles()],
        "recent_tasks": [serialize_task(runtime.store, item, include_detail=False) for item in runtime.store.list_tasks(limit=8)],
        "status_counts": status_counts,
        "queue_depth": status_counts.get("queued", 0),
        "doctor_status": doctor_report["status"],
        "time": utc_now_iso(),
        "ui_language": ui_language,
        "locale": locale,
    }


def spa_shell_response(request: Request) -> HTMLResponse | FileResponse:
    index_path = _portal_ui_path() / "index.html"
    ui_language, locale = resolve_ui_locale(request)
    if index_path.exists():
        return FileResponse(
            path=str(index_path),
            media_type="text/html",
            headers={"Content-Language": locale, "X-DocAPI-UI-Language": ui_language},
        )
    return HTMLResponse(
        """
        <!doctype html>
        <html lang="en">
          <head>
            <meta charset="utf-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1" />
            <title>DocAPI Portal</title>
            <style>
              body { font-family: ui-sans-serif, system-ui, sans-serif; margin: 0; padding: 32px; background: #f4efe5; color: #111111; }
              main { max-width: 720px; margin: 0 auto; padding: 32px; border-radius: 24px; background: rgba(255,255,255,0.7); border: 1px solid rgba(0,0,0,0.08); }
              code { background: rgba(0,0,0,0.06); padding: 2px 6px; border-radius: 8px; }
            </style>
          </head>
          <body>
            <main>
              <h1>DocAPI portal frontend is not built yet.</h1>
              <p>Run <code>npm run build</code> inside <code>portal-web</code> to publish the SPA into <code>scripts/static/portal-ui</code>.</p>
            </main>
          </body>
        </html>
        """,
        headers={"Content-Language": locale, "X-DocAPI-UI-Language": ui_language},
    )


class CreateTaskRequest(BaseModel):
    workspace_alias: str = Field(..., min_length=1)
    target_mode: str = Field(default="auto", min_length=1)
    target_value: str = Field(..., min_length=1)
    engine: str = Field(default="heuristic", min_length=1)
    quality_gate: str = Field(default="report", min_length=1)
    retain_artifacts: bool = True


class GenerateTaskRequest(BaseModel):
    candidate_index: int = Field(..., ge=1)
    retain_artifacts: bool = True


class FeedbackCreateRequest(BaseModel):
    category: str = Field(..., min_length=1)
    severity: str = Field(..., min_length=1)
    summary: str = Field(..., min_length=1)
    detail: str | None = None


class WorkspaceInitRequest(BaseModel):
    alias_name: str = Field(..., min_length=1)
    label: str | None = None
    back_root: str = Field(..., min_length=1)
    front_root: str | None = None
    front_repo: str | None = None
    back_repo: str | None = None
    portal_visible: bool = True
    set_default: bool = True


class WorkspaceUpdateRequest(BaseModel):
    label: str | None = None
    back_root: str | None = None
    front_root: str | None = None
    front_repo: str | None = None
    back_repo: str | None = None
    portal_visible: bool | None = None
    set_default: bool = False


class PurgeTasksRequest(BaseModel):
    statuses: list[str] = Field(default_factory=lambda: ["failed", "expired", "cancelled"])


class PortalRuntime:
    def __init__(
        self,
        *,
        state_dir: str | Path,
        artifact_ttl_seconds: int = 0,
        poll_interval_seconds: float = 1.0,
    ) -> None:
        self.state_dir = Path(state_dir).expanduser().resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.artifact_ttl_seconds = max(0, int(artifact_ttl_seconds))
        self.poll_interval_seconds = max(0.25, float(poll_interval_seconds))
        self.store = PortalStore(self.state_dir / "portal.sqlite3")
        self.artifact_root = self.state_dir / "artifacts"
        self.artifact_root.mkdir(parents=True, exist_ok=True)
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._worker_loop, name="docapi-portal-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            processed = self.run_next_task_once()
            self.cleanup_once()
            if not processed:
                self._stop_event.wait(self.poll_interval_seconds)

    def _expires_at_iso(self) -> str | None:
        if self.artifact_ttl_seconds <= 0:
            return None
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=self.artifact_ttl_seconds)
        return expires_at.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    def run_next_task_once(self) -> bool:
        task = self.store.claim_next_task()
        if task is None:
            return False
        try:
            if task.task_kind == "scan":
                result = discover_scan_candidates(
                    workspace_alias=task.workspace_alias,
                    target_mode=task.target_mode,
                    target_value=task.target_value,
                    engine=task.engine,
                    quality_gate=task.quality_gate,
                )
                self.store.complete_scan_task(
                    task.id,
                    result=result,
                    scan_candidates=result["candidates"],
                    warning_summary=summarize_warnings(result["warnings"]),
                )
            elif task.task_kind == "generate":
                parent_task = self.store.get_task(task.parent_task_id or 0)
                if parent_task is None:
                    raise ValueError("Parent scan task is missing.")
                result = run_generate_pipeline(
                    workspace_alias=task.workspace_alias,
                    target_mode=task.target_mode,
                    target_value=task.target_value,
                    engine=task.engine,
                    quality_gate=task.quality_gate,
                    candidate_index=task.selected_candidate_index or 1,
                    output_dir=str(self.artifact_root / f"task-{task.id}"),
                    scan_payload=parent_task.result.get("scan") or {},
                    candidates=parent_task.scan_candidates,
                    warnings=parent_task.result.get("warnings") or [],
                )
                self.store.complete_generate_task(
                    task.id,
                    result=result,
                    warning_summary=summarize_warnings(result.get("warnings") or []),
                    run_dir=result["run_dir"],
                    artifact_root=result["artifact_root"],
                    expires_at=None if task.retain_artifacts else self._expires_at_iso(),
                    artifacts=result["artifacts"],
                    retain_artifacts=task.retain_artifacts,
                )
            else:
                raise ValueError(f"Unsupported task kind: {task.task_kind}")
        except GeneratePipelineError as exc:
            self.store.fail_task(
                task.id,
                str(exc),
                result=exc.result,
                warning_summary=summarize_warnings(exc.result.get("warnings") or []),
                run_dir=exc.run_dir,
                artifact_root=exc.artifact_root,
                artifacts=exc.result.get("artifacts") or {},
                retain_artifacts=task.retain_artifacts,
            )
        except Exception as exc:
            self.store.fail_task(task.id, str(exc))
        return True

    def cleanup_once(self) -> list[int]:
        return self.store.expire_due_tasks()


def create_portal_app(
    *,
    state_dir: str | Path | None = None,
    artifact_ttl_seconds: int = 0,
    start_worker: bool = True,
    display_port: int = 7777,
) -> FastAPI:
    portal_state_dir = Path(state_dir or (resolve_docapi_home() / "portal")).expanduser().resolve()
    runtime = PortalRuntime(
        state_dir=portal_state_dir,
        artifact_ttl_seconds=artifact_ttl_seconds,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if start_worker:
            runtime.start()
        try:
            yield
        finally:
            runtime.stop()

    app = FastAPI(title="DocAPI Portal", version="0.1.4", lifespan=lifespan)
    app.state.portal_runtime = runtime
    app.state.portal_display_port = display_port
    app.mount("/static", StaticFiles(directory=str(_static_path())), name="static")

    def require_task(task_ref: str | int) -> TaskRecord:
        task: TaskRecord | None = None
        if isinstance(task_ref, int) or str(task_ref).isdigit():
            task = runtime.store.get_task(int(task_ref))
        if task is None:
            task = runtime.store.get_task_by_uid(str(task_ref))
        if task is None:
            raise HTTPException(status_code=404, detail=f"Task not found: {task_ref}")
        return task

    @app.get("/api/portal/summary")
    def get_portal_summary(request: Request) -> dict[str, Any]:
        return portal_summary(request=request, runtime=runtime, display_port=display_port)

    @app.get("/api/portal/workspaces")
    def get_portal_workspaces() -> list[dict[str, Any]]:
        return [serialize_workspace(item) for item in list_workspace_profiles()]

    @app.get("/api/portal/setup")
    def get_portal_setup() -> dict[str, Any]:
        return portal_setup_snapshot()

    @app.get("/api/portal/capabilities")
    def get_portal_capabilities(request: Request) -> dict[str, Any]:
        ui_language, locale = resolve_ui_locale(request)
        return {
            **build_capability_matrix(),
            "ui_language": ui_language,
            "locale": locale,
        }

    @app.post("/api/portal/workspaces/init", status_code=201)
    def init_portal_workspace(payload: WorkspaceInitRequest) -> dict[str, Any]:
        try:
            return create_or_update_workspace_alias(
                alias_name=payload.alias_name,
                label=payload.label,
                back_root=payload.back_root,
                front_root=payload.front_root,
                front_repo=payload.front_repo,
                back_repo=payload.back_repo,
                portal_visible=payload.portal_visible,
                set_default=payload.set_default,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/portal/workspaces/{alias_name}")
    def get_portal_workspace(alias_name: str) -> dict[str, Any]:
        try:
            workspace = get_workspace_profile(alias_name)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return serialize_workspace(workspace)

    @app.patch("/api/portal/workspaces/{alias_name}")
    def patch_portal_workspace(alias_name: str, payload: WorkspaceUpdateRequest) -> dict[str, Any]:
        try:
            return update_workspace_alias(
                alias_name=alias_name,
                label=payload.label,
                back_root=payload.back_root,
                front_root=payload.front_root,
                front_repo=payload.front_repo,
                back_repo=payload.back_repo,
                portal_visible=payload.portal_visible,
                set_default=payload.set_default,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/portal/tasks")
    def get_portal_tasks(
        limit: int = Query(default=24, ge=1, le=200),
        task_kind: str | None = Query(default=None),
    ) -> list[dict[str, Any]]:
        normalized_task_kind = str(task_kind or "").strip().lower() or None
        if normalized_task_kind not in {None, "scan", "generate"}:
            raise HTTPException(status_code=400, detail=f"Unsupported task_kind filter: {task_kind}")
        return [
            serialize_task(runtime.store, item, include_detail=False)
            for item in runtime.store.list_tasks(limit=limit, task_kind=normalized_task_kind)
        ]

    @app.get("/api/portal/tasks/{task_ref}")
    def get_portal_task(task_ref: str) -> dict[str, Any]:
        return serialize_task(runtime.store, require_task(task_ref), include_detail=True)

    @app.delete("/api/portal/tasks/{task_ref}")
    def delete_portal_task(task_ref: str) -> dict[str, Any]:
        task = require_task(task_ref)
        deleted_ids = runtime.store.delete_task_tree(task.id)
        return {
            "deleted_task_ids": deleted_ids,
            "deleted_count": len(deleted_ids),
        }

    @app.post("/api/portal/tasks/purge")
    def purge_portal_tasks(payload: PurgeTasksRequest) -> dict[str, Any]:
        deleted_ids = runtime.store.purge_tasks(statuses=payload.statuses)
        return {
            "deleted_task_ids": deleted_ids,
            "deleted_count": len(deleted_ids),
        }

    @app.post("/api/portal/tasks", status_code=201)
    def create_task(payload: CreateTaskRequest) -> dict[str, Any]:
        try:
            workspace = get_workspace_profile(payload.workspace_alias)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        try:
            effective_target_mode, effective_target_value = normalize_portal_target(payload.target_mode, payload.target_value)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        task_id = runtime.store.enqueue_scan_task(
            workspace_alias=workspace.alias,
            workspace_label=workspace.label,
            target_mode=effective_target_mode,
            target_value=effective_target_value,
            engine=payload.engine,
            quality_gate=payload.quality_gate,
            retain_artifacts=payload.retain_artifacts,
        )
        return serialize_task(runtime.store, require_task(task_id), include_detail=True)

    @app.post("/api/portal/tasks/{task_ref}/generate", status_code=201)
    def create_generate_task(task_ref: str, payload: GenerateTaskRequest) -> dict[str, Any]:
        scan_task = require_task(task_ref)
        if scan_task.task_kind != "scan":
            raise HTTPException(status_code=400, detail="Only scan tasks can start generation.")
        if scan_task.status != "completed":
            raise HTTPException(status_code=409, detail="Scan task is not ready for candidate selection.")
        if payload.candidate_index > len(scan_task.scan_candidates):
            raise HTTPException(status_code=400, detail="Candidate index is out of range.")
        generate_task_id = runtime.store.enqueue_generate_task(
            parent_task=scan_task,
            selected_candidate_index=payload.candidate_index,
            selected_candidate=scan_task.scan_candidates[payload.candidate_index - 1],
            retain_artifacts=payload.retain_artifacts,
        )
        return serialize_task(runtime.store, require_task(generate_task_id), include_detail=True)

    @app.post("/api/portal/tasks/{task_ref}/retry", status_code=201)
    def retry_task(task_ref: str) -> dict[str, Any]:
        task = require_task(task_ref)
        if task.status != "failed":
            raise HTTPException(status_code=409, detail="Only failed tasks can be retried.")
        if task.task_kind == "scan":
            try:
                effective_target_mode, effective_target_value = normalize_portal_target(task.target_mode, task.target_value)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            new_task_id = runtime.store.enqueue_scan_task(
                workspace_alias=task.workspace_alias,
                workspace_label=task.workspace_label,
                target_mode=effective_target_mode,
                target_value=effective_target_value,
                engine=task.engine,
                quality_gate=task.quality_gate,
                retain_artifacts=task.retain_artifacts,
            )
        elif task.task_kind == "generate":
            parent_task = runtime.store.get_task(task.parent_task_id or 0)
            if parent_task is None:
                raise HTTPException(status_code=409, detail="Cannot retry generate task without its parent scan task.")
            if task.selected_candidate_index is None or task.selected_candidate is None:
                raise HTTPException(status_code=409, detail="Generate task is missing selected candidate metadata.")
            new_task_id = runtime.store.enqueue_generate_task(
                parent_task=parent_task,
                selected_candidate_index=task.selected_candidate_index,
                selected_candidate=task.selected_candidate,
                retain_artifacts=task.retain_artifacts,
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported task kind: {task.task_kind}")
        return serialize_task(runtime.store, require_task(new_task_id), include_detail=True)

    @app.post("/api/portal/tasks/{task_ref}/review")
    def review_task(task_ref: str) -> dict[str, Any]:
        from scripts.review_api_run import review_api_run

        task = require_task(task_ref)
        if task.task_kind != "generate":
            raise HTTPException(status_code=400, detail="Only generate tasks can be reviewed.")
        if task.status != "completed":
            raise HTTPException(status_code=409, detail="Only completed generate tasks can be reviewed.")
        if not task.run_dir:
            raise HTTPException(status_code=409, detail="Generate task does not have a run directory.")

        run_dir = Path(task.run_dir)
        report = review_api_run(run_dir)
        report_path = run_dir / REVIEW_ARTIFACT
        report_path.write_text(__import__("json").dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        runtime.store.patch_task_result(
            task.id,
            result_patch={
                "review_report": report,
            },
        )
        if report_path.exists():
            metadata = describe_artifact(report_path)
            runtime.store.upsert_artifact(
                task.id,
                artifact_name="review_findings",
                file_name=metadata["file_name"],
                file_path=metadata["path"],
                content_type=metadata["content_type"],
                size_bytes=metadata["size_bytes"],
                retained=task.retain_artifacts,
                expires_at=task.expires_at,
            )
        return serialize_task(runtime.store, require_task(task.id), include_detail=True)

    @app.post("/api/portal/tasks/{task_ref}/repair")
    def repair_task(task_ref: str) -> dict[str, Any]:
        from scripts.repair_api_run import repair_api_run
        from scripts.review_api_run import review_api_run
        from scripts.validate_api_workbook import validate_api_workbook

        task = require_task(task_ref)
        if task.task_kind != "generate":
            raise HTTPException(status_code=400, detail="Only generate tasks can be repaired.")
        if task.status != "completed":
            raise HTTPException(status_code=409, detail="Only completed generate tasks can be repaired.")
        if not task.run_dir:
            raise HTTPException(status_code=409, detail="Generate task does not have a run directory.")

        run_dir = Path(task.run_dir)
        review_path = run_dir / REVIEW_ARTIFACT
        if not review_path.exists():
            review_report = review_api_run(run_dir)
            review_path.write_text(__import__("json").dumps(review_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            review_report = __import__("json").loads(review_path.read_text(encoding="utf-8"))

        repair_report = repair_api_run(run_dir, findings_path=review_path)
        repair_path = run_dir / REPAIR_ARTIFACT
        repair_path.write_text(__import__("json").dumps(repair_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        repaired_workbook_path = Path(repair_report["repaired_workbook"]).expanduser().resolve()
        workbook_validation = validate_api_workbook(
            repaired_workbook_path,
            api_config=__import__("json").loads((run_dir / "api_config.json").read_text(encoding="utf-8")),
            analysis_payload=(
                __import__("json").loads((run_dir / "analysis.json").read_text(encoding="utf-8"))
                if (run_dir / "analysis.json").exists()
                else {}
            ),
        )
        workbook_validation_path = run_dir / WORKBOOK_VALIDATION_ARTIFACT
        workbook_validation_path.write_text(
            __import__("json").dumps(workbook_validation, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        runtime.store.patch_task_result(
            task.id,
            result_patch={
                "review_report": review_report,
                "repair_report": repair_report,
                "workbook_validation_report": workbook_validation,
            },
        )

        for artifact_name, path in (
            ("review_findings", review_path),
            ("repair_report", repair_path),
            ("api_spec_repaired", repaired_workbook_path),
            ("workbook_validation", workbook_validation_path),
        ):
            if not path.exists():
                continue
            metadata = describe_artifact(path)
            runtime.store.upsert_artifact(
                task.id,
                artifact_name=artifact_name,
                file_name=metadata["file_name"],
                file_path=metadata["path"],
                content_type=metadata["content_type"],
                size_bytes=metadata["size_bytes"],
                retained=task.retain_artifacts,
                expires_at=task.expires_at,
            )

        return serialize_task(runtime.store, require_task(task.id), include_detail=True)

    @app.get("/api/portal/tasks/{task_ref}/feedback")
    def get_task_feedback(task_ref: str) -> list[dict[str, Any]]:
        task = require_task(task_ref)
        return [serialize_feedback(item) for item in runtime.store.list_feedback(task.id)]

    @app.post("/api/portal/tasks/{task_ref}/feedback", status_code=201)
    def create_task_feedback(task_ref: str, payload: FeedbackCreateRequest) -> dict[str, Any]:
        task = require_task(task_ref)
        if task.task_kind != "generate":
            raise HTTPException(status_code=400, detail="Only generate tasks accept feedback.")
        if task.status not in {"completed", "failed", "expired"}:
            raise HTTPException(status_code=409, detail="Feedback is only available after a generate task finishes.")

        feedback = runtime.store.create_feedback(
            task.id,
            category=payload.category.strip(),
            severity=payload.severity.strip(),
            summary=payload.summary.strip(),
            detail=(payload.detail or "").strip() or None,
        )
        if task.run_dir:
            feedback_log_path = Path(task.run_dir) / "portal_feedback.jsonl"
            feedback_log_path.parent.mkdir(parents=True, exist_ok=True)
            with feedback_log_path.open("a", encoding="utf-8") as handle:
                handle.write(__import__("json").dumps(serialize_feedback(feedback), ensure_ascii=False) + "\n")
        return serialize_feedback(feedback)

    @app.get("/api/portal/admin")
    def get_portal_admin(request: Request) -> dict[str, Any]:
        doctor_report = build_doctor_report()
        status_counts = runtime.store.count_tasks_by_status()
        ui_language, locale = resolve_ui_locale(request)
        return {
            "doctor_report": doctor_report,
            "capabilities": build_capability_matrix(),
            "status_counts": status_counts,
            "queue_depth": status_counts.get("queued", 0),
            "worker_alive": bool(runtime._thread and runtime._thread.is_alive()),
            "state_dir": str(runtime.state_dir),
            "artifact_root": str(runtime.artifact_root),
            "artifact_ttl_seconds": runtime.artifact_ttl_seconds,
            "workspaces": [serialize_workspace(item) for item in list_workspace_profiles()],
            "ui_language": ui_language,
            "locale": locale,
        }

    @app.get("/artifacts/{task_id}/{artifact_name}")
    def download_artifact(task_id: int, artifact_name: str) -> FileResponse:
        artifact = runtime.store.get_artifact(task_id, artifact_name)
        if artifact is None or not artifact.available:
            raise HTTPException(status_code=404, detail="Artifact is no longer available.")
        path = Path(artifact.file_path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Artifact file does not exist on disk.")
        return FileResponse(path=str(path), media_type=artifact.content_type, filename=artifact.file_name)

    @app.get("/healthz")
    def healthz() -> JSONResponse:
        doctor_report = build_doctor_report()
        status_code = 200 if doctor_report["status"] != "fail" else 503
        payload = {
            "status": doctor_report["status"],
            "worker_state_dir": str(runtime.state_dir),
            "artifact_ttl_seconds": runtime.artifact_ttl_seconds,
            "docapi": doctor_report,
            "time": utc_now_iso(),
        }
        return JSONResponse(payload, status_code=status_code)

    @app.get("/", include_in_schema=False, response_class=HTMLResponse, response_model=None)
    def portal_home(request: Request):
        return spa_shell_response(request)

    @app.get("/app", include_in_schema=False, response_class=HTMLResponse, response_model=None)
    def portal_app_home(request: Request):
        return spa_shell_response(request)

    @app.get("/app/{path:path}", include_in_schema=False, response_class=HTMLResponse, response_model=None)
    def portal_app_path(request: Request, path: str):
        _ = path
        return spa_shell_response(request)

    @app.get("/admin", include_in_schema=False)
    @app.get("/workspaces", include_in_schema=False)
    def portal_management_paths(request: Request):
        return spa_shell_response(request)

    @app.get("/history", include_in_schema=False)
    @app.get("/tasks/new", include_in_schema=False)
    def legacy_portal_redirect() -> RedirectResponse:
        return RedirectResponse(url="/app", status_code=307)

    @app.get("/tasks/{task_id}", include_in_schema=False)
    def legacy_task_redirect(task_id: int) -> RedirectResponse:
        return RedirectResponse(url=f"/app/tasks/{task_id}", status_code=307)

    return app


def serve_portal(
    *,
    host: str,
    port: int,
    state_dir: str | Path | None = None,
    artifact_ttl_seconds: int = 0,
) -> None:
    import uvicorn

    app = create_portal_app(
        state_dir=state_dir,
        artifact_ttl_seconds=artifact_ttl_seconds,
        start_worker=True,
        display_port=port,
    )
    uvicorn.run(app, host=host, port=port, log_level="info")
