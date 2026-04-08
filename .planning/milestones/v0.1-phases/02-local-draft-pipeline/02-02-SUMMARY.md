---
phase: 02-local-draft-pipeline
plan: 02
subsystem: infra
tags: [packaging, pyproject, dependencies, assets]
requires:
  - phase: 02-local-draft-pipeline
    provides: export stage integrated into CLI generate flow
provides:
  - runtime dependency declaration for workbook export
  - packaged path fallback for config/template lookup
affects: [cross-machine-installs, phase-2-provider]
tech-stack:
  added: [importlib.resources fallback resolution]
  patterns: [repo-first then packaged path resolution]
key-files:
  created: []
  modified:
    - web-ui-spec-unpacked-20260327/pyproject.toml
    - web-ui-spec-unpacked-20260327/scripts/export_api_spec.py
key-decisions:
  - "Runtime dependency `openpyxl` is explicitly declared in `pyproject.toml` to avoid clean-machine export failures."
  - "Path resolution order is repo checkout first, packaged install fallback second."
patterns-established:
  - "Cross-machine install assumptions are documented as Python package workflow rather than standalone exe."
requirements-completed: [PIPE-04]
duration: 9 min
completed: 2026-04-08
---

# Phase 02 Plan 02 Summary

**Packaging and installability were hardened so workbook export no longer depends on undeclared runtime prerequisites.**

## Accomplishments
- Added `openpyxl>=3.1.2` under project dependencies.
- Updated setuptools package metadata to include provider subpackage and package-data intent for template/config files.
- Added packaged fallback path resolution using `importlib.resources` in export helper.

## Task Commits
1. Task 1: Declared runtime dependency for export path (workspace edits, no atomic commit in this execution run)
2. Task 2: Added packaged fallback resolution for config/template assets (workspace edits, no atomic commit in this execution run)

## Next Phase Readiness
- Provider config and local model hooks can now assume dependency/install baseline is explicit.
