from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from scripts.docapi_cli import build_capability_matrix, build_parser
from scripts.docapi_portal import create_portal_app


FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "phase1"
BACK_ROOT = FIXTURE_ROOT / "back" / "src" / "main" / "java"


def _write_aliases(home_dir: Path) -> None:
    payload = {
        "$schema": "aliases",
        "default_alias": "phase1",
        "roots": {},
        "gitnexus": {"enabled": False, "command": "", "front_repo": "", "back_repo": ""},
        "scopes": {
            "phase1": {
                "display_label": "Phase 1 Workspace",
                "portal_visible": True,
                "roots": {"back_root": str(BACK_ROOT), "front_root": ""},
                "gitnexus": {"front_repo": "", "back_repo": ""},
            },
            "hidden": {
                "display_label": "Hidden Workspace",
                "portal_visible": False,
                "roots": {"back_root": str(BACK_ROOT), "front_root": ""},
                "gitnexus": {"front_repo": "", "back_repo": ""},
            },
        },
    }
    home_dir.mkdir(parents=True, exist_ok=True)
    (home_dir / "aliases.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_ui_shell(ui_dir: Path) -> None:
    ui_dir.mkdir(parents=True, exist_ok=True)
    (ui_dir / "index.html").write_text(
        """
        <!doctype html>
        <html lang="en">
          <head><meta charset="utf-8"><title>DocAPI Portal Shell</title></head>
          <body><div id="root">DocAPI Portal Shell</div></body>
        </html>
        """,
        encoding="utf-8",
    )


def test_portal_summary_and_spa_shell(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal.detect_local_ipv4s", lambda: ["192.168.1.88"])
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False)
    with TestClient(app) as client:
        summary_response = client.get("/api/portal/summary", headers={"Accept-Language": "zh-CN,zh;q=0.9"})
        workspace_response = client.get("/api/portal/workspaces")
        workspace_detail = client.get("/api/portal/workspaces/phase1")
        shell_response = client.get("/", headers={"Accept-Language": "zh-CN,zh;q=0.9"})
        workspaces_shell = client.get("/workspaces", headers={"Accept-Language": "zh-CN,zh;q=0.9"})
        admin_shell = client.get("/admin", headers={"Accept-Language": "zh-CN,zh;q=0.9"})

    assert summary_response.status_code == 200
    summary = summary_response.json()
    assert summary["access_urls"] == ["http://testserver:7777", "http://192.168.1.88:7777"]
    assert summary["queue_depth"] == 0
    assert len(summary["workspaces"]) == 1
    assert summary["workspaces"][0]["label"] == "Phase 1 Workspace"
    assert summary["ui_language"] == "zh"
    assert summary["locale"] == "zh-CN"

    assert workspace_response.status_code == 200
    assert workspace_response.json()[0]["alias"] == "phase1"
    assert workspace_detail.status_code == 200
    assert workspace_detail.json()["back_root"] == str(BACK_ROOT)

    assert shell_response.status_code == 200
    assert "DocAPI Portal Shell" in shell_response.text
    assert shell_response.headers["content-language"] == "zh-CN"
    assert workspaces_shell.status_code == 200
    assert "DocAPI Portal Shell" in workspaces_shell.text
    assert admin_shell.status_code == 200
    assert "DocAPI Portal Shell" in admin_shell.text


def test_portal_setup_can_initialize_first_visible_workspace(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)
    monkeypatch.setattr(
        "scripts.docapi_portal.find_candidate_roots",
        lambda: {"back_root": str(BACK_ROOT), "front_root": None},
    )
    monkeypatch.setattr(
        "scripts.docapi_portal.discover_workspace_candidates",
        lambda max_results=8: [
            {
                "alias_name": "phase1",
                "label": "Phase 1 Workspace",
                "project_root": str(FIXTURE_ROOT),
                "back_root": str(BACK_ROOT),
                "front_root": None,
                "has_front_root": False,
                "source_base": str(tmp_path),
                "score": 2,
            }
        ],
    )

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False)
    with TestClient(app) as client:
        setup_response = client.get("/api/portal/setup")
        assert setup_response.status_code == 200
        setup_payload = setup_response.json()
        assert setup_payload["has_visible_workspaces"] is False
        assert setup_payload["suggested_back_root"] == str(BACK_ROOT)
        assert setup_payload["detected_projects"][0]["alias_name"] == "phase1"

        init_response = client.post(
            "/api/portal/workspaces/init",
            json={
                "alias_name": "phase1",
                "label": "Phase 1 Workspace",
                "back_root": str(BACK_ROOT),
                "front_root": "",
                "portal_visible": True,
                "set_default": True,
            },
        )

        assert init_response.status_code == 201
        init_payload = init_response.json()
        assert init_payload["created"] is True
        assert init_payload["workspace"]["alias"] == "phase1"
        assert init_payload["default_alias"] == "phase1"

        workspace_response = client.get("/api/portal/workspaces")
        assert workspace_response.status_code == 200
        assert workspace_response.json()[0]["alias"] == "phase1"

        summary_response = client.get("/api/portal/summary")
        assert summary_response.status_code == 200
        assert summary_response.json()["workspaces"][0]["alias"] == "phase1"


