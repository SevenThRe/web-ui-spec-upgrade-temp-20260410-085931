---
phase: 20
slug: product-grade-ai-agent-team-and-workflow-specification
status: draft
created: 2026-04-08
source: gsd-plan-phase
---

# Phase 20 Research: Product-Grade AI Agent Team and Workflow Specification

## Current Baseline

- The repository already has a canonical workflow and role vocabulary from Phase 10, plus a documented feedback learning loop from Phase 11.
- The current system is operationally real but product-spec incomplete: roles, artifacts, and stage ownership exist, but they are still described mainly from the script/runtime perspective rather than from a product/operator perspective.
- Feedback intake already exists as CLI/file-based ingestion and classification via `ingest_docapi_feedback.py` and `classify_docapi_feedback.py`.
- The explicit current gap is real and should stay visible in the phase plan: there is no formal portal-native operator feedback entrypoint yet.
- Phase 20 should therefore freeze the product contract, not try to build the portal itself. The main output should be a stable product-level specification that later phases can implement against.

## Scope Slices To Plan

### Actor and role model

- Define the product-facing actors clearly: operator, coordinator, planner, writer, trust gate, quality gate, triage, repair, debug, harness recorder, feedback collector, and feedback classifier.
- Separate product actors from implementation surfaces. `Feedback Collector` is a product responsibility; the current CLI script is only the interim implementation.

### Workflow state model

- Normalize the state machine across batch, target, run, review, repair, and feedback lifecycle states.
- Reconcile the status words already in use across control-plane and run-local artifacts, especially `not_started`, `ready`, `running`, `passed`, `review`, `failed`, `missing`, and `completed`.
- Define entry criteria, exit criteria, and handoff artifacts for each state, not just role names.

### Operator surface definition

- Specify where operator actions begin and end in the product.
- Document the current operator surface as CLI/file-driven and explicitly mark the missing portal-native feedback intake as a product gap rather than an undocumented omission.
- Define which actions are operator-triggered versus system-triggered: start batch, inspect status, review findings, submit feedback, approve follow-up, inspect work items.

### Feedback intake contract

- Promote the current feedback JSON contract into a product contract: required fields, provenance, run-context enrichment, classification outputs, and ownership.
- Define the intake lifecycle from delivered workbook to feedback submission to classification to downstream work-item creation.
- State the future portal-native intake seam without requiring the portal to be implemented in this phase.

### Product-to-runtime traceability

- Map each product role/state/handoff to current durable artifacts and scripts so the spec is anchored in reality.
- Make clear which pieces already exist, which are provisional, and which are explicitly deferred.

### Boundaries and non-goals

- Keep Phase 20 out of browser-console implementation work. That belongs to later product-surface expansion.
- Keep Phase 20 out of automatic hardening implementation itself. That belongs to Phase 18.
- Keep Phase 20 out of historical comparison logic itself. That belongs to Phase 19.
- The planning target is a coherent product contract that de-risks those later implementations.

## Recommended Deliverables

- One canonical product-spec document under `docs/` that supersedes scattered workflow interpretation.
- At least one workflow state-machine section or appendix covering batch/run flow and one covering feedback intake.
- One operator-surface contract describing current surfaces, missing surfaces, and future portal seams.
- One feedback intake contract appendix with minimum schema, enrichment rules, classification outputs, and example payloads.
- One product-to-artifact traceability matrix mapping product roles and states to durable JSON and workbook artifacts.
- One explicit gap/deferred register recording the missing portal-native feedback entrypoint and any vocabulary drift.

## Risks And Ambiguities

- `Portal-native feedback entrypoint` is underspecified. It could mean a browser form, an embedded enterprise portal screen, or a guided task surface layered on top of CLI artifacts.
- Vocabulary drift already exists across docs and artifacts. If Phase 20 does not normalize vocabulary, later phases will encode inconsistent states.
- Product role versus implementation role confusion is likely. Planning must decide which are true product roles and which remain internal execution responsibilities.
- Phase boundary creep is a real risk. Folding Phase 18 work-item automation or browser-console implementation into this phase would dilute `PROD-05`.
- The roadmap lists Phase 20 after Phases 16-19, but the current conversation correctly treats it as a planning correction. The plan must guide later phases without assuming they are already complete.

