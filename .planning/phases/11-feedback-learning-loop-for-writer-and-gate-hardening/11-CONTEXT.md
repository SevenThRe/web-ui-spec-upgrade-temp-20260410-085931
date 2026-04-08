# Phase 11: Feedback learning loop for writer and gate hardening - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Formalize the post-delivery feedback loop for generated workbooks so user-reported issues can be turned into structured records, classified into writer/gate/regression follow-up, and replayed by future phases. This phase validates and documents the learning loop primitives already present in the repo; it does not yet auto-promote every feedback record into code changes.

</domain>

<decisions>
## Implementation Decisions

### Feedback record contract
- Feedback should be captured as structured JSON keyed by run context, artifact, sheet, cell, issue type, severity, scope, actual vs expected, and evidence source.
- The record must preserve enough run-local metadata from `manifest.json` to decide whether the problem is a writer issue, a gate miss, or a one-off repair.
- The ingest entrypoint should stay lightweight and operator-driven rather than forcing a bespoke UI first.

### Classification outputs
- Classification should recommend writer-rule, gate-rule, regression, or point-fix follow-up instead of directly mutating workbook artifacts.
- The classifier should distinguish likely gate misses from already-surfaced review/fail states.
- High-severity or cross-family issues should escalate toward regression coverage even when the primary owner is Writer.

### Documentation split
- Keep the concise operational contract in `skills/docapi-batch-runner/references/feedback-loop.md`.
- Add a project-level workflow document under `docs/` so future phases can reference feedback learning without loading the whole skill.
- Tie the feedback loop explicitly back to the Phase 10 AI team workflow and role boundaries.

### Claude's Discretion
- Exact example issue used to validate the feedback scripts
- How much operator guidance to include in the repository-level feedback doc
- Whether to expose future automation hooks in this phase or defer them

</decisions>

<specifics>
## Specific Ideas

- Use a real phase-9 run directory as the proof point for feedback ingestion and classification.
- Make the documentation explicit that feedback can strengthen Writer rules even when gates did not miss the issue.
- Show the difference between `repair_current_run_only` and durable rule promotion.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Workflow and roles
- `docs/ai-team-workflow.md` — Canonical team flow and role boundaries introduced in Phase 10
- `skills/docapi-batch-runner/references/ai-team-role-contracts.md` — Compact role contract reference

### Feedback primitives
- `skills/docapi-batch-runner/references/feedback-loop.md` — Existing feedback promotion rules
- `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py` — Structured feedback ingestion
- `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py` — Follow-up classification logic

### Evidence sources
- `skills/docapi-batch-runner/references/batch-summary.md` — Batch summary semantics
- `.planning/phases/09-wave-batch-executor-and-run-state-persistence/09-VERIFICATION.md` — Real run directory and execution-state evidence
- `tmp_cli_runs/phase9/20260408-072855_post_api_aplaprlist_show/manifest.json` — Example run-context source for feedback enrichment

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py`: normalizes user comments into durable feedback records
- `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py`: maps feedback into writer/gate/regression follow-up
- `skills/docapi-batch-runner/references/feedback-loop.md`: concise promotion rules already used by the skill

### Established Patterns
- Run-local JSON artifacts are the source of truth for contextual decisions
- Repair is deterministic and separate from issue classification
- Batch-skill references hold compact operational contracts; project docs hold the broader canonical workflow

### Integration Points
- `docs/ai-team-workflow.md` should remain the top-level workflow entrypoint
- A repository-level feedback doc should live under `docs/`
- Phase summaries and harness state should record the verified ingest/classify example

</code_context>

<deferred>
## Deferred Ideas

- Automatic promotion from classified feedback into tests or code patches
- UI forms or spreadsheet-side comment capture for feedback submission
- Historical analytics over many feedback records

</deferred>

---

*Phase: 11-feedback-learning-loop-for-writer-and-gate-hardening*
*Context gathered: 2026-04-08*