def test_portal_workspace_patch_can_set_default_and_visibility(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False)
    with TestClient(app) as client:
        patch_response = client.patch(
            "/api/portal/workspaces/hidden",
            json={
                "label": "Hidden Promoted",
                "portal_visible": True,
                "set_default": True,
            },
        )

        assert patch_response.status_code == 200
        payload = patch_response.json()
        assert payload["workspace"]["alias"] == "hidden"
        assert payload["workspace"]["label"] == "Hidden Promoted"
        assert payload["workspace"]["portal_visible"] is True
        assert payload["workspace"]["is_default"] is True
        assert payload["default_alias"] == "hidden"

        workspace_response = client.get("/api/portal/workspaces")
        assert workspace_response.status_code == 200
        aliases = {item["alias"] for item in workspace_response.json()}
        assert aliases == {"phase1", "hidden"}


def test_portal_scan_generate_and_download(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=3600)
    runtime = app.state.portal_runtime

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "engine": "heuristic",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        assert scan_response.status_code == 201
        scan_task_id = scan_response.json()["id"]
        assert runtime.store.get_task(scan_task_id).status == "queued"

        assert runtime.run_next_task_once() is True
        scan_task = runtime.store.get_task(scan_task_id)
        assert scan_task is not None
        assert scan_task.status == "completed"
        assert scan_task.scan_candidates

        task_detail = client.get(f"/api/portal/tasks/{scan_task_id}")
        assert task_detail.status_code == 200
        assert task_detail.json()["scan_candidates"][0]["path"] == "/api/aplAprList/show"
        assert task_detail.json()["uid"].startswith("scan_")

        generate_response = client.post(
            f"/api/portal/tasks/{scan_task_id}/generate",
            json={"candidate_index": 1, "retain_artifacts": False},
        )
        assert generate_response.status_code == 201
        generate_task_id = generate_response.json()["id"]
        assert runtime.store.get_task(generate_task_id).status == "queued"

        assert runtime.run_next_task_once() is True
        generate_task = runtime.store.get_task(generate_task_id)
        assert generate_task is not None
        assert generate_task.status == "completed"
        assert generate_task.public_uid.startswith("job_")
        artifacts = runtime.store.list_artifacts(generate_task_id)
        assert artifacts
        assert runtime.store.get_artifact(generate_task_id, "api_spec") is not None

        task_by_uid = client.get(f"/api/portal/tasks/{generate_task.public_uid}")
        assert task_by_uid.status_code == 200
        assert task_by_uid.json()["id"] == generate_task_id

        task_list = client.get("/api/portal/tasks?limit=10")
        assert task_list.status_code == 200
        assert any(item["id"] == generate_task_id for item in task_list.json())

        download_response = client.get(f"/artifacts/{generate_task_id}/api_spec")
        assert download_response.status_code == 200
        assert download_response.content[:2] == b"PK"


def test_portal_create_task_auto_infers_api_mode_and_normalizes_path(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=3600)
    runtime = app.state.portal_runtime

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "auto",
                "target_value": "api/aplAprList/show",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        assert scan_response.status_code == 201
        scan_payload = scan_response.json()
        assert scan_payload["target_mode"] == "api"
        assert scan_payload["target_value"] == "/api/aplAprList/show"

        scan_task_id = scan_payload["id"]
        assert runtime.run_next_task_once() is True
        scan_task = runtime.store.get_task(scan_task_id)
        assert scan_task is not None
        assert scan_task.status == "completed"
        assert scan_task.scan_candidates


