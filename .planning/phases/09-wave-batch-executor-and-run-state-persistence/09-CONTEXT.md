# Phase 9: Wave batch executor and run-state persistence - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Implement a deterministic batch executor for the current docapi workflow. This phase delivers a repo-local execution layer that consumes the existing batch plan output, runs wave-ordered `docapi generate` commands, and persists batch state to disk. It does not redefine the AI team contracts or implement the user feedback loop; those belong to later phases.

</domain>

<decisions>
## Implementation Decisions

### Execution scope
- Build the first executor in `skills/docapi-batch-runner/scripts/`, not inside the primary `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py`.
- Reuse the existing planner output as the input contract rather than inventing a second planning format.
- Treat the current snapshot `docapi` pipeline as the execution root and preserve its existing run directory behavior.

### Wave model
- Execute waves in strict numeric order.
- Keep the first implementation deterministic and restartable before adding true parallel worker management.
- Allow targets within a wave to be represented together, but optimize for safe ordered execution and explicit wave boundaries in state.

### State persistence
- Persist one machine-readable batch execution state artifact that records batch metadata, wave status, target status, command strings, timestamps, and resulting run directories.
- Track enough state to distinguish `planned`, `running`, `passed`, `review`, `failed`, and `skipped` outcomes per target.
- Make the persisted state readable by later summary and feedback tooling instead of relying only on console output.

### Failure handling
- If one target fails, mark it explicitly and continue or stop based on a deterministic policy captured in the batch state.
- Default policy should favor finishing the current batch unless a failure prevents subsequent wave execution safely.
- Resume support should come from the persisted state file, not from reconstructing command history manually.

### Claude's Discretion
- Exact state file naming and JSON shape
- Whether the first executor includes an explicit `resume` subcommand or a `--resume` flag
- Console output formatting during execution

</decisions>

<specifics>
## Specific Ideas

- The batch executor should bridge the gap between the current `plan_docapi_batch.py` and `summarize_docapi_batch.py` tools.
- `gaibuDataTorikomi*` targets are already isolated by the planner and should remain isolated operationally in execution state.
- The executor should help phase 10 later by making orchestration roles visible in artifacts rather than implicit in ad hoc shell history.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Batch skill layer
- `skills/docapi-batch-runner/SKILL.md` — Current repo-local batch workflow, planner, summary, and feedback entrypoints
- `skills/docapi-batch-runner/references/target-list-format.md` — Batch plan input contract and wave planning rules
- `skills/docapi-batch-runner/references/batch-summary.md` — Summary semantics that the executor state must remain compatible with
- `skills/docapi-batch-runner/scripts/plan_docapi_batch.py` — Existing batch planner JSON contract
- `skills/docapi-batch-runner/scripts/summarize_docapi_batch.py` — Existing batch summary consumer

### Docapi execution root
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` — Current `generate`, `review`, `approve`, `postcheck`, and `repair` command behavior plus run artifact conventions

### Project operating context
- `AGENTS.md` — Repo startup contract and lane rules
- `harness/progress.md` — Latest verified batch-skill work and current repo state

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `skills/docapi-batch-runner/scripts/plan_docapi_batch.py`: already normalizes targets, emits commands, and assigns wave groups
- `skills/docapi-batch-runner/scripts/summarize_docapi_batch.py`: already scans run directories and reduces them to aggregate status
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py`: already creates run directories with `manifest.json`, `export.json`, `workbook_validation.json`, and gate artifacts

### Established Patterns
- Batch-facing tooling lives in the repo-local skill layer first, while the snapshot `docapi` pipeline remains the execution root
- Run-local `manifest.json` is the source of truth for a single generated target
- State is expected to be auditable, JSON-based, and restart-friendly

### Integration Points
- The executor should consume `output/batch-plan*.json` artifacts produced by the planner
- The executor should invoke `python -m scripts.docapi_cli generate ...` from `web-ui-spec-unpacked-20260327/`
- The executor state file should be readable by future summary, feedback, and AI orchestration layers

</code_context>

<deferred>
## Deferred Ideas

- True multi-process or background parallel worker orchestration
- AI team role contracts for orchestrator, writer, gates, and repair agents
- Structured user feedback ingestion and rule promotion

</deferred>

---

*Phase: 09-wave-batch-executor-and-run-state-persistence*
*Context gathered: 2026-04-08*
