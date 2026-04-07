# Phase 1: API Scan Entry - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the deterministic API scan-and-draft foundation for backend package selection. Phase 1 covers:

- accepting a backend target via explicit CLI inputs
- discovering concrete API candidates
- letting the user choose one or more APIs
- generating predictable run artifacts for each chosen API
- producing a deterministic baseline `analysis.json` and `api_config.json`

Phase 1 does not redefine the product around direct end-user Excel generation. The long-term CLI direction is a default user path that ends in `xlsx`, but Phase 1 itself is responsible for reliable `scan / analyze / draft(api_config)` behavior first.

</domain>

<decisions>
## Implementation Decisions

### CLI Delivery And Product Shape
- The tool is packaged as a Python package with a console entrypoint.
- Developer workflow uses editable install.
- Release workflow uses versioned wheel artifacts.
- `pipx` support is desirable later, but Phase 1 should not depend on it.
- Do not build a standalone `exe` in this phase.
- Do not implement in-app self-update.
- The product direction is a single user-facing command family, but with advanced stage commands available for debugging and maintenance.

### CLI Command Structure
- Use a dual-layer command model.
- Primary daily-use entrypoint is `docapi generate`.
- Keep lower-level commands available for engineering and troubleshooting, including `scan`, `analyze`, `draft`, and later `export`.
- The CLI is interactive by default.
- Also support non-interactive execution through explicit flags such as `--yes`, `--pick`, and `--non-interactive`.

### CLI Inputs And Selection Flow
- Accept explicit input modes rather than auto-detecting by a single ambiguous argument.
- Use explicit flags such as `--api`, `--package`, and `--path`.
- Supported targets are:
- API path
- Java package
- file or directory path
- If the target resolves to multiple API candidates, show a numbered list.
- Default selection behavior is single-choice generation.
- Also allow multi-select input such as `1,3,5`.
- Do not default to full-batch generation when multiple APIs are found.
- If an explicit API path resolves to exactly one API, still ask for confirmation before generation.

### User Configuration And Output Root
- On first run, initialize CLI configuration instead of forcing install-time hardcoding.
- The CLI should prompt for a default output directory on first run.
- If the user skips configuration, fall back to the system Downloads directory.
- Allow per-run override through `--output-dir`.

### Scan Result Presentation
- Treat a single API endpoint as the selection unit.
- Deduplicate candidates by `HTTP method + API path`.
- Default candidate list should be an operator-friendly summary, not a debug dump.
- Each candidate row should show:
- index
- method and path
- short title or description
- controller class name or method name
- confidence label
- Short titles should come from code comments or annotations first, then from method-name inference.
- Confidence should be shown as simple `HIGH / MEDIUM / LOW` labels by default.
- Detailed evidence sources should only appear in verbose mode.
- If no API is discovered, fail clearly and suggest the next action instead of auto-expanding the search scope.

### Run Artifact Contract
- Every execution produces an isolated run directory.
- Use a naming convention of `timestamp + API identifier`.
- If one command selects multiple APIs, create one run directory per API rather than a nested batch tree.
- Each run directory must contain:
- `scan.json`
- `analysis.json`
- `api_config.json`
- `manifest.json`
- `manifest.json` is the run index and must record input mode, chosen API, timestamps, tool version, and artifact paths.

### Baseline Config Depth And Fidelity Strategy
- Phase 1 should generate an export-capable baseline config, not only a thin parameter list.
- The baseline `api_config.json` should include these major sections when deterministically derivable:
- `cover`
- `api_info`
- `request_params`
- `response_params`
- `overview`
- `sequence`
- `processing_detail`
- `sequence` and `processing_detail` in Phase 1 are rule-based baseline drafts, not a claim of perfect semantic reconstruction.
- Keep the export-facing `api_config.json` relatively clean for downstream generators.
- Preserve evidence, confidence, conflicts, and uncertainty outside the clean export contract.
- Use a dual-file strategy:
- `api_config.json` is the resolved draft for generators
- `analysis.json` plus `manifest.json` preserve field evidence, confidence, unresolved conflicts, and execution metadata

