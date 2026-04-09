from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from scripts.accepted_workbook_compare import resolve_candidate_workbook
from scripts.learning_registry import resolve_learning_root


SCHEMA_ROOT = Path(__file__).resolve().parents[1] / "schemas" / "learning"
ENTRY_SCHEMA_PATH = SCHEMA_ROOT / "baseline-family-entry.schema.json"
REGISTRY_SCHEMA_PATH = SCHEMA_ROOT / "baseline-family-registry.schema.json"


class BaselineFamilyEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    family_id: str = Field(min_length=1)
    entry_revision: int = Field(ge=1)
    baseline_id: str = Field(min_length=1)
    sha256: str = Field(min_length=64, max_length=64)
    source_run_dir: str | None = None
    source_workbook_path: str
    copied_workbook_path: str
    accepted_by: str = Field(min_length=1)
    accepted_at: str = Field(min_length=1)
    acceptance_reason: str = Field(min_length=1)
    source_artifact_kind: str = Field(min_length=1)
    approved: bool
    resolution_enabled: bool = True
    proposal_id: str | None = None
    work_item_id: str | None = None


class BaselineFamilyRegistryDocument(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    family_id: str = Field(min_length=1)
    family_slug: str = Field(min_length=1)
    entries: tuple[BaselineFamilyEntry, ...] = Field(default_factory=tuple)


ENTRY_ADAPTER = TypeAdapter(BaselineFamilyEntry)
REGISTRY_ADAPTER = TypeAdapter(BaselineFamilyRegistryDocument)


def _write_schema_files() -> None:
    SCHEMA_ROOT.mkdir(parents=True, exist_ok=True)
    entry_schema = ENTRY_ADAPTER.json_schema(mode="validation")
    entry_schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    entry_schema["title"] = "BaselineFamilyEntry"
    registry_schema = REGISTRY_ADAPTER.json_schema(mode="validation")
    registry_schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    registry_schema["title"] = "BaselineFamilyRegistryDocument"
    ENTRY_SCHEMA_PATH.write_text(json.dumps(entry_schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REGISTRY_SCHEMA_PATH.write_text(json.dumps(registry_schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _validate_schema(payload: dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(payload)


def _slug_family_id(family_id: str) -> str:
    slug = re.sub(r"[^0-9A-Za-z]+", "-", family_id).strip("-").lower()
    return slug or "family"


def _family_root(learning_root: Path, family_id: str) -> Path:
    return learning_root / "accepted-baselines" / "families" / _slug_family_id(family_id)


def _registry_path(learning_root: Path, family_id: str) -> Path:
    return _family_root(learning_root, family_id) / "registry.json"


def _accepted_dir(learning_root: Path, family_id: str) -> Path:
    return _family_root(learning_root, family_id) / "accepted"


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_ready(model: BaseModel) -> dict[str, Any]:
    return json.loads(model.model_dump_json())


def _ensure_registry_layout(learning_root: Path, family_id: str) -> None:
    _write_schema_files()
    family_root = _family_root(learning_root, family_id)
    _accepted_dir(learning_root, family_id).mkdir(parents=True, exist_ok=True)
    registry_path = family_root / "registry.json"
    if not registry_path.exists():
        payload = BaselineFamilyRegistryDocument(
            family_id=family_id,
            family_slug=_slug_family_id(family_id),
            entries=(),
        )
        registry_path.write_text(json.dumps(_json_ready(payload), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load_registry(learning_root: Path, family_id: str) -> BaselineFamilyRegistryDocument:
    _ensure_registry_layout(learning_root, family_id)
    payload = json.loads(_registry_path(learning_root, family_id).read_text(encoding="utf-8"))
    _validate_schema(payload, REGISTRY_SCHEMA_PATH)
    try:
        return REGISTRY_ADAPTER.validate_python(payload)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc


def _write_registry(learning_root: Path, registry: BaselineFamilyRegistryDocument) -> None:
    payload = _json_ready(registry)
    _validate_schema(payload, REGISTRY_SCHEMA_PATH)
    _registry_path(learning_root, registry.family_id).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _ensure_relative_to(path: Path, root: Path) -> None:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"Workbook must stay under run directory: {path}") from exc


def _build_entry(
    *,
    family_id: str,
    entry_revision: int,
    source_run_dir: Path | None,
    source_workbook_path: Path,
    copied_workbook_path: Path,
    accepted_by: str,
    accepted_at: str,
    acceptance_reason: str,
    source_artifact_kind: str,
    approved: bool,
    proposal_id: str | None,
    work_item_id: str | None,
    resolution_enabled: bool,
) -> BaselineFamilyEntry:
    entry = BaselineFamilyEntry(
        family_id=family_id,
        entry_revision=entry_revision,
        baseline_id=f"{_slug_family_id(family_id)}-r{entry_revision}",
        sha256=_hash_file(source_workbook_path),
        source_run_dir=str(source_run_dir) if source_run_dir else None,
        source_workbook_path=str(source_workbook_path),
        copied_workbook_path=str(copied_workbook_path),
        accepted_by=accepted_by,
        accepted_at=accepted_at,
        acceptance_reason=acceptance_reason,
        source_artifact_kind=source_artifact_kind,
        approved=approved,
        resolution_enabled=resolution_enabled,
        proposal_id=proposal_id,
        work_item_id=work_item_id,
    )
    _validate_schema(_json_ready(entry), ENTRY_SCHEMA_PATH)
    return entry


def adopt_baseline_workbook(
    *,
    family_id: str,
    learning_root: Path | str | None = None,
    accepted_by: str,
    acceptance_reason: str,
    approved: bool,
    run_dir: Path | str | None = None,
    workbook: Path | str | None = None,
    source_artifact_kind: str = "accepted_workbook",
    proposal_id: str | None = None,
    work_item_id: str | None = None,
    accepted_at: str,
    resolution_enabled: bool | None = None,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    run_dir_path = Path(run_dir).expanduser().resolve() if run_dir is not None else None
    workbook_path = Path(workbook).expanduser().resolve() if workbook is not None else None
    if not approved:
        raise ValueError("Curated baseline adoption requires explicit approval provenance.")
    candidate = resolve_candidate_workbook(run_dir_path, workbook_path)
    if run_dir_path is not None:
        _ensure_relative_to(candidate, run_dir_path)

    registry = _load_registry(root, family_id)
    entry_revision = len(registry.entries) + 1
    destination = _accepted_dir(root, family_id) / f"r{entry_revision}-{candidate.name}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(candidate, destination)
    relative_destination = destination.relative_to(root)

    entry = _build_entry(
        family_id=family_id,
        entry_revision=entry_revision,
        source_run_dir=run_dir_path,
        source_workbook_path=candidate,
        copied_workbook_path=relative_destination,
        accepted_by=accepted_by,
        accepted_at=accepted_at,
        acceptance_reason=acceptance_reason,
        source_artifact_kind=source_artifact_kind,
        approved=approved,
        proposal_id=proposal_id,
        work_item_id=work_item_id,
        resolution_enabled=approved if resolution_enabled is None else resolution_enabled,
    )
    updated_registry = BaselineFamilyRegistryDocument(
        family_id=registry.family_id,
        family_slug=registry.family_slug,
        entries=tuple([*registry.entries, entry]),
    )
    _write_registry(root, updated_registry)
    return _json_ready(entry)


def list_baseline_entries(
    learning_root: Path | str | None = None,
    *,
    family_id: str | None = None,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    base_root = root / "accepted-baselines" / "families"
    items: list[dict[str, Any]] = []
    if family_id is not None:
        registries = [_load_registry(root, family_id)]
    else:
        registries = []
        for registry_path in sorted(base_root.glob("*/registry.json")) if base_root.exists() else []:
            payload = json.loads(registry_path.read_text(encoding="utf-8"))
            registries.append(REGISTRY_ADAPTER.validate_python(payload))
    for registry in registries:
        for entry in registry.entries:
            items.append(_json_ready(entry))
    items.sort(key=lambda item: (item["family_id"], item["entry_revision"]))
    return {
        "learning_root": str(root),
        "count": len(items),
        "items": items,
    }


def resolve_baseline_family_entries(
    family_id: str,
    *,
    learning_root: Path | str | None = None,
) -> dict[str, Any]:
    root = resolve_learning_root(learning_root)
    registry = _load_registry(root, family_id)
    resolved_entries: list[dict[str, Any]] = []
    for entry in sorted(registry.entries, key=lambda item: item.entry_revision):
        if not entry.approved or not entry.resolution_enabled:
            continue
        entry_payload = _json_ready(entry)
        entry_payload["resolved_workbook_path"] = str((root / entry.copied_workbook_path).resolve())
        resolved_entries.append(entry_payload)
    return {
        "learning_root": str(root),
        "family_id": family_id,
        "count": len(resolved_entries),
        "entries": resolved_entries,
    }


def infer_family_id_from_run(run_dir: Path | str) -> str | None:
    run_path = Path(run_dir).expanduser().resolve()
    manifest_path = run_path / "manifest.json"
    if not manifest_path.exists():
        return None
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    selected = payload.get("selected_api") or {}
    for key in ("path", "id"):
        value = str(selected.get(key) or "").strip()
        if value:
            return value
    return None
