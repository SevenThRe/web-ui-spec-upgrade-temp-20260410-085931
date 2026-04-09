from __future__ import annotations

import json
import tomllib
from importlib import resources
from pathlib import Path
from typing import Any

from scripts.runtime_support import resolve_user_config_path


DEFAULT_PROVIDER_CONFIG: dict[str, Any] = {
    "provider": "none",
    "ollama": {
        "base_url": "http://127.0.0.1:11434",
        "model": "llama3.1",
        "timeout_sec": 30,
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-5-codex",
        "timeout_sec": 60,
        "api_key_env": "OPENAI_API_KEY",
        "organization_env": "OPENAI_ORG_ID",
        "project_env": "OPENAI_PROJECT",
    },
}


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _codex_config_path() -> Path:
    return (Path.home() / ".codex" / "config.toml").resolve()


def _packaged_root() -> Path | None:
    try:
        return Path(str(resources.files("scripts").parent))
    except Exception:
        return None


def resolve_provider_config_path(path: str | None = None) -> Path | None:
    if path:
        candidate = Path(path).expanduser().resolve()
        if candidate.exists():
            return candidate
        raise ValueError(f"Provider config not found: {candidate}")

    user_candidate = resolve_user_config_path("provider_config.json")
    if user_candidate.exists():
        return user_candidate

    repo_candidate = _repo_root() / "configs" / "provider_config.json"
    if repo_candidate.exists():
        return repo_candidate

    packaged_root = _packaged_root()
    if packaged_root:
        packaged_candidate = packaged_root / "configs" / "provider_config.json"
        if packaged_candidate.exists():
            return packaged_candidate

    return None


def _derived_provider_config_from_codex() -> dict[str, Any] | None:
    codex_config_path = _codex_config_path()
    if not codex_config_path.exists():
        return None

    try:
        payload = tomllib.loads(codex_config_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    model_provider_name = str(payload.get("model_provider", "")).strip()
    model_name = str(payload.get("model", "")).strip()
    if not model_provider_name:
        return None

    provider_block = ((payload.get("model_providers") or {}).get(model_provider_name) or {})
    base_url = str(provider_block.get("base_url", "")).strip()
    wire_api = str(provider_block.get("wire_api", "")).strip().lower()
    requires_openai_auth = bool(provider_block.get("requires_openai_auth"))
    if not base_url or wire_api != "responses" or not requires_openai_auth:
        return None

    return {
        "provider": "openai",
        "openai": {
            "base_url": base_url,
            "model": model_name or DEFAULT_PROVIDER_CONFIG["openai"]["model"],
            "timeout_sec": DEFAULT_PROVIDER_CONFIG["openai"]["timeout_sec"],
            "api_key_env": DEFAULT_PROVIDER_CONFIG["openai"]["api_key_env"],
            "organization_env": DEFAULT_PROVIDER_CONFIG["openai"]["organization_env"],
            "project_env": DEFAULT_PROVIDER_CONFIG["openai"]["project_env"],
        },
        "config_path": str(codex_config_path),
        "derived_from": "codex_config",
    }


def load_provider_config(path: str | None = None) -> dict[str, Any]:
    loaded: dict[str, Any] = {}
    config_path: Path | None = None

    if path:
        config_path = resolve_provider_config_path(path)
    else:
        user_candidate = resolve_user_config_path("provider_config.json")
        if user_candidate.exists():
            config_path = user_candidate
        else:
            derived = _derived_provider_config_from_codex()
            if derived:
                return derived
            repo_candidate = _repo_root() / "configs" / "provider_config.json"
            if repo_candidate.exists():
                config_path = repo_candidate
            else:
                packaged_root = _packaged_root()
                if packaged_root:
                    packaged_candidate = packaged_root / "configs" / "provider_config.json"
                    if packaged_candidate.exists():
                        config_path = packaged_candidate

    if config_path:
        loaded = json.loads(config_path.read_text(encoding="utf-8"))

    provider = str(loaded.get("provider", DEFAULT_PROVIDER_CONFIG["provider"])).strip().lower()
    if provider not in {"none", "ollama", "openai"}:
        raise ValueError(f"Unsupported provider '{provider}'. Expected one of: none, ollama, openai.")

    default_ollama = DEFAULT_PROVIDER_CONFIG["ollama"]
    loaded_ollama = loaded.get("ollama", {})
    default_openai = DEFAULT_PROVIDER_CONFIG["openai"]
    loaded_openai = loaded.get("openai", {})

    return {
        "provider": provider,
        "ollama": {
            "base_url": str(loaded_ollama.get("base_url", default_ollama["base_url"])),
            "model": str(loaded_ollama.get("model", default_ollama["model"])),
            "timeout_sec": int(loaded_ollama.get("timeout_sec", default_ollama["timeout_sec"])),
        },
        "openai": {
            "base_url": str(loaded_openai.get("base_url", default_openai["base_url"])),
            "model": str(loaded_openai.get("model", default_openai["model"])),
            "timeout_sec": int(loaded_openai.get("timeout_sec", default_openai["timeout_sec"])),
            "api_key_env": str(loaded_openai.get("api_key_env", default_openai["api_key_env"])),
            "organization_env": str(loaded_openai.get("organization_env", default_openai["organization_env"])),
            "project_env": str(loaded_openai.get("project_env", default_openai["project_env"])),
        },
        "config_path": str(config_path) if config_path else None,
    }
