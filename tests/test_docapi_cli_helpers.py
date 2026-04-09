from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts import docapi_cli


def test_save_and_load_cli_config_round_trip(monkeypatch, tmp_path: Path) -> None:
    config_path = tmp_path / "cli_config.json"
    monkeypatch.setattr(docapi_cli, "resolve_cli_config_path", lambda: config_path)

    saved_path = docapi_cli.save_cli_config(
        {
            "back_root": str(tmp_path / "backend" / ".." / "backend"),
            "front_root": "",
            "output_dir": str(tmp_path / "out"),
            "engine": "HEURISTIC",
            "provider": "NONE",
            "quality_gate": "STRICT",
            "ai_gate": "REPORT",
            "project_glossary": None,
        }
    )

    assert saved_path == config_path

    loaded = docapi_cli.load_cli_config()

    assert loaded["back_root"] == str((tmp_path / "backend").resolve())
    assert loaded["front_root"] is None
    assert loaded["output_dir"] == str((tmp_path / "out").resolve())
    assert loaded["engine"] == "heuristic"
    assert loaded["provider"] == "none"
    assert loaded["quality_gate"] == "strict"
    assert loaded["ai_gate"] == "report"


def test_apply_cli_config_defaults_only_fills_missing_values(monkeypatch, tmp_path: Path) -> None:
    config_path = tmp_path / "cli_config.json"
    monkeypatch.setattr(docapi_cli, "resolve_cli_config_path", lambda: config_path)
    docapi_cli.save_cli_config(
        {
            "back_root": str(tmp_path / "backend"),
            "front_root": str(tmp_path / "frontend"),
            "output_dir": str(tmp_path / "output"),
            "engine": "heuristic",
            "provider": "openai",
            "quality_gate": "report",
            "ai_gate": "off",
            "project_glossary": str(tmp_path / "glossary.json"),
        }
    )

    args = argparse.Namespace(
        back_root=None,
        front_root="already-set",
        output_dir=None,
        project_glossary=None,
        provider_config=None,
        engine=None,
        quality_gate=None,
        ai_gate=None,
        provider=None,
    )

    resolved = docapi_cli.apply_cli_config_defaults(args)

    assert resolved.back_root == str((tmp_path / "backend").resolve())
    assert resolved.front_root == "already-set"
    assert resolved.output_dir == str((tmp_path / "output").resolve())
    assert resolved.project_glossary == str((tmp_path / "glossary.json").resolve())
    assert resolved.engine == "heuristic"
    assert resolved.quality_gate == "report"
    assert resolved.ai_gate == "off"
    assert resolved.provider == "openai"


def test_discover_run_directories_prefers_newest_manifest_dir(tmp_path: Path) -> None:
    older = tmp_path / "20260101-000000_api_one"
    newer = tmp_path / "20260102-000000_api_two"
    ignored = tmp_path / "20260103-000000_no_manifest"

    for path in (older, newer, ignored):
        path.mkdir()
    (older / docapi_cli.MANIFEST_ARTIFACT).write_text("{}", encoding="utf-8")
    (newer / docapi_cli.MANIFEST_ARTIFACT).write_text("{}", encoding="utf-8")

    discovered = docapi_cli.discover_run_directories(tmp_path)

    assert discovered == [newer, older]


def test_build_run_summary_marks_review_when_gate_requests_attention(tmp_path: Path) -> None:
    run_dir = tmp_path / "20260102-000000_api_two"
    run_dir.mkdir()
    (run_dir / docapi_cli.MANIFEST_ARTIFACT).write_text(
        json.dumps(
            {
                "started_at": "2026-01-02T00:00:00Z",
                "completed_at": "2026-01-02T00:01:00Z",
                "selected_api": {
                    "path": "/api/example/show",
                    "summary": "Example summary",
                },
                "provider": {"name": "none"},
                "warnings": [],
                "artifacts": {"published_api_spec": "API設計書-表示.xlsx"},
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (run_dir / docapi_cli.EXPORT_ARTIFACT).write_text(
        json.dumps({"status": "completed"}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (run_dir / docapi_cli.APPROVAL_GATE_ARTIFACT).write_text(
        json.dumps({"status": "review"}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (run_dir / docapi_cli.POSTCHECK_GATE_ARTIFACT).write_text(
        json.dumps({"status": "pass"}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    summary = docapi_cli.build_run_summary(run_dir)

    assert summary["api_path"] == "/api/example/show"
    assert summary["published_api_spec"] == "API設計書-表示.xlsx"
    assert summary["approval_status"] == "review"
    assert summary["postcheck_status"] == "pass"
    assert summary["overall_status"] == "review"


def test_resolve_run_dir_for_gate_prefers_explicit_run_dir(tmp_path: Path) -> None:
    explicit = tmp_path / "explicit-run"
    explicit.mkdir()

    args = argparse.Namespace(run_dir=str(explicit), output_dir=str(tmp_path))

    resolved = docapi_cli.resolve_run_dir_for_gate(args)

    assert resolved == explicit.resolve()


def test_resolve_run_dir_for_gate_uses_latest_discovered_run(tmp_path: Path) -> None:
    older = tmp_path / "20260101-000000_api_one"
    newer = tmp_path / "20260102-000000_api_two"
    older.mkdir()
    newer.mkdir()
    (older / docapi_cli.MANIFEST_ARTIFACT).write_text("{}", encoding="utf-8")
    (newer / docapi_cli.MANIFEST_ARTIFACT).write_text("{}", encoding="utf-8")

    args = argparse.Namespace(run_dir=None, output_dir=str(tmp_path))

    resolved = docapi_cli.resolve_run_dir_for_gate(args)

    assert resolved == newer.resolve()
