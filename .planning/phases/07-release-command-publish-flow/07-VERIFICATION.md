---
phase: 07-release-command-publish-flow
status: passed
verified_at: 2026-04-08T10:00:00+09:00
verified_by: Codex
requirements_accounted_for:
  - REL-01
  - REL-02
evidence:
  automated:
    - "python -m pytest web-ui-spec-unpacked-20260327/tests/test_docapi_distribution.py -q"
  practical:
    - "python -m web-ui-spec-unpacked-20260327.scripts.docapi_cli release --output-dir tmp_docapi_release --base-url https://example.com/docapi/v0.2.0 --json"
---

# Phase 07 Verification

Maintainer release artifacts are reproducibly generated from one command.
