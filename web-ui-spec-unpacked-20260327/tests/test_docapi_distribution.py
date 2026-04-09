from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from scripts.docapi_cli import detect_provider_recommendation, render_cli_config_summary
from scripts.release_tools import build_release_artifacts, compare_versions
from scripts.runtime_support import collect_health_report


PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def _cli_command() -> list[str]:
    return [sys.executable, "-m", "scripts.docapi_cli"]


def _run_docapi(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(**__import__("os").environ)
    env["DOCAPI_HOME"] = str(PACKAGE_ROOT / "tests" / ".tmp-docapi-home")
    env["USERPROFILE"] = str(PACKAGE_ROOT / "tests" / ".tmp-user-home")
    env["HOME"] = str(PACKAGE_ROOT / "tests" / ".tmp-user-home")
    return subprocess.run(
        [*_cli_command(), *args],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_collect_health_report_finds_packaged_assets() -> None:
    report = collect_health_report()

    assert report["status"] == "pass"
    assert any(check["name"] == "api_template" and check["status"] == "pass" for check in report["checks"])
    assert any(check["name"] == "project_config" and check["status"] == "pass" for check in report["checks"])


def test_docapi_health_json_reports_runtime_assets() -> None:
    result = _run_docapi("health", "--json")
    assert result.returncode == 0, result.stderr

    payload = json.loads(result.stdout)
    assert payload["status"] == "pass"
    assert payload["tool_version"]
    assert payload["runtime_root"]


def test_docapi_root_help_highlights_user_flow() -> None:
    result = _run_docapi("--help")
    assert result.returncode == 0, result.stderr

    assert "Recommended user flow:" in result.stdout
    assert "docapi init" in result.stdout
    assert "User-facing commands:" in result.stdout
    assert "Advanced commands:" in result.stdout


def test_docapi_doctor_alias_matches_health() -> None:
    result = _run_docapi("doctor", "--json")
    assert result.returncode == 0, result.stderr

    payload = json.loads(result.stdout)
    assert payload["status"] == "pass"
    assert payload["runtime_root"]


def test_docapi_init_writes_user_project_config(tmp_path: Path) -> None:
    env = dict(**__import__("os").environ)
    env["DOCAPI_HOME"] = str(tmp_path)

    result = subprocess.run(
        [*_cli_command(), "init", "--json"],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    target_path = tmp_path / "project_config.json"
    cli_config_path = tmp_path / "cli_config.json"
    assert payload["status"] in {"initialized", "exists"}
    assert payload["project_config_path"] == str(target_path)
    assert payload["cli_config_path"] == str(cli_config_path)
    assert target_path.exists()
    assert cli_config_path.exists()
    cli_config = json.loads(cli_config_path.read_text(encoding="utf-8"))
    assert cli_config["engine"] == "heuristic"
    assert cli_config["quality_gate"] == "report"


def test_docapi_config_updates_and_resets_cli_defaults(tmp_path: Path) -> None:
    env = dict(**__import__("os").environ)
    env["DOCAPI_HOME"] = str(tmp_path)

    init_result = subprocess.run(
        [*_cli_command(), "init", "--json"],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert init_result.returncode == 0, init_result.stderr

    update_result = subprocess.run(
        [
            *_cli_command(),
            "config",
            "--back-root",
            str(tmp_path / "back" / "src" / "main" / "java"),
            "--output-dir",
            str(tmp_path / "out"),
            "--provider",
            "openai",
            "--json",
        ],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert update_result.returncode == 0, update_result.stderr
    update_payload = json.loads(update_result.stdout)
    assert update_payload["changed"] is True
    assert update_payload["config"]["provider"] == "openai"
    assert update_payload["config"]["output_dir"] == str((tmp_path / "out").resolve())

    unset_result = subprocess.run(
        [*_cli_command(), "config", "--unset", "provider", "--json"],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert unset_result.returncode == 0, unset_result.stderr
    unset_payload = json.loads(unset_result.stdout)
    assert unset_payload["config"]["provider"] is None

    reset_result = subprocess.run(
        [*_cli_command(), "config", "--reset", "--json"],
        cwd=PACKAGE_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert reset_result.returncode == 0, reset_result.stderr
    reset_payload = json.loads(reset_result.stdout)
    assert reset_payload["config"]["back_root"] is None
    assert reset_payload["config"]["engine"] == "heuristic"


def test_detect_provider_recommendation_uses_loaded_provider(monkeypatch) -> None:
    monkeypatch.setattr(
        "scripts.provider_config.load_provider_config",
        lambda path=None: {
            "provider": "openai",
            "config_path": "C:\\Users\\example\\.codex\\config.toml",
            "derived_from": "codex_config",
            "openai": {
                "base_url": "http://148.135.34.40:8080",
                "model": "gpt-5.4",
            },
        },
    )

    recommendation = detect_provider_recommendation()

    assert recommendation["provider"] == "openai"
    assert recommendation["reason"] == "codex_config"
    assert recommendation["details"]["model"] == "gpt-5.4"


def test_render_cli_config_summary_includes_next_commands() -> None:
    summary = render_cli_config_summary(
        {
            "back_root": "D:\\work\\back\\src\\main\\java",
            "front_root": "D:\\work\\front\\src",
            "output_dir": "D:\\work\\output",
            "engine": "heuristic",
            "provider": "openai",
            "quality_gate": "report",
            "ai_gate": "off",
            "project_glossary": None,
        }
    )

    assert "Saved defaults:" in summary
    assert "docapi run --api /api/example/show" in summary
    assert "docapi gate --latest" in summary


def test_docapi_self_update_check_reads_local_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "release-manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "name": "docapi-tools",
                "version": "9.9.9",
                "wheel": "docapi_tools-9.9.9-py3-none-any.whl",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = _run_docapi("self-update", "--manifest", str(manifest_path), "--check", "--json")
    assert result.returncode == 0, result.stderr

    payload = json.loads(result.stdout)
    assert payload["needs_update"] is True
    assert payload["target_version"] == "9.9.9"
    assert payload["install_spec"].endswith("docapi_tools-9.9.9-py3-none-any.whl")


def test_docapi_self_update_dry_run_with_explicit_spec() -> None:
    result = _run_docapi("self-update", "--spec", "docapi-tools==9.9.9", "--dry-run", "--json")
    assert result.returncode == 0, result.stderr

    payload = json.loads(result.stdout)
    assert payload["status"] == "dry-run"
    assert payload["install_spec"] == "docapi-tools==9.9.9"
    assert payload["command"][-1] == "docapi-tools==9.9.9"


def test_compare_versions_orders_semver_strings() -> None:
    assert compare_versions("0.1.0", "0.1.1") < 0
    assert compare_versions("0.1.1", "0.1.0") > 0
    assert compare_versions("0.1.0", "0.1.0") == 0


def test_build_release_artifacts_writes_manifest_and_scripts(monkeypatch, tmp_path: Path) -> None:
    def fake_run(command, check, capture_output, text):  # noqa: ANN001
        output_dir = Path(command[command.index("-w") + 1])
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "docapi_tools-0.1.0-py3-none-any.whl").write_bytes(b"wheel-bytes")
        return subprocess.CompletedProcess(command, 0, "ok", "")

    monkeypatch.setattr("scripts.release_tools.subprocess.run", fake_run)

    report = build_release_artifacts(
        output_dir=tmp_path,
        project_root=PACKAGE_ROOT,
        base_url="https://example.com/docapi/v0.1.0",
    )

    manifest = json.loads(Path(report["manifest_path"]).read_text(encoding="utf-8"))
    install_script = Path(report["install_script"]).read_text(encoding="utf-8")
    update_script = Path(report["update_script"]).read_text(encoding="utf-8")

    assert report["status"] == "completed"
    assert manifest["version"] == "0.1.0"
    assert manifest["install_spec"] == "https://example.com/docapi/v0.1.0/docapi_tools-0.1.0-py3-none-any.whl"
    assert "release-manifest.json" in install_script
    assert "--upgrade" in update_script
