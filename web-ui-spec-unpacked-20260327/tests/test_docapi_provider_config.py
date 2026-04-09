from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from scripts.provider_config import load_provider_config


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "phase1"
BACK_ROOT = FIXTURE_ROOT / "back" / "src" / "main" / "java"
CONTROLLER_DIR = BACK_ROOT / "jp" / "co" / "fminc" / "socia" / "aplAprList"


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


def test_load_provider_config_defaults_to_none(tmp_path: Path, monkeypatch) -> None:
    # Default means bundled defaults when no user override or derived Codex config is present.
    monkeypatch.setenv("DOCAPI_HOME", str(tmp_path / ".docapi-empty"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    config = load_provider_config(None)
    assert config["provider"] == "none"
    assert "ollama" in config
    assert "openai" in config
    assert config["ollama"]["base_url"].startswith("http://")
    assert config["openai"]["base_url"].startswith("https://")


def test_load_provider_config_prefers_docapi_home_override(tmp_path: Path, monkeypatch) -> None:
    config_path = tmp_path / "provider_config.json"
    config_path.write_text(
        json.dumps(
            {
                "provider": "ollama",
                "ollama": {
                    "base_url": "http://localhost:22434",
                    "model": "mistral",
                    "timeout_sec": 45,
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("DOCAPI_HOME", str(tmp_path))

    config = load_provider_config(None)

    assert config["provider"] == "ollama"
    assert config["ollama"]["base_url"] == "http://localhost:22434"


def test_load_provider_config_can_derive_openai_from_codex_config(tmp_path: Path, monkeypatch) -> None:
    codex_root = tmp_path / ".codex"
    codex_root.mkdir(parents=True)
    codex_config = codex_root / "config.toml"
    codex_config.write_text(
        'model = "gpt-5.4"\n'
        'model_provider = "sub2api"\n'
        '\n'
        '[model_providers.sub2api]\n'
        'base_url = "http://148.135.34.40:8080"\n'
        'name = "sub2api"\n'
        'requires_openai_auth = true\n'
        'wire_api = "responses"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("DOCAPI_HOME", str(tmp_path / ".docapi-empty"))
    monkeypatch.setattr("scripts.provider_config._codex_config_path", lambda: codex_config)

    config = load_provider_config(None)

    assert config["provider"] == "openai"
    assert config["openai"]["base_url"] == "http://148.135.34.40:8080"
    assert config["openai"]["model"] == "gpt-5.4"
    assert config["derived_from"] == "codex_config"


def test_docapi_generate_manifest_contains_provider_defaults(tmp_path: Path, monkeypatch) -> None:
    env_root = tmp_path / "docapi-home"
    env_root.mkdir(parents=True)
    monkeypatch.setenv("DOCAPI_HOME", str(env_root))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "userprofile"))
    monkeypatch.setenv("HOME", str(tmp_path / "userprofile"))
    result = _run_docapi(
        "generate",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--output-dir",
        str(tmp_path),
    )

    assert result.returncode == 0, result.stderr
    run_dir = next(path for path in tmp_path.iterdir() if path.is_dir())
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["provider"]["name"] == "none"
    assert manifest["provider"]["config_source"] == "file"
    assert manifest["pipeline"]


def test_docapi_draft_accepts_provider_override_without_network_call(tmp_path: Path) -> None:
    result = _run_docapi(
        "draft",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--provider",
        "ollama",
        "--output-dir",
        str(tmp_path),
    )

    assert result.returncode == 0, result.stderr


def test_docapi_draft_accepts_openai_provider_override_without_network_call(tmp_path: Path) -> None:
    result = _run_docapi(
        "draft",
        "--path",
        str(CONTROLLER_DIR),
        "--pick",
        "1",
        "--yes",
        "--non-interactive",
        "--provider",
        "openai",
        "--output-dir",
        str(tmp_path),
    )

    assert result.returncode == 0, result.stderr