### Extraction Fidelity Assumptions
- GitNexus should be used primarily to narrow scope and locate relevant files, not as the source of truth for payload semantics.
- Deterministic payload extraction should continue to rely on explicit code evidence such as:
- controller mappings
- Java `Map.get(...)` and `Map.put(...)`
- service-method schema walking
- MyBatis XML `#{...}` inputs and result mappings
- Vue request and response evidence when available
- The current extraction result is valuable but not fully lossless.
- Planning should prioritize improvements that raise fidelity:
- broader controller endpoint parsing
- retaining multi-source evidence instead of flattening too early
- distinguishing client request fields from server-injected fields
- consistency checks between front-end, back-end, and MyBatis evidence

### Claude's Discretion
- Exact naming of internal subcommands beyond the locked examples.
- Exact config file storage location for first-run CLI settings.
- Exact prompt wording and terminal formatting for candidate selection and confirmation.
- Exact schema shape of `manifest.json`, as long as it records run metadata, selection result, and artifact paths.
- Exact structure used in `analysis.json` to preserve evidence and uncertainty, as long as it stays auditable and machine-readable.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase Scope And Product Constraints
- `.planning/ROADMAP.md` — Phase 1 scope boundary, success criteria, and the handoff to later phases.
- `.planning/REQUIREMENTS.md` — `PIPE-01`, `PIPE-02`, and `PIPE-03` define the hard deliverables for this phase.
- `.planning/PROJECT.md` — Local-first, auditability, deterministic extraction, and CLI-first constraints.

### Existing Documentation And Extraction Rules
- `web-ui-spec/references/code2excel-protocol.md` — Confidence model, Map-key extraction rules, uncertainty handling, and known pitfalls for legacy Map-based projects.
- `web-ui-spec-unpacked-20260327/commands/docapi.md` — Existing command intent and user-flow expectations that should be preserved or cleanly superseded.

### Existing Generator Contract
- `web-ui-spec-unpacked-20260327/configs/project_config.json` — Shared project metadata defaults used by the current generator stack.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `web-ui-spec-unpacked-20260327/scripts/analyze_code.py`: already resolves controllers, services, mappers, XML files, and request or response field candidates.
- `web-ui-spec-unpacked-20260327/scripts/gitnexus_adapter.py`: already narrows scope across front and back repositories and returns candidate files for hybrid analysis.
- `web-ui-spec-unpacked-20260327/scripts/batch_api_spec.py`: already provides a simple batch scan and summary pattern that can inform run indexing and later bulk flows.
- `web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`: already consumes a rich API config and generates Excel workbooks, so Phase 1 should shape its draft config toward this consumer.

### Established Patterns
- Deterministic extraction is preferred over LLM-first extraction.
- Confidence labels are already part of the analysis model and should remain first-class.
- Existing scripts already assume JSON intermediate artifacts and template-driven export.
- Current code favors local files and explicit evidence over opaque inference.

### Integration Points
- The new CLI should wrap `analyze_code.py` instead of replacing its extraction core in Phase 1.
- The CLI should preserve a clean handoff path into `generate_api_spec.py` for later one-click export behavior.
- Progress-workbook naming and template defaults already exist in the export layer and should remain compatible with the Phase 1 draft output.

</code_context>

<specifics>
## Specific Ideas

- Preferred daily UX is explicit, low-ambiguity CLI usage such as:
- `docapi generate --api "..."`
- `docapi generate --package "..."`
- `docapi generate --path "..."`
- The tool should feel usable by ordinary engineers who mainly want a final workbook, but the implementation plan must still respect the milestone boundary and stabilize intermediate artifacts first.
- The project should evolve toward a user-facing default flow that ends in `xlsx`, while keeping engineering-facing stage commands for analysis and troubleshooting.

</specifics>

<deferred>
## Deferred Ideas

- Add first-class UI design workbook generation in a later phase or milestone. Phase 1 is API-only.
- Revisit `pipx` as a polished installation path after the package and wheel workflow is stable.
- Revisit a one-command default `xlsx` export as the primary product path in the later pipeline phase that owns export orchestration.

</deferred>

---

*Phase: 01-api-scan-entry*
*Context gathered: 2026-04-07*
