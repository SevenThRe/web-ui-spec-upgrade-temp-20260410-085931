from __future__ import annotations

import json
import shutil
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_json_column(raw_value: str | None, default: Any) -> Any:
    if raw_value is None or raw_value == "":
        return default
    return json.loads(raw_value)


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass(frozen=True)
class ArtifactRecord:
    id: int
    task_id: int
    artifact_name: str
    file_name: str
    file_path: str
    content_type: str
    size_bytes: int
    available: bool
    retained: bool
    expires_at: str | None
    created_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "ArtifactRecord":
        return cls(
            id=int(row["id"]),
            task_id=int(row["task_id"]),
            artifact_name=str(row["artifact_name"]),
            file_name=str(row["file_name"]),
            file_path=str(row["file_path"]),
            content_type=str(row["content_type"] or "application/octet-stream"),
            size_bytes=int(row["size_bytes"] or 0),
            available=bool(row["available"]),
            retained=bool(row["retained"]),
            expires_at=row["expires_at"],
            created_at=str(row["created_at"]),
        )


@dataclass(frozen=True)
class FeedbackRecord:
    id: int
    task_id: int
    category: str
    severity: str
    summary: str
    detail: str | None
    created_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "FeedbackRecord":
        return cls(
            id=int(row["id"]),
            task_id=int(row["task_id"]),
            category=str(row["category"]),
            severity=str(row["severity"]),
            summary=str(row["summary"]),
            detail=row["detail"],
            created_at=str(row["created_at"]),
        )


@dataclass(frozen=True)
class TaskRecord:
    id: int
    public_uid: str
    task_kind: str
    status: str
    workspace_alias: str
    workspace_label: str
    target_mode: str
    target_value: str
    engine: str
    quality_gate: str
    retain_artifacts: bool
    parent_task_id: int | None
    selected_candidate_index: int | None
    selected_candidate: dict[str, Any] | None
    scan_candidates: list[dict[str, Any]]
    result: dict[str, Any]
    warning_summary: str | None
    error_summary: str | None
    run_dir: str | None
    artifact_root: str | None
    created_at: str
    started_at: str | None
    completed_at: str | None
    expires_at: str | None
    updated_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "TaskRecord":
        return cls(
            id=int(row["id"]),
            public_uid=str(row["public_uid"]),
            task_kind=str(row["task_kind"]),
            status=str(row["status"]),
            workspace_alias=str(row["workspace_alias"]),
            workspace_label=str(row["workspace_label"]),
            target_mode=str(row["target_mode"]),
            target_value=str(row["target_value"]),
            engine=str(row["engine"]),
            quality_gate=str(row["quality_gate"]),
            retain_artifacts=bool(row["retain_artifacts"]),
            parent_task_id=int(row["parent_task_id"]) if row["parent_task_id"] is not None else None,
            selected_candidate_index=int(row["selected_candidate_index"]) if row["selected_candidate_index"] is not None else None,
            selected_candidate=parse_json_column(row["selected_candidate_json"], None),
            scan_candidates=parse_json_column(row["scan_candidates_json"], []),
            result=parse_json_column(row["result_json"], {}),
            warning_summary=row["warning_summary"],
            error_summary=row["error_summary"],
            run_dir=row["run_dir"],
            artifact_root=row["artifact_root"],
            created_at=str(row["created_at"]),
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            expires_at=row["expires_at"],
            updated_at=str(row["updated_at"]),
        )

    @property
    def is_active(self) -> bool:
        return self.status in {"queued", "running"}


class PortalStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path).expanduser().resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                PRAGMA journal_mode=WAL;

                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    public_uid TEXT UNIQUE,
                    task_kind TEXT NOT NULL,
                    status TEXT NOT NULL,
                    workspace_alias TEXT NOT NULL,
                    workspace_label TEXT NOT NULL,
                    target_mode TEXT NOT NULL,
                    target_value TEXT NOT NULL,
                    engine TEXT NOT NULL,
                    quality_gate TEXT NOT NULL,
                    retain_artifacts INTEGER NOT NULL DEFAULT 0,
                    parent_task_id INTEGER,
                    selected_candidate_index INTEGER,
                    selected_candidate_json TEXT,
                    scan_candidates_json TEXT,
                    result_json TEXT,
                    warning_summary TEXT,
                    error_summary TEXT,
                    run_dir TEXT,
                    artifact_root TEXT,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT,
                    expires_at TEXT,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS artifacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    artifact_name TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    content_type TEXT,
                    size_bytes INTEGER NOT NULL DEFAULT 0,
                    available INTEGER NOT NULL DEFAULT 1,
                    retained INTEGER NOT NULL DEFAULT 0,
                    expires_at TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(task_id, artifact_name)
                );

                CREATE INDEX IF NOT EXISTS idx_tasks_status_created_at ON tasks(status, created_at);
                CREATE INDEX IF NOT EXISTS idx_tasks_parent_task_id ON tasks(parent_task_id);
                CREATE INDEX IF NOT EXISTS idx_artifacts_task_id ON artifacts(task_id);

                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    detail TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_feedback_task_id_created_at ON feedback(task_id, created_at DESC);
                """
            )
            task_columns = {str(row["name"]) for row in connection.execute("PRAGMA table_info(tasks)").fetchall()}
            if "public_uid" not in task_columns:
                connection.execute("ALTER TABLE tasks ADD COLUMN public_uid TEXT")
            connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_public_uid ON tasks(public_uid)")
            rows = connection.execute("SELECT id, task_kind FROM tasks WHERE public_uid IS NULL OR public_uid = ''").fetchall()
            for row in rows:
                connection.execute(
                    "UPDATE tasks SET public_uid = ? WHERE id = ?",
                    (self._build_public_uid(str(row["task_kind"])), int(row["id"])),
                )

    def _build_public_uid(self, task_kind: str) -> str:
        prefix = "job" if task_kind == "generate" else "scan"
        return f"{prefix}_{uuid4().hex[:10]}"

    def _insert_task(self, payload: dict[str, Any]) -> int:
        public_uid = self._build_public_uid(str(payload["task_kind"]))
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks (
                    public_uid,
                    task_kind,
                    status,
                    workspace_alias,
                    workspace_label,
                    target_mode,
                    target_value,
                    engine,
                    quality_gate,
                    retain_artifacts,
                    parent_task_id,
                    selected_candidate_index,
                    selected_candidate_json,
                    scan_candidates_json,
                    result_json,
                    warning_summary,
                    error_summary,
                    run_dir,
                    artifact_root,
                    created_at,
                    started_at,
                    completed_at,
                    expires_at,
                    updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    public_uid,
                    payload["task_kind"],
                    payload["status"],
                    payload["workspace_alias"],
                    payload["workspace_label"],
                    payload["target_mode"],
                    payload["target_value"],
                    payload["engine"],
                    payload["quality_gate"],
                    1 if payload.get("retain_artifacts") else 0,
                    payload.get("parent_task_id"),
                    payload.get("selected_candidate_index"),
                    json.dumps(payload.get("selected_candidate"), ensure_ascii=False) if payload.get("selected_candidate") is not None else None,
                    json.dumps(payload.get("scan_candidates", []), ensure_ascii=False),
                    json.dumps(payload.get("result", {}), ensure_ascii=False),
                    payload.get("warning_summary"),
                    payload.get("error_summary"),
                    payload.get("run_dir"),
                    payload.get("artifact_root"),
                    payload["created_at"],
                    payload.get("started_at"),
                    payload.get("completed_at"),
                    payload.get("expires_at"),
                    payload["updated_at"],
                ),
            )
            return int(cursor.lastrowid)

    def enqueue_scan_task(
        self,
        *,
        workspace_alias: str,
        workspace_label: str,
        target_mode: str,
        target_value: str,
        engine: str,
        quality_gate: str,
        retain_artifacts: bool,
    ) -> int:
        now = utc_now_iso()
        return self._insert_task(
            {
                "task_kind": "scan",
                "status": "queued",
                "workspace_alias": workspace_alias,
                "workspace_label": workspace_label,
                "target_mode": target_mode,
                "target_value": target_value,
                "engine": engine,
                "quality_gate": quality_gate,
                "retain_artifacts": retain_artifacts,
                "scan_candidates": [],
                "result": {},
                "created_at": now,
                "updated_at": now,
            }
        )

    def enqueue_generate_task(
        self,
        *,
        parent_task: TaskRecord,
        selected_candidate_index: int,
        selected_candidate: dict[str, Any],
        retain_artifacts: bool,
    ) -> int:
        now = utc_now_iso()
        return self._insert_task(
            {
                "task_kind": "generate",
                "status": "queued",
                "workspace_alias": parent_task.workspace_alias,
                "workspace_label": parent_task.workspace_label,
                "target_mode": parent_task.target_mode,
                "target_value": parent_task.target_value,
                "engine": parent_task.engine,
                "quality_gate": parent_task.quality_gate,
                "retain_artifacts": retain_artifacts,
                "parent_task_id": parent_task.id,
                "selected_candidate_index": selected_candidate_index,
                "selected_candidate": selected_candidate,
                "scan_candidates": [],
                "result": {},
                "created_at": now,
                "updated_at": now,
            }
        )

    def get_task(self, task_id: int) -> TaskRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return TaskRecord.from_row(row) if row else None

    def get_task_by_uid(self, public_uid: str) -> TaskRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM tasks WHERE public_uid = ?", (public_uid,)).fetchone()
        return TaskRecord.from_row(row) if row else None

    def list_tasks(self, *, limit: int = 100, task_kind: str | None = None) -> list[TaskRecord]:
        sql = "SELECT * FROM tasks"
        params: list[Any] = []
        if task_kind:
            sql += " WHERE task_kind = ?"
            params.append(task_kind)
        sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
        params.append(limit)
        with self._connect() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [TaskRecord.from_row(row) for row in rows]

    def list_child_tasks(self, parent_task_id: int) -> list[TaskRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM tasks WHERE parent_task_id = ? ORDER BY created_at ASC, id ASC",
                (parent_task_id,),
            ).fetchall()
        return [TaskRecord.from_row(row) for row in rows]

    def count_tasks_by_status(self) -> dict[str, int]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT status, COUNT(*) AS count FROM tasks GROUP BY status"
            ).fetchall()
        return {str(row["status"]): int(row["count"]) for row in rows}

    def list_artifacts(self, task_id: int) -> list[ArtifactRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM artifacts WHERE task_id = ? ORDER BY artifact_name ASC",
                (task_id,),
            ).fetchall()
        return [ArtifactRecord.from_row(row) for row in rows]

    def get_artifact(self, task_id: int, artifact_name: str) -> ArtifactRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM artifacts WHERE task_id = ? AND artifact_name = ?",
                (task_id, artifact_name),
            ).fetchone()
        return ArtifactRecord.from_row(row) if row else None

    def list_feedback(self, task_id: int) -> list[FeedbackRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM feedback WHERE task_id = ? ORDER BY created_at DESC, id DESC",
                (task_id,),
            ).fetchall()
        return [FeedbackRecord.from_row(row) for row in rows]

    def _cleanup_task_files(self, task: TaskRecord) -> None:
        paths_to_remove: list[Path] = []
        if task.run_dir:
            paths_to_remove.append(Path(task.run_dir))
        if task.artifact_root:
            artifact_root = Path(task.artifact_root)
            if all(str(existing) != str(artifact_root) for existing in paths_to_remove):
                paths_to_remove.append(artifact_root)
        for path in paths_to_remove:
            try:
                if path.exists():
                    shutil.rmtree(path, ignore_errors=True)
            except OSError:
                continue

    def delete_task_tree(self, task_id: int) -> list[int]:
        root_task = self.get_task(task_id)
        if root_task is None:
            return []

        tasks_to_delete: list[TaskRecord] = []
        stack = [root_task]
        seen: set[int] = set()
        while stack:
            current = stack.pop()
            if current.id in seen:
                continue
            seen.add(current.id)
            tasks_to_delete.append(current)
            stack.extend(self.list_child_tasks(current.id))

        for task in tasks_to_delete:
            self._cleanup_task_files(task)

        ordered_ids = [task.id for task in tasks_to_delete]
        placeholders = ",".join("?" for _ in ordered_ids)
        with self._lock, self._connect() as connection:
            connection.execute(f"DELETE FROM feedback WHERE task_id IN ({placeholders})", ordered_ids)
            connection.execute(f"DELETE FROM artifacts WHERE task_id IN ({placeholders})", ordered_ids)
            connection.execute(f"DELETE FROM tasks WHERE id IN ({placeholders})", ordered_ids)
        return ordered_ids

    def purge_tasks(self, *, statuses: list[str]) -> list[int]:
        normalized_statuses = [status.strip() for status in statuses if status and status.strip()]
        if not normalized_statuses:
            return []
        placeholders = ",".join("?" for _ in normalized_statuses)
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT id FROM tasks WHERE status IN ({placeholders}) ORDER BY created_at DESC, id DESC",
                normalized_statuses,
            ).fetchall()
        deleted_ids: list[int] = []
        for row in rows:
            deleted_ids.extend(self.delete_task_tree(int(row["id"])))
        return sorted(set(deleted_ids))

    def create_feedback(
        self,
        task_id: int,
        *,
        category: str,
        severity: str,
        summary: str,
        detail: str | None,
    ) -> FeedbackRecord:
        created_at = utc_now_iso()
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO feedback (
                    task_id,
                    category,
                    severity,
                    summary,
                    detail,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (task_id, category, severity, summary, detail, created_at),
            )
            feedback_id = int(cursor.lastrowid)
        feedback = self.get_feedback(feedback_id)
        if feedback is None:
            raise ValueError(f"Feedback was not persisted correctly: {feedback_id}")
        return feedback

    def get_feedback(self, feedback_id: int) -> FeedbackRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM feedback WHERE id = ?",
                (feedback_id,),
            ).fetchone()
        return FeedbackRecord.from_row(row) if row else None

    def claim_next_task(self) -> TaskRecord | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT id FROM tasks WHERE status = 'queued' ORDER BY created_at ASC, id ASC LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["id"])
            now = utc_now_iso()
            connection.execute(
                """
                UPDATE tasks
                SET status = 'running', started_at = COALESCE(started_at, ?), updated_at = ?
                WHERE id = ?
                """,
                (now, now, task_id),
            )
        return self.get_task(task_id)

    def complete_scan_task(
        self,
        task_id: int,
        *,
        result: dict[str, Any],
        scan_candidates: list[dict[str, Any]],
        warning_summary: str | None,
    ) -> None:
        now = utc_now_iso()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                UPDATE tasks
                SET status = 'completed',
                    scan_candidates_json = ?,
                    result_json = ?,
                    warning_summary = ?,
                    completed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    json.dumps(scan_candidates, ensure_ascii=False),
                    json.dumps(result, ensure_ascii=False),
                    warning_summary,
                    now,
                    now,
                    task_id,
                ),
            )

    def complete_generate_task(
        self,
        task_id: int,
        *,
        result: dict[str, Any],
        warning_summary: str | None,
        run_dir: str,
        artifact_root: str,
        expires_at: str | None,
        artifacts: dict[str, dict[str, Any]],
        retain_artifacts: bool,
    ) -> None:
        now = utc_now_iso()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                UPDATE tasks
                SET status = 'completed',
                    result_json = ?,
                    warning_summary = ?,
                    run_dir = ?,
                    artifact_root = ?,
                    completed_at = ?,
                    expires_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    json.dumps(result, ensure_ascii=False),
                    warning_summary,
                    run_dir,
                    artifact_root,
                    now,
                    expires_at,
                    now,
                    task_id,
                ),
            )
            connection.execute("DELETE FROM artifacts WHERE task_id = ?", (task_id,))
            for artifact_name, metadata in artifacts.items():
                connection.execute(
                    """
                    INSERT INTO artifacts (
                        task_id,
                        artifact_name,
                        file_name,
                        file_path,
                        content_type,
                        size_bytes,
                        available,
                        retained,
                        expires_at,
                        created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                    """,
                    (
                        task_id,
                        artifact_name,
                        metadata["file_name"],
                        metadata["path"],
                        metadata.get("content_type") or "application/octet-stream",
                        int(metadata.get("size_bytes") or 0),
                        1 if retain_artifacts else 0,
                        expires_at,
                        now,
                    ),
                )

    def patch_task_result(self, task_id: int, *, result_patch: dict[str, Any]) -> None:
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Task not found: {task_id}")
        next_result = dict(task.result)
        next_result.update(result_patch)
        now = utc_now_iso()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                UPDATE tasks
                SET result_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (json.dumps(next_result, ensure_ascii=False), now, task_id),
            )

    def upsert_artifact(
        self,
        task_id: int,
        *,
        artifact_name: str,
        file_name: str,
        file_path: str,
        content_type: str,
        size_bytes: int,
        retained: bool,
        expires_at: str | None,
    ) -> None:
        created_at = utc_now_iso()
        with self._lock, self._connect() as connection:
            connection.execute(
                "DELETE FROM artifacts WHERE task_id = ? AND artifact_name = ?",
                (task_id, artifact_name),
            )
            connection.execute(
                """
                INSERT INTO artifacts (
                    task_id,
                    artifact_name,
                    file_name,
                    file_path,
                    content_type,
                    size_bytes,
                    available,
                    retained,
                    expires_at,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                """,
                (
                    task_id,
                    artifact_name,
                    file_name,
                    file_path,
                    content_type,
                    size_bytes,
                    1 if retained else 0,
                    expires_at,
                    created_at,
                ),
            )

    def fail_task(
        self,
        task_id: int,
        error_summary: str,
        *,
        result: dict[str, Any] | None = None,
        warning_summary: str | None = None,
        run_dir: str | None = None,
        artifact_root: str | None = None,
        expires_at: str | None = None,
        artifacts: dict[str, dict[str, Any]] | None = None,
        retain_artifacts: bool | None = None,
    ) -> None:
        now = utc_now_iso()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                UPDATE tasks
                SET status = 'failed',
                    error_summary = ?,
                    result_json = COALESCE(?, result_json),
                    warning_summary = COALESCE(?, warning_summary),
                    run_dir = COALESCE(?, run_dir),
                    artifact_root = COALESCE(?, artifact_root),
                    expires_at = COALESCE(?, expires_at),
                    completed_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    error_summary,
                    json.dumps(result, ensure_ascii=False) if result is not None else None,
                    warning_summary,
                    run_dir,
                    artifact_root,
                    expires_at,
                    now,
                    now,
                    task_id,
                ),
            )
            if artifacts is not None:
                connection.execute("DELETE FROM artifacts WHERE task_id = ?", (task_id,))
                retained = 1 if retain_artifacts else 0
                for artifact_name, metadata in artifacts.items():
                    connection.execute(
                        """
                        INSERT INTO artifacts (
                            task_id,
                            artifact_name,
                            file_name,
                            file_path,
                            content_type,
                            size_bytes,
                            available,
                            retained,
                            expires_at,
                            created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                        """,
                        (
                            task_id,
                            artifact_name,
                            metadata["file_name"],
                            metadata["path"],
                            metadata.get("content_type") or "application/octet-stream",
                            int(metadata.get("size_bytes") or 0),
                            retained,
                            expires_at,
                            now,
                        ),
                    )

    def expire_due_tasks(self) -> list[int]:
        now = parse_iso(utc_now_iso())
        if now is None:
            return []
        expired_ids: list[int] = []
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM tasks
                WHERE status = 'completed'
                  AND retain_artifacts = 0
                  AND expires_at IS NOT NULL
                """
            ).fetchall()
            for row in rows:
                task = TaskRecord.from_row(row)
                expires_at = parse_iso(task.expires_at)
                if expires_at is None or expires_at > now:
                    continue
                connection.execute(
                    "UPDATE artifacts SET available = 0 WHERE task_id = ?",
                    (task.id,),
                )
                connection.execute(
                    "UPDATE tasks SET status = 'expired', updated_at = ? WHERE id = ?",
                    (utc_now_iso(), task.id),
                )
                expired_ids.append(task.id)
        return expired_ids
