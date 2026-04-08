# Phase 2: Local Draft Pipeline - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning
**Source:** Follow-up user direction after Phase 1 completion

<domain>
## Phase Boundary

Phase 2 should turn the Phase 1 CLI core into a more usable cross-machine product flow.

This phase owns:
- extending `docapi generate` from Phase 1 draft artifacts to final Excel workbook generation
- making the CLI practical for users on machines other than the original development box
- introducing pluggable local model configuration, with deterministic no-model fallback preserved
- storing prompts, model outputs, and stage decisions as local auditable artifacts

This phase does not own:
- self-update or hot update infrastructure
- standalone `exe` packaging
- cloud-only provider support

</domain>

<decisions>
## Implementation Decisions

### Cross-Machine Usability
- Phase 2 must not assume the user is on the original developer machine.
- CLI usage and docs must rely on user-provided paths, not hardcoded local absolute paths.
- The install and run flow should be understandable for another developer with their own repository checkout.
- Prefer documentation and packaging improvements that reduce setup friction, but do not require a standalone installer in this phase.

### Productization Priority
- The user wants both a practical install/run guide for current CLI usage and a productized next step.
- Phase 2 should prioritize a usable one-command flow over cosmetic packaging work.
- The result should feel more like a real CLI product, even if still distributed as a Python package.

### One-Command Flow
- `docapi generate` should become the main daily-use path.
- Phase 2 should extend it from `api_config.json` output to final Excel workbook generation.
- Phase 1 stage commands (`scan`, `analyze`, `draft`) should remain available for debugging and maintenance.

### Local Model Provider Scope
- Ollama-compatible local provider support is the first-class model path.
- The provider abstraction must be configurable rather than hardcoded into the pipeline.
- No-model mode must remain valid and continue to produce deterministic outputs for scan, analysis, draft, and export.

### Auditability
- Prompt inputs, model outputs, stage decisions, and run metadata must be stored locally as artifacts.
- Phase 2 should preserve the existing run-directory model rather than replacing it with opaque state.

### Update Mechanism
- Do not implement hot update or self-update in Phase 2.
- If packaging improvements are needed, focus on installability and reproducibility rather than automatic update behavior.

### Claude's Discretion
- Exact config file schema for provider settings and run toggles.
- Exact artifact names for prompt/model logs, as long as they are auditable and local.
- Exact command and option names for enabling provider mode versus no-model mode.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase Scope And Requirements
- `.planning/ROADMAP.md` — Phase 2 goal and success criteria.
- `.planning/REQUIREMENTS.md` — `PIPE-04`, `LLM-01`, `LLM-02`, and `LLM-03`.
- `.planning/PROJECT.md` — local-first, auditability, and brownfield constraints.

### Existing CLI And Generator Contract
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` — current Phase 1 command surface and artifact flow.
- `web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py` — deterministic draft builder contract.
- `web-ui-spec-unpacked-20260327/scripts/api_config_schema.py` — structural validation for baseline config.
- `web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py` — Excel output consumer that Phase 2 should integrate into the main CLI path.
- `web-ui-spec-unpacked-20260327/configs/project_config.json` — current shared defaults.

### User-Facing Usage Expectations
- `web-ui-spec-unpacked-20260327/docs/docapi-cli-quickstart.md` — current install and run guidance for another machine.
- `web-ui-spec-unpacked-20260327/commands/docapi.md` — prior command expectations and batch/single-item concepts.

</canonical_refs>

<specifics>
## Specific Ideas

- Another developer should be able to install the package, point it at their own backend path, and run the end-to-end flow without needing this original machine layout.
- If `docapi` is installed but not on `PATH`, the product guidance should make recovery straightforward.
- Provider configuration should be explicit and local, not hidden in code.
- Export integration should remain compatible with the current Excel generator rather than replacing it.

</specifics>

<deferred>
## Deferred Ideas

- Standalone `exe` packaging
- In-app self-update or hot update
- Cloud-first provider support
- Full browser-based orchestration UI

</deferred>

---

*Phase: 02-local-draft-pipeline*
*Context gathered: 2026-04-07*
