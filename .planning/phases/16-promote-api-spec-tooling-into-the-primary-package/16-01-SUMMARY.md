---
phase: 16-promote-api-spec-tooling-into-the-primary-package
plan: 01
requirements-completed:
  - PROM-01
completed: 2026-04-08
---

# Phase 16 Plan 01 Summary

- Promoted the minimal verified API-spec runtime spine into the repository root under `scripts/`, `configs/`, and `assets/` instead of keeping the primary execution surface snapshot-only.
- Switched the repo-root wrapper in `scripts/docapi.py` to prefer the promoted primary CLI in `scripts/docapi_cli.py`, while still keeping the unpacked snapshot available as a fallback/reference baseline.
- Added the shared runtime/path bridge in `docapi_runtime_bridge.py` so repo root, snapshot root, and Phase 1 fixture resolution no longer drift across wrappers, batch helpers, and tests.
- Promoted supporting regression coverage into repo-root `tests/`, including wrapper preference checks, API-config build coverage, workbook validation coverage, glossary extraction coverage, and a fixture-backed `docapi run` smoke path.
- Kept the current tuned XLSX generation behavior intact: this phase promoted the runtime surface and packaging shape without rewriting the workbook-generation semantics that were already verified in the snapshot baseline.