## Verification Strategy

### Requirement traceability review

- Verify the final product spec explicitly covers every `PROD-05` clause: roles, state transitions, operator surface, and formal feedback intake contract.
- Verify it explicitly records the absence of a portal-native feedback entrypoint.

### Crosswalk against current implementation

- For every product role/state/handoff in the spec, point to the current script or artifact that already implements it, or mark it as a gap.
- Prevent aspirational spec drift by grounding each section in current repository evidence.

### Terminology audit

- Run a repository-wide terminology check so canonical state names and role names match current docs and references, or are intentionally updated.
- Pay special attention to control-plane statuses and stage-owner names.

### Scenario walkthrough

- Walk one end-to-end example:
  - operator plans a batch
  - run artifacts are generated
  - gates and triage produce a status
  - operator reviews output
  - feedback is submitted
  - feedback is classified
  - follow-up ownership is determined
- Use the walkthrough to prove the product spec covers real existing flows and the missing portal gap cleanly.

### Feedback contract validation

- Check that the spec's feedback fields and outputs match the current ingestion and classification scripts.
- If the spec adds fields for future portal use, label them as additive and backward-compatible.

## Validation Architecture

Phase 20 should validate a product-spec phase through contract completeness rather than runtime feature expansion.

- Primary verification should be document-centric: traceability, terminology consistency, and explicit gap documentation.
- One scenario walkthrough should demonstrate that the operator journey and feedback loop can be explained end to end from current artifacts.
- The phase should leave downstream implementation hooks for Phases 17, 18, and 19, proving that the spec is actionable rather than aspirational.

## Canonical References

### Core planning references

- `.planning/REQUIREMENTS.md` — Source of `PROD-05` and the explicit requirement wording.
- `.planning/STATE.md` — Records the product-thread correction and the portal-feedback gap.
- `.planning/ROADMAP.md` — Defines the official Phase 20 goal, dependencies, and success criteria.
- `.planning/PROJECT.md` — Sets milestone intent, constraints, and out-of-scope boundaries.
- `docs/ai-team-workflow.md` — Canonical workflow and role baseline from Phase 10.
- `docs/feedback-learning-loop.md` — Canonical feedback-loop baseline from Phase 11.

### Supporting contract and implementation references

- `skills/docapi-batch-runner/references/ai-team-role-contracts.md` — Compact ownership-boundary reference for roles and handoffs.
- `skills/docapi-batch-runner/references/batch-control-plane.md` — Best current reference for stage/state vocabulary and per-target lifecycle status.
- `skills/docapi-batch-runner/references/stage-owned-workflow.md` — Best current reference for owner queues and handoff expectations.
- `skills/docapi-batch-runner/references/feedback-loop.md` — Compact feedback record and promotion rules that the product contract should preserve or intentionally extend.
- `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py` — Current executable feedback intake contract and run-context enrichment behavior.
- `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py` — Current executable classification model and follow-up action vocabulary.

### Historical phase references

- `.planning/phases/10-ai-team-workflow-and-role-contracts/10-01-SUMMARY.md` — Explains what Phase 10 intentionally standardized.
- `.planning/phases/11-feedback-learning-loop-for-writer-and-gate-hardening/11-CONTEXT.md` — Best planning-era record of feedback boundaries and deferred items.
- `.planning/phases/11-feedback-learning-loop-for-writer-and-gate-hardening/11-01-SUMMARY.md` — Confirms the validated outcome of the feedback-loop phase.

## Recommendation

Plan Phase 20 as a contract-freezing specification phase with light traceability artifacts, not as a feature-build phase. If done well, it gives Phases 17-19 one canonical operator/workflow model to build against and turns the missing portal-native feedback entrypoint into an explicit, manageable product gap.