def test_portal_api_defaults_retain_artifacts_true(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=0)

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "quality_gate": "report",
            },
        )
        assert scan_response.status_code == 201
        assert scan_response.json()["retain_artifacts"] is True


def test_portal_tasks_filter_by_kind(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=3600)
    runtime = app.state.portal_runtime

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        scan_task_id = scan_response.json()["id"]
        runtime.run_next_task_once()

        generate_response = client.post(
            f"/api/portal/tasks/{scan_task_id}/generate",
            json={"candidate_index": 1, "retain_artifacts": False},
        )
        generate_task_id = generate_response.json()["id"]

        filtered_response = client.get("/api/portal/tasks?task_kind=generate")
        assert filtered_response.status_code == 200
        filtered_ids = [item["id"] for item in filtered_response.json()]
        assert generate_task_id in filtered_ids
        assert scan_task_id not in filtered_ids


def test_portal_cleanup_ttl_zero_disables_auto_expiry_and_keeps_history(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=0)
    runtime = app.state.portal_runtime

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "engine": "heuristic",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        scan_task_id = scan_response.json()["id"]
        runtime.run_next_task_once()

        generate_response = client.post(
            f"/api/portal/tasks/{scan_task_id}/generate",
            json={"candidate_index": 1, "retain_artifacts": False},
        )
        generate_task_id = generate_response.json()["id"]
        runtime.run_next_task_once()
        expired_ids = runtime.cleanup_once()

        assert expired_ids == []
        generate_task = runtime.store.get_task(generate_task_id)
        assert generate_task is not None
        assert generate_task.status == "completed"
        assert all(artifact.available for artifact in runtime.store.list_artifacts(generate_task_id))
        assert generate_task.run_dir is not None
        assert Path(generate_task.run_dir).exists()
        assert (Path(generate_task.run_dir) / "pipeline_log.jsonl").exists()

        detail_response = client.get(f"/api/portal/tasks/{generate_task_id}")
        assert detail_response.status_code == 200
        assert detail_response.json()["status"] == "completed"

        download_response = client.get(f"/artifacts/{generate_task_id}/api_spec")
        assert download_response.status_code == 200


def test_portal_delete_task_tree_removes_scan_and_child_generate(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=3600)
    runtime = app.state.portal_runtime

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        scan_task_id = scan_response.json()["id"]
        runtime.run_next_task_once()

        generate_response = client.post(
            f"/api/portal/tasks/{scan_task_id}/generate",
            json={"candidate_index": 1, "retain_artifacts": False},
        )
        generate_task_id = generate_response.json()["id"]
        runtime.run_next_task_once()

        delete_response = client.delete(f"/api/portal/tasks/{scan_task_id}")
        assert delete_response.status_code == 200
        delete_payload = delete_response.json()
        assert set(delete_payload["deleted_task_ids"]) == {scan_task_id, generate_task_id}
        assert delete_payload["deleted_count"] == 2

        assert client.get(f"/api/portal/tasks/{scan_task_id}").status_code == 404
        assert client.get(f"/api/portal/tasks/{generate_task_id}").status_code == 404


def test_portal_purge_failed_tasks(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False)
    runtime = app.state.portal_runtime

    with TestClient(app) as client:
        failed_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        failed_task_id = failed_response.json()["id"]
        runtime.store.fail_task(failed_task_id, "forced failure")

        completed_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/status",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        completed_task_id = completed_response.json()["id"]
        runtime.run_next_task_once()

        purge_response = client.post("/api/portal/tasks/purge", json={"statuses": ["failed"]})
        assert purge_response.status_code == 200
        purge_payload = purge_response.json()
        assert purge_payload["deleted_task_ids"] == [failed_task_id]
        assert purge_payload["deleted_count"] == 1

        assert client.get(f"/api/portal/tasks/{failed_task_id}").status_code == 404
        assert client.get(f"/api/portal/tasks/{completed_task_id}").status_code == 200


