# Phase 16: Promote API-spec tooling into the primary package - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Promote a proven subset of the API-spec pipeline from `web-ui-spec-unpacked-20260327/` into the repository's primary package surface so operators can run the promoted flow without depending on the unpacked snapshot layout directly.

</domain>

<decisions>
## Implementation Decisions

### Promotion scope
- Do not promote the entire unpacked snapshot wholesale.
- Start with the smallest stable API-spec spine that can prove end-to-end value:
  - CLI entrypoint or equivalent promoted command surface
  - analysis to `api_config` build path
  - workbook export
  - workbook validation
  - glossary extraction/loading needed by the promoted flow
- Keep repo-local batch-team orchestration in `skills/docapi-batch-runner/` for now; promotion of that surface belongs to later phases unless a minimal hook is required.

### Package target
- The promoted surface should live in the primary package/repo source of truth, not remain snapshot-only.
- Promotion must keep explicit asset/config/runtime packaging in mind instead of relying on loose repo-relative paths.
- Snapshot code remains the reference baseline during the phase, not the destination.

### Verification contract
- Promotion is not complete until a fixture-backed or real promoted generate/validate flow proves parity with the current snapshot path.
- Identify and document snapshot-only assumptions explicitly when they cannot be promoted cleanly in this phase.

### Claude's Discretion
- Exact promoted module layout
- Whether the promoted user surface lands as a new command family or a minimal primary-package wrapper
- Which helper modules stay snapshot-only for now

</decisions>

<specifics>
## Specific Ideas

- Reuse the existing fixture-backed `aplAprList/show` path as the first promoted smoke test.
- Compare current `web-ui-spec/` structure with the unpacked `docapi-tools` packaging so promoted code does not break the existing UI-spec lane.
- Favor additive promotion over destructive relocation; keep the snapshot runnable until parity is proven.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Primary package surface
- `web-ui-spec/SKILL.md`
- `web-ui-spec/scripts/analyze_code.py`
- `web-ui-spec/scripts/generate_from_template.py`
- `web-ui-spec/scripts/validate_spec.py`

### Snapshot API-spec surface
- `web-ui-spec-unpacked-20260327/commands/docapi.md`
- `web-ui-spec-unpacked-20260327/pyproject.toml`
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py`
- `web-ui-spec-unpacked-20260327/scripts/build_api_config_from_analysis.py`
- `web-ui-spec-unpacked-20260327/scripts/generate_api_spec.py`
- `web-ui-spec-unpacked-20260327/scripts/validate_api_workbook.py`
- `web-ui-spec-unpacked-20260327/scripts/extract_project_glossary.py`

### Current batch-team context
- `.planning/milestones/v0.3-ROADMAP.md`
- `.planning/milestones/v0.3-MILESTONE-AUDIT.md`
- `skills/docapi-batch-runner/SKILL.md`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- The unpacked snapshot already contains a packaged `docapi-tools` layout with `pyproject.toml`, script entrypoints, packaged assets, and test coverage.
- The primary `web-ui-spec/` package currently focuses on UI-spec generation and has separate assets, references, and scripts.
- v0.3 batch-team tooling already assumes the API-spec runtime still lives under the unpacked snapshot.

### Established Patterns
- Promotion should be intentional and verified, not a blind directory move.
- Scripts and JSON artifacts remain the source of truth.
- Generated artifacts should remain outside tracked source unless explicitly promoted.

### Integration Points
- Promotion likely touches package layout, entrypoints, asset/config packaging, and smoke-test commands.
- Phase 17 will build the operator-facing workflow surface on top of whatever Phase 16 promotes.
- Phase 19 historical workbook comparison will likely depend on the promoted validation surface, so validation-related modules should not stay hidden in the snapshot forever.

</code_context>

<deferred>
## Deferred Ideas

- Full promotion of repo-local batch-team orchestration into the primary package
- Browser-first or graphical operator surface
- Automatic snapshot retirement immediately after first promotion pass

</deferred>

---

*Phase: 16-promote-api-spec-tooling-into-the-primary-package*
*Context gathered: 2026-04-08*
