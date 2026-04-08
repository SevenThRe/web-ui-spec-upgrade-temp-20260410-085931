# Phase 13: Stage-owned team workflow execution - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Add a stage-owned workflow layer on top of the batch control plane so scan, draft, review, and repair can be routed to explicit worker roles with stable handoff artifacts and queue views. This phase should keep the workflow file-driven and repo-local rather than introducing hidden runtime state.

</domain>

<decisions>
## Implementation Decisions

### Workflow model
- Stage ownership should be derived from the control-plane JSON produced in Phase 12.
- The workflow layer should produce a second machine-readable artifact rather than mutating the control-plane schema unpredictably.
- The first version can use default owner mappings plus optional overrides from a simple assignments JSON file.

### Owner and queue semantics
- The workflow should expose current actionable stage, current owner, and handoff artifacts per target.
- Distinguish stage ownership from overall batch coordination; the Coordinator remains outside individual stage queues.
- Review and repair should become explicit queues when gates or review findings indicate follow-up work.

### Claude's Discretion
- Exact default owner names
- Whether gate stages use one owner or split trust vs quality roles in the first version
- Text-mode queue formatting

</decisions>

<specifics>
## Specific Ideas

- Reuse the Phase 9 control-plane example where `approval_gate=review` to prove that the workflow queues the target for review ownership.
- Make the workflow output carry run directory and report paths so owners do not need to rediscover evidence.
- Keep assignment overrides lightweight so operators can rename or regroup owners without code edits.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase 12 base
- `.planning/phases/12-batch-control-plane-and-status-tracking/12-CONTEXT.md`
- `skills/docapi-batch-runner/scripts/batch_control_plane.py`
- `skills/docapi-batch-runner/references/batch-control-plane.md`

### Workflow and role contracts
- `docs/ai-team-workflow.md`
- `skills/docapi-batch-runner/references/ai-team-role-contracts.md`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `batch_control_plane.py` now emits per-target stage statuses and evidence paths
- `ai-team-role-contracts.md` already defines Writer, Gates, Repair, and Harness responsibilities

### Established Patterns
- Shared state should be durable JSON
- Repo-local batch orchestration belongs in `skills/docapi-batch-runner/`
- Operators need text-mode summaries in addition to JSON artifacts

### Integration Points
- Add a workflow-routing script under `skills/docapi-batch-runner/scripts/`
- Add a compact workflow reference under `skills/docapi-batch-runner/references/`
- Update the batch skill to point operators at the new stage-owned routing flow

</code_context>

<deferred>
## Deferred Ideas

- Interactive claim/lock semantics for owners
- Automatic stage advancement after owner completion
- Cross-machine queue storage beyond repo-local JSON

</deferred>

---

*Phase: 13-stage-owned-team-workflow-execution*
*Context gathered: 2026-04-08*