def test_portal_admin_and_retry_failed_scan(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False)
    runtime = app.state.portal_runtime
    original_discover = __import__("scripts.docapi_portal", fromlist=["discover_scan_candidates"]).discover_scan_candidates

    def fail_once(**_: object) -> dict[str, object]:
        raise ValueError("forced portal failure")

    monkeypatch.setattr("scripts.docapi_portal.discover_scan_candidates", fail_once)

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "engine": "heuristic",
                "quality_gate": "report",
                "retain_artifacts": False,
            },
        )
        failed_task_id = scan_response.json()["id"]
        runtime.run_next_task_once()
        failed_task = runtime.store.get_task(failed_task_id)
        assert failed_task is not None
        assert failed_task.status == "failed"

        monkeypatch.setattr("scripts.docapi_portal.discover_scan_candidates", original_discover)
        retry_response = client.post(f"/api/portal/tasks/{failed_task_id}/retry")
        assert retry_response.status_code == 201
        retried_task_id = retry_response.json()["id"]
        runtime.run_next_task_once()

        retried_task = runtime.store.get_task(retried_task_id)
        assert retried_task is not None
        assert retried_task.status == "completed"

        admin_response = client.get("/api/portal/admin", headers={"Accept-Language": "en-US,en;q=0.9"})
        assert admin_response.status_code == 200
        admin_payload = admin_response.json()
        assert admin_payload["state_dir"].endswith("state")
        assert admin_payload["ui_language"] == "zh"
        assert admin_payload["locale"] == "zh-CN"

        health_response = client.get("/healthz")
        assert health_response.status_code in {200, 503}
        assert "status" in health_response.json()


def test_portal_failed_generate_keeps_pipeline_log_artifact(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=0)
    runtime = app.state.portal_runtime

    run_dir = tmp_path / "failed-run"
    run_dir.mkdir(parents=True)
    pipeline_log = run_dir / "pipeline_log.jsonl"
    pipeline_log.write_text('{"event":"pipeline_failed"}\n', encoding="utf-8")
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "artifacts": {
                    "pipeline_log": "pipeline_log.jsonl",
                    "manifest": "manifest.json",
                }
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    def _raise_failure(**_: object) -> dict[str, object]:
        from scripts.docapi_service_layer import GeneratePipelineError

        raise GeneratePipelineError(
            "forced generate failure",
            run_dir=str(run_dir),
            artifact_root=str(tmp_path / "state" / "artifacts" / "task-2"),
            result={
                "run_dir": str(run_dir),
                "artifact_root": str(tmp_path / "state" / "artifacts" / "task-2"),
                "warnings": [{"message": "forced warning"}],
                "artifacts": {
                    "pipeline_log": {
                        "path": str(pipeline_log),
                        "file_name": pipeline_log.name,
                        "size_bytes": pipeline_log.stat().st_size,
                        "content_type": "application/jsonl",
                    },
                    "manifest": {
                        "path": str(manifest_path),
                        "file_name": manifest_path.name,
                        "size_bytes": manifest_path.stat().st_size,
                        "content_type": "application/json",
                    },
                },
            },
        )

    monkeypatch.setattr("scripts.docapi_portal.run_generate_pipeline", _raise_failure)

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "quality_gate": "report",
                "retain_artifacts": True,
            },
        )
        scan_task_id = scan_response.json()["id"]
        runtime.run_next_task_once()

        generate_response = client.post(
            f"/api/portal/tasks/{scan_task_id}/generate",
            json={"candidate_index": 1, "retain_artifacts": True},
        )
        generate_task_id = generate_response.json()["id"]
        runtime.run_next_task_once()

        generate_task = runtime.store.get_task(generate_task_id)
        assert generate_task is not None
        assert generate_task.status == "failed"
        assert generate_task.run_dir == str(run_dir)
        assert runtime.store.get_artifact(generate_task_id, "pipeline_log") is not None

        detail_response = client.get(f"/api/portal/tasks/{generate_task_id}")
        assert detail_response.status_code == 200
        artifact_names = {item["artifact_name"] for item in detail_response.json()["artifacts"]}
        assert "pipeline_log" in artifact_names


def test_server_command_defaults_to_network_bind() -> None:
    parser = build_parser()

    server_args = parser.parse_args(["server"])
    portal_args = parser.parse_args(["portal"])

    assert server_args.host == "0.0.0.0"
    assert server_args.port == 7777
    assert portal_args.host == "0.0.0.0"
    assert portal_args.port == 7777


