from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib import error, request


def _codex_auth_path() -> Path:
    return (Path.home() / ".codex" / "auth.json").resolve()


def _load_api_key_from_codex_auth(auth_path: Path | None = None) -> str:
    path = auth_path or _codex_auth_path()
    if not path.exists():
        return ""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return ""
    if not isinstance(payload, dict):
        return ""
    return str(payload.get("OPENAI_API_KEY", "")).strip()


def resolve_openai_auth(
    openai_settings: dict[str, Any],
    *,
    auth_path: Path | None = None,
) -> dict[str, Any]:
    api_key_env = str(openai_settings.get("api_key_env", "OPENAI_API_KEY")).strip() or "OPENAI_API_KEY"
    api_key = os.environ.get(api_key_env, "").strip()
    if api_key:
        return {
            "api_key": api_key,
            "auth_source": f"env:{api_key_env}",
            "auth_path": None,
        }

    resolved_auth_path = auth_path or _codex_auth_path()
    api_key = _load_api_key_from_codex_auth(resolved_auth_path)
    if api_key:
        return {
            "api_key": api_key,
            "auth_source": "codex_auth",
            "auth_path": str(resolved_auth_path),
        }

    return {
        "api_key": "",
        "auth_source": "missing",
        "auth_path": str(resolved_auth_path),
    }


class OpenAIProvider:
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_sec: int = 60,
        organization: str | None = None,
        project: str | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_sec = timeout_sec
        self.organization = organization
        self.project = project

    @classmethod
    def from_settings(cls, settings: dict[str, Any]) -> "OpenAIProvider":
        openai_settings = settings.get("openai", {})
        auth = resolve_openai_auth(openai_settings)
        api_key_env = str(openai_settings.get("api_key_env", "OPENAI_API_KEY")).strip() or "OPENAI_API_KEY"
        api_key = str(auth["api_key"]).strip()
        if not api_key:
            raise RuntimeError(
                f"OpenAI API key was not found in env `{api_key_env}` or Codex auth.json"
            )

        organization = None
        organization_env = str(openai_settings.get("organization_env", "")).strip()
        if organization_env:
            organization = os.environ.get(organization_env, "").strip() or None

        project = None
        project_env = str(openai_settings.get("project_env", "")).strip()
        if project_env:
            project = os.environ.get(project_env, "").strip() or None

        return cls(
            api_key=api_key,
            model=str(openai_settings.get("model", "gpt-5-codex")),
            base_url=str(openai_settings.get("base_url", "https://api.openai.com/v1")),
            timeout_sec=int(openai_settings.get("timeout_sec", 60)),
            organization=organization,
            project=project,
        )

    def generate_text(self, prompt: str) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "instructions": "Follow the user prompt exactly and return plain text only.",
            "input": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": prompt,
                        }
                    ],
                }
            ],
        }
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        if self.organization:
            headers["OpenAI-Organization"] = self.organization
        if self.project:
            headers["OpenAI-Project"] = self.project

        req = request.Request(
            f"{self.base_url}/responses",
            data=body,
            headers=headers,
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.timeout_sec) as resp:
                content_type = str(resp.headers.get("Content-Type", "")).lower()
                raw_body = resp.read().decode("utf-8")
        except error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace") if hasattr(exc, "read") else str(exc)
            raise RuntimeError(f"OpenAI request failed with HTTP {exc.code}: {error_body}") from exc
        except error.URLError as exc:
            raise RuntimeError(f"unable to reach OpenAI API at {self.base_url}: {exc}") from exc
        except TimeoutError as exc:
            raise RuntimeError(f"OpenAI request timed out after {self.timeout_sec}s") from exc

        try:
            if "text/event-stream" in content_type:
                payload_json = self._parse_event_stream(raw_body)
            else:
                payload_json = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise RuntimeError("OpenAI returned non-JSON response") from exc

        text = self._extract_text(payload_json)
        usage = payload_json.get("usage")

        return {
            "text": text,
            "raw": payload_json,
            "usage": usage,
        }

    def _parse_event_stream(self, raw_body: str) -> dict[str, Any]:
        final_text = ""
        delta_parts: list[str] = []
        completed_response: dict[str, Any] | None = None

        for raw_line in raw_body.splitlines():
            line = raw_line.strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if not data or data == "[DONE]":
                continue
            try:
                event_payload = json.loads(data)
            except json.JSONDecodeError:
                continue

            event_type = str(event_payload.get("type", "")).strip()
            if event_type == "response.output_text.delta":
                delta = event_payload.get("delta")
                if isinstance(delta, str):
                    delta_parts.append(delta)
            elif event_type == "response.output_text.done":
                text = event_payload.get("text")
                if isinstance(text, str):
                    final_text = text
            elif event_type == "response.completed":
                response_payload = event_payload.get("response")
                if isinstance(response_payload, dict):
                    completed_response = response_payload

        payload_json = dict(completed_response or {})
        if not final_text and delta_parts:
            final_text = "".join(delta_parts)
        if final_text:
            payload_json["output_text"] = final_text
        return payload_json

    def _extract_text(self, payload_json: dict[str, Any]) -> str:
        output_text = payload_json.get("output_text")
        if isinstance(output_text, str) and output_text:
            return output_text

        texts: list[str] = []
        for item in payload_json.get("output", []) or []:
            if not isinstance(item, dict):
                continue
            for content in item.get("content", []) or []:
                if not isinstance(content, dict):
                    continue
                content_type = str(content.get("type") or "")
                if content_type in {"output_text", "text"}:
                    text = content.get("text")
                    if isinstance(text, str) and text:
                        texts.append(text)

        if texts:
            return "\n".join(texts)

        choices = payload_json.get("choices")
        if isinstance(choices, list):
            for choice in choices:
                if not isinstance(choice, dict):
                    continue
                message = choice.get("message")
                if isinstance(message, dict):
                    content = message.get("content")
                    if isinstance(content, str) and content:
                        return content

        return ""
