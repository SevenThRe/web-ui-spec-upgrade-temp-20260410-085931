from __future__ import annotations

import json
from pathlib import Path

from scripts.docapi_cli import SelectionResult, run_provider_stage
from scripts.provider_audit import write_stage_artifacts
from scripts.providers.ollama_provider import OllamaProvider
from scripts.providers.openai_provider import OpenAIProvider, resolve_openai_auth


class _FakeHttpResponse:
    def __init__(self, payload, *, headers: dict | None = None) -> None:  # noqa: ANN001
        self._payload = payload
        self.headers = headers or {}

    def read(self) -> bytes:
        if isinstance(self._payload, bytes):
            return self._payload
        if isinstance(self._payload, str):
            return self._payload.encode("utf-8")
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


def test_ollama_provider_generate_text_parses_payload(monkeypatch) -> None:
    payload = {
        "response": "ok",
        "prompt_eval_count": 12,
        "eval_count": 34,
    }

    def fake_urlopen(req, timeout):  # noqa: ANN001
        assert timeout == 3
        return _FakeHttpResponse(payload)

    monkeypatch.setattr("scripts.providers.ollama_provider.request.urlopen", fake_urlopen)
    provider = OllamaProvider(base_url="http://127.0.0.1:11434", model="llama3.1", timeout_sec=3)
    result = provider.generate_text("hello")

    assert result["text"] == "ok"
    assert result["usage"]["prompt_eval_count"] == 12
    assert result["usage"]["eval_count"] == 34


def test_openai_provider_generate_text_parses_payload(monkeypatch) -> None:
    payload = {
        "id": "resp_123",
        "output": [
            {
                "type": "message",
                "content": [
                    {
                        "type": "output_text",
                        "text": "ok",
                    }
                ],
            }
        ],
        "usage": {
            "input_tokens": 12,
            "output_tokens": 34,
        },
    }

    def fake_urlopen(req, timeout):  # noqa: ANN001
        assert timeout == 5
        assert req.full_url.endswith("/responses")
        assert req.headers["Authorization"].startswith("Bearer ")
        request_payload = json.loads(req.data.decode("utf-8"))
        assert request_payload["instructions"] == "Follow the user prompt exactly and return plain text only."
        assert request_payload["input"][0]["role"] == "user"
        assert request_payload["input"][0]["content"][0]["type"] == "input_text"
        assert request_payload["input"][0]["content"][0]["text"] == "hello"
        return _FakeHttpResponse(payload)

    monkeypatch.setattr("scripts.providers.openai_provider.request.urlopen", fake_urlopen)
    provider = OpenAIProvider(
        api_key="test-key",
        model="gpt-5-codex",
        base_url="https://api.openai.com/v1",
        timeout_sec=5,
    )
    result = provider.generate_text("hello")

    assert result["text"] == "ok"
    assert result["usage"]["input_tokens"] == 12
    assert result["usage"]["output_tokens"] == 34


def test_openai_provider_generate_text_parses_sse_payload(monkeypatch) -> None:
    payload = "\n".join(
        [
            'event: response.output_text.delta',
            'data: {"type":"response.output_text.delta","delta":"he"}',
            "",
            'event: response.output_text.delta',
            'data: {"type":"response.output_text.delta","delta":"llo"}',
            "",
            'event: response.completed',
            'data: {"type":"response.completed","response":{"id":"resp_123","usage":{"input_tokens":12,"output_tokens":34}}}',
            "",
        ]
    )

    def fake_urlopen(req, timeout):  # noqa: ANN001
        assert timeout == 5
        return _FakeHttpResponse(payload, headers={"Content-Type": "text/event-stream"})

    monkeypatch.setattr("scripts.providers.openai_provider.request.urlopen", fake_urlopen)
    provider = OpenAIProvider(
        api_key="test-key",
        model="gpt-5-codex",
        base_url="https://api.openai.com/v1",
        timeout_sec=5,
    )
    result = provider.generate_text("hello")

    assert result["text"] == "hello"
    assert result["usage"]["input_tokens"] == 12
    assert result["usage"]["output_tokens"] == 34


