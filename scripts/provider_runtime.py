from __future__ import annotations

from typing import Any

from scripts.providers.ollama_provider import OllamaProvider
from scripts.providers.openai_provider import OpenAIProvider


def create_provider(provider_settings: dict[str, Any]):
    name = str(provider_settings.get("name", "none")).strip().lower()
    if name == "ollama":
        ollama_settings = provider_settings["ollama"]
        return OllamaProvider(
            base_url=ollama_settings["base_url"],
            model=ollama_settings["model"],
            timeout_sec=ollama_settings["timeout_sec"],
        )
    if name == "openai":
        return OpenAIProvider.from_settings(provider_settings)
    if name == "none":
        return None
    raise ValueError(f"Unsupported provider runtime '{name}'.")
