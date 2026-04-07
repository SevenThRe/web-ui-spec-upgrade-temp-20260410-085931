---
phase: 1
slug: api-scan-entry
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-07
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | `web-ui-spec-unpacked-20260327/pyproject.toml` provides editable-install metadata; tests live under `web-ui-spec-unpacked-20260327/tests/` |
| **Quick run command** | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py -q` |
| **Full suite command** | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py -q` |
| **Estimated runtime** | ~20 seconds |

---

## Sampling Rate

- **After Wave 1 / Plan 01 commits:** Run `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py -q`
- **After Wave 2 / Plan 02 commits:** Run `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py -q`
- **After Wave 3 / Plan 03 commits:** Run `python -m pytest web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py -q`
- **Before `$gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 20 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | PIPE-01 | packaging smoke | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py -q` | ❌ pending creation | ⬜ pending |
| 01-01-02 | 01 | 1 | PIPE-01 | unit | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_scan.py -q` | ❌ pending creation | ⬜ pending |
| 01-02-01 | 02 | 2 | PIPE-01, PIPE-02 | integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py -q -k selection` | ❌ pending creation | ⬜ pending |
| 01-02-02 | 02 | 2 | PIPE-02 | integration | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_generate_analysis_artifacts.py -q` | ❌ pending creation | ⬜ pending |
| 01-03-01 | 03 | 3 | PIPE-03 | golden | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_build_api_config_from_analysis.py -q` | ❌ pending creation | ⬜ pending |
| 01-03-02 | 03 | 3 | PIPE-02, PIPE-03 | e2e smoke | `python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_generate_smoke.py -q` | ❌ pending creation | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] No separate Wave 0 plan is required; test infrastructure is created in Plan `01-01` alongside the packaged CLI entrypoint.
- [ ] `web-ui-spec-unpacked-20260327/tests/fixtures/phase1/` must include controller, mapper, XML, and expected JSON fixtures before Wave 2 begins.
- [ ] `web-ui-spec-unpacked-20260327/pyproject.toml` must support editable install so `docapi` and the pytest suite run against the same package layout.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Interactive numbered selection output is operator-friendly and matches the chosen candidate | PIPE-01 | Terminal UX formatting and confirmation prompts are difficult to lock down with only structural assertions in the first pass | Run `docapi generate --path <fixture-controller-dir>`, confirm the numbered list shows method, path, summary, controller, and confidence labels, then choose one candidate and verify the same candidate appears in `manifest.json.selected_api` |
| Baseline `api_config.json` remains clean while uncertainty stays in audit artifacts | PIPE-03 | Requires human review of whether evidence and warnings are separated cleanly between `api_config.json`, `analysis.json`, and `manifest.json` | Generate artifacts for a fixture with ambiguous Map keys, open the three JSON files, and confirm uncertainty notes are not injected into end-user-facing fields such as `cover.api_name` or parameter descriptions unless explicitly marked |

---

## Validation Sign-Off

- [ ] All tasks have automated verification commands or a named manual check
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 1 creates the fixtures and install path required by Waves 2 and 3
- [ ] No watch-mode flags
- [ ] Feedback latency < 20s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