def test_openai_provider_can_fallback_to_codex_auth(monkeypatch, tmp_path: Path) -> None:
    auth_path = tmp_path / "auth.json"
    auth_path.write_text(
        json.dumps({"OPENAI_API_KEY": "sk-from-auth"}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("scripts.providers.openai_provider._codex_auth_path", lambda: auth_path)

    provider = OpenAIProvider.from_settings(
        {
            "openai": {
                "base_url": "https://api.openai.com/v1",
                "model": "gpt-5-codex",
                "timeout_sec": 60,
                "api_key_env": "OPENAI_API_KEY",
                "organization_env": "OPENAI_ORG_ID",
                "project_env": "OPENAI_PROJECT",
            }
        }
    )

    assert provider.api_key == "sk-from-auth"

    auth = resolve_openai_auth(
        {
            "api_key_env": "OPENAI_API_KEY",
        },
        auth_path=auth_path,
    )
    assert auth["auth_source"] == "codex_auth"
    assert auth["auth_path"] == str(auth_path)


def test_provider_audit_writes_prompt_response_and_decision(tmp_path: Path) -> None:
    write_stage_artifacts(
        tmp_path,
        stage="draft_enhancement",
        prompt="prompt text",
        response={"text": "result"},
        decision={"applied": False, "reason": "phase2"},
    )

    assert (tmp_path / "audit.jsonl").exists()
    assert (tmp_path / "llm" / "prompts" / "draft_enhancement.md").exists()
    assert (tmp_path / "llm" / "responses" / "draft_enhancement.json").exists()
    assert (tmp_path / "llm" / "decisions" / "draft_enhancement.json").exists()


def test_run_provider_stage_creates_local_artifacts_with_stubbed_ollama(monkeypatch, tmp_path: Path) -> None:
    def fake_generate_text(self, prompt: str):  # noqa: ANN001
        assert "High-priority context files" in prompt
        return {"text": "advice", "raw": {"response": "advice"}, "usage": None}

    monkeypatch.setattr("scripts.providers.ollama_provider.OllamaProvider.generate_text", fake_generate_text)
    selection = SelectionResult(
        candidate={
            "id": "api_aplaprlist_show",
            "method": "POST",
            "path": "/api/aplAprList/show",
            "summary": "show",
            "controller_class": "AplAprListController",
            "controller_method": "show",
            "confidence": "HIGH",
        },
        selected_index=1,
    )
    analysis_payload = {
        "analysis": {
            "llm_context_files": [
                {"type": "xml", "priority": 1, "path": "C:/work/AplAprListMapper.xml"},
            ]
        }
    }

    pipeline_steps, artifacts = run_provider_stage(
        run_dir=tmp_path,
        selection=selection,
        analysis_payload=analysis_payload,
        provider_settings={
            "name": "ollama",
            "config_path": None,
            "ollama": {
                "base_url": "http://127.0.0.1:11434",
                "model": "llama3.1",
                "timeout_sec": 30,
            },
        },
    )

    assert pipeline_steps[0]["status"] == "completed"
    assert artifacts is not None
    assert (tmp_path / artifacts["prompt"]).exists()
    assert (tmp_path / artifacts["response"]).exists()
    assert (tmp_path / artifacts["decision"]).exists()
    assert (tmp_path / "audit.jsonl").exists()


def test_run_provider_stage_creates_local_artifacts_with_stubbed_openai(monkeypatch, tmp_path: Path) -> None:
    def fake_generate_text(self, prompt: str):  # noqa: ANN001
        assert "High-priority context files" in prompt
        return {"text": "advice", "raw": {"id": "resp_1"}, "usage": {"input_tokens": 10}}

    monkeypatch.setattr("scripts.providers.openai_provider.OpenAIProvider.generate_text", fake_generate_text)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    selection = SelectionResult(
        candidate={
            "id": "api_aplaprlist_show",
            "method": "POST",
            "path": "/api/aplAprList/show",
            "summary": "show",
            "controller_class": "AplAprListController",
            "controller_method": "show",
            "confidence": "HIGH",
        },
        selected_index=1,
    )
    analysis_payload = {
        "analysis": {
            "llm_context_files": [
                {"type": "xml", "priority": 1, "path": "C:/work/AplAprListMapper.xml"},
            ]
        }
    }

    pipeline_steps, artifacts = run_provider_stage(
        run_dir=tmp_path,
        selection=selection,
        analysis_payload=analysis_payload,
        provider_settings={
            "name": "openai",
            "config_path": None,
            "openai": {
                "base_url": "https://api.openai.com/v1",
                "model": "gpt-5-codex",
                "timeout_sec": 60,
                "api_key_env": "OPENAI_API_KEY",
                "organization_env": "OPENAI_ORG_ID",
                "project_env": "OPENAI_PROJECT",
            },
        },
    )

    assert pipeline_steps[0]["status"] == "completed"
    assert pipeline_steps[0]["provider"] == "openai"
    assert artifacts is not None
    assert (tmp_path / artifacts["prompt"]).exists()
    assert (tmp_path / artifacts["response"]).exists()
    assert (tmp_path / artifacts["decision"]).exists()