def test_capability_matrix_tracks_cli_parser_and_portal_endpoint(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    matrix = build_capability_matrix()
    commands = {item["command"]: item for item in matrix["commands"]}
    assert "scan" in commands
    assert "generate" in commands
    assert "alias" in commands
    scan_quality_gate = next(argument for argument in commands["scan"]["arguments"] if argument["name"] == "quality_gate")
    assert scan_quality_gate["choices"] == ["off", "report", "strict"]
    alias_subcommands = {item["command"] for item in commands["alias"]["subcommands"]}
    assert alias_subcommands == {"alias list", "alias show", "alias use"}

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False)
    with TestClient(app) as client:
        response = client.get("/api/portal/capabilities", headers={"Accept-Language": "zh-CN,zh;q=0.9"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["tool_name"] == matrix["tool_name"]
    assert payload["tool_version"] == matrix["tool_version"]
    assert payload["ui_language"] == "zh"
    assert payload["locale"] == "zh-CN"
    returned_scan = next(item for item in payload["commands"] if item["command"] == "scan")
    returned_quality_gate = next(argument for argument in returned_scan["arguments"] if argument["name"] == "quality_gate")
    assert returned_quality_gate["choices"] == ["off", "report", "strict"]


def test_portal_review_repair_and_feedback_flow(monkeypatch, tmp_path: Path) -> None:
    home_dir = tmp_path / "home"
    ui_dir = tmp_path / "portal-ui"
    _write_aliases(home_dir)
    _write_ui_shell(ui_dir)
    monkeypatch.setenv("DOCAPI_HOME", str(home_dir))
    monkeypatch.setattr("scripts.docapi_portal._portal_ui_path", lambda: ui_dir)

    app = create_portal_app(state_dir=tmp_path / "state", start_worker=False, artifact_ttl_seconds=3600)
    runtime = app.state.portal_runtime

    with TestClient(app) as client:
        scan_response = client.post(
            "/api/portal/tasks",
            json={
                "workspace_alias": "phase1",
                "target_mode": "api",
                "target_value": "/api/aplAprList/show",
                "engine": "heuristic",
                "quality_gate": "report",
                "retain_artifacts": True,
            },
        )
        scan_task_id = scan_response.json()["id"]
        runtime.run_next_task_once()

        generate_response = client.post(
            f"/api/portal/tasks/{scan_task_id}/generate",
            json={"candidate_index": 1, "retain_artifacts": True},
        )
        generate_task_id = generate_response.json()["id"]
        runtime.run_next_task_once()

        review_response = client.post(f"/api/portal/tasks/{generate_task_id}/review")
        assert review_response.status_code == 200
        review_payload = review_response.json()
        assert review_payload["review_report"] is not None
        assert review_payload["review_report"]["status"] in {"pass", "review", "fail"}
        assert any(item["artifact_name"] == "review_findings" for item in review_payload["artifacts"])

        repair_response = client.post(f"/api/portal/tasks/{generate_task_id}/repair")
        assert repair_response.status_code == 200
        repair_payload = repair_response.json()
        assert repair_payload["repair_report"] is not None
        artifact_names = {item["artifact_name"] for item in repair_payload["artifacts"]}
        assert "repair_report" in artifact_names
        assert "api_spec_repaired" in artifact_names
        assert "workbook_validation" in artifact_names

        feedback_response = client.post(
            f"/api/portal/tasks/{generate_task_id}/feedback",
            json={
                "category": "quality",
                "severity": "medium",
                "summary": "response mapping is still too broad",
                "detail": "Need a narrower response contract for this family.",
            },
        )
        assert feedback_response.status_code == 201
        feedback_payload = feedback_response.json()
        assert feedback_payload["summary"] == "response mapping is still too broad"

        feedback_list = client.get(f"/api/portal/tasks/{generate_task_id}/feedback")
        assert feedback_list.status_code == 200
        assert len(feedback_list.json()) == 1

        task_detail = client.get(f"/api/portal/tasks/{generate_task_id}")
        assert task_detail.status_code == 200
        task_payload = task_detail.json()
        assert len(task_payload["feedback_items"]) == 1
        assert task_payload["feedback_items"][0]["category"] == "quality"
