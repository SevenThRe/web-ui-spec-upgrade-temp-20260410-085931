---
phase: 2
slug: local-draft-pipeline
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-07
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest |
| **Config file** | [web-ui-spec-unpacked-20260327/pyproject.toml](C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\web-ui-spec-unpacked-20260327\pyproject.toml) |
| **Quick run command** | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py -q` |
| **Full suite command** | `python -m pytest web-ui-spec-unpacked-20260327/tests -q` |
| **Estimated runtime** | ~20 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py -q`
- **After every plan wave:** Run `python -m pytest web-ui-spec-unpacked-20260327/tests -q`
- **Before `$gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | PIPE-04 | integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py -q` | ✅ | ⬜ pending |
| 02-01-02 | 01 | 1 | PIPE-04 | integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py -q` | ✅ | ⬜ pending |
| 02-02-01 | 02 | 1 | PIPE-04 | unit+integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py -q` | ❌ W0 |
| 02-02-02 | 02 | 1 | PIPE-04 | integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py -q` | ❌ W0 |
| 02-03-01 | 03 | 2 | LLM-01, LLM-02 | unit | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_provider_config.py -q` | ❌ W0 |
| 02-03-02 | 03 | 2 | LLM-02 | integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py web-ui-spec-unpacked-20260327/tests/test_docapi_provider_config.py -q` | ❌ W0 |
| 02-04-01 | 04 | 3 | LLM-01, LLM-03 | unit | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_ollama_provider.py -q` | ❌ W0 |
| 02-04-02 | 04 | 3 | LLM-03 | integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_provider_config.py web-ui-spec-unpacked-20260327/tests/test_docapi_ollama_provider.py -q` | ❌ W0 |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `web-ui-spec-unpacked-20260327/tests/test_docapi_export_pipeline.py` — export helper and workbook validation coverage for `PIPE-04`
- [ ] `web-ui-spec-unpacked-20260327/tests/test_docapi_provider_config.py` — provider config parsing, no-model defaults, and manifest/audit artifact assertions for `LLM-01` and `LLM-02`
- [ ] `web-ui-spec-unpacked-20260327/tests/test_docapi_ollama_provider.py` — Ollama client behavior, timeout/failure handling, and audit payload persistence for `LLM-01` and `LLM-03`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Editable-install quickstart remains accurate on a different machine layout | PIPE-04 | Requires a user-style shell environment with repo checkout and PATH behavior | Follow [web-ui-spec-unpacked-20260327/docs/docapi-cli-quickstart.md](C:\Users\ISI202502\Desktop\web-ui-spec-upgrade\web-ui-spec-unpacked-20260327\docs\docapi-cli-quickstart.md) on a clean checkout, confirm `docapi generate` reaches workbook output, and note any missing dependency or path step |
| Ollama-backed run produces readable local audit artifacts | LLM-01, LLM-03 | Needs a live local provider process and model availability | Start Ollama locally, run `docapi generate --provider ollama ...`, and confirm prompt, response, and decision artifacts are readable under the run directory without cloud dependency |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
