# Phase 10: AI team workflow and role contracts - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Define the canonical AI team workflow for this repository and lock the role contracts that future phases must follow. This phase documents how planned batches move through planning, execution, gates, triage, repair, feedback, and state recording. It does not implement new feedback mechanics beyond what is needed to document the contracts.

</domain>

<decisions>
## Implementation Decisions

### Workflow shape
- The canonical workflow should follow the real repo lifecycle: planner → executor → writer output → gates → triage → repair/debug → summary → harness/state recording.
- The workflow must be specific to this repository's `docapi` and batch-skill artifacts, not a generic agent-swarm diagram.
- Role names should map to the actual operational responsibilities already emerging in the repo.

### Role set
- Include at least these roles: Coordinator, Planner, Inventory/Scope, Writer, Trust Gate, Quality Gate, Arbiter/Triage, Repair, Feedback Collector, Harness Recorder.
- Distinguish writer from gates explicitly; writer produces artifacts, gates decide trust and quality.
- Keep feedback as a downstream role, not something that runs before the core workflow is documented.

### Contract detail
- For each role, document inputs, outputs, ownership boundaries, and handoff artifacts.
- The workflow document should reference concrete repo artifacts such as `batch-plan.json`, `batch-execution-state.json`, `manifest.json`, `review_findings.json`, and `repair_report.json`.
- The role contract reference should be short enough to load from the batch skill without bloating every invocation.

### Claude's Discretion
- Exact doc split between project-level overview and skill-level reference
- Mermaid diagrams versus tables for specific sections
- How much future-facing guidance to include for Phase 11

</decisions>

<specifics>
## Specific Ideas

- The project-level document should make it obvious why Writer is separate from Trust Gate and Quality Gate.
- The role contract should explain how Phase 9's executor artifacts support later feedback learning.
- The workflow should show that the repo already has the primitives for Writer, Gate, Repair, and Harness roles even if some are still repo-local tools.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Batch orchestration
- `skills/docapi-batch-runner/SKILL.md` — Current repo-local batch workflow and tool surface
- `skills/docapi-batch-runner/references/batch-execution-state.md` — Executor state contract introduced in Phase 9
- `skills/docapi-batch-runner/references/batch-summary.md` — Summary and triage semantics
- `skills/docapi-batch-runner/references/feedback-loop.md` — Existing feedback-loop direction that Phase 10 must place in the larger workflow

### Docapi pipeline
- `web-ui-spec-unpacked-20260327/scripts/docapi_cli.py` — Writer/gate/repair command behavior and run artifacts
- `web-ui-spec-unpacked-20260327/docs/api-gate-architecture.md` — Trust/quality gate split and approval/postcheck roles

### Project context
- `AGENTS.md` — Repo workflow contract
- `.planning/phases/09-wave-batch-executor-and-run-state-persistence/09-CONTEXT.md` — Phase 9 decisions that Phase 10 must align with

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `skills/docapi-batch-runner/scripts/plan_docapi_batch.py`: planner contract
- `skills/docapi-batch-runner/scripts/execute_docapi_batch.py`: execution contract
- `skills/docapi-batch-runner/scripts/summarize_docapi_batch.py`: triage contract
- `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py` and `classify_docapi_feedback.py`: early feedback-loop primitives

### Established Patterns
- Run-local JSON artifacts are the source of truth for a single target
- Repo-local batch skill references are the right home for lightweight operational contracts
- Gating is intentionally split into trust and quality axes

### Integration Points
- A project-level workflow doc should live in a stable docs path
- A skill-level role contract should live under `skills/docapi-batch-runner/references/`
- Later phases should be able to link directly to these docs without redefining roles

</code_context>

<deferred>
## Deferred Ideas

- Automated role-aware executor behavior
- Feedback-to-regression automation
- Global installation of repo-local orchestration skills

</deferred>

---

*Phase: 10-ai-team-workflow-and-role-contracts*
*Context gathered: 2026-04-08*
