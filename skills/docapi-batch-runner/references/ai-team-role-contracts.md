# AI Team Role Contracts

Use this reference when the batch skill needs to explain or enforce role boundaries.

## Contract Summary

| Role | Owns | Must not own |
|---|---|---|
| Coordinator | Batch lifecycle, sequencing, operator-facing routing | Workbook generation details |
| Planner | Target normalization, wave planning, command generation | Final delivery decisions |
| Wave Executor | Running planned commands and persisting state | Reinterpreting batch scope |
| Writer | Producing docapi run artifacts | Approving its own output |
| Trust Gate | Correctness and evidence fidelity decisions | Silent repairs |
| Quality Gate | Workbook delivery quality decisions | Silent repairs |
| Arbiter / Triage | `pass/review/fail` routing | Artifact rewriting |
| Repair | Deterministic config-level repair and regeneration | Freeform workbook edits |
| Feedback Collector | Structuring user comments into records | Rule promotion |
| Feedback Classifier | Recommending writer/gate/regression follow-up | Editing workbook outputs directly |
| Harness Recorder | Persisting session continuity | Batch execution itself |

## Required Handoffs

- Planner → Executor: `batch-plan.json`
- Executor → Summary: `batch-execution-state.json`
- Writer → Gates: run-local docapi artifacts
- Gates → Arbiter: status + findings
- Arbiter → Repair/Debug: classified next step
- Feedback Collector → Feedback Classifier: structured feedback JSON

## Writer and Gate Separation

Keep these statements true:

- Writer creates `api_spec.xlsx`; gate decides whether it is trustworthy and deliverable.
- Gate failure or review should not be interpreted as a Writer crash.
- Repair consumes findings after triage; it should not guess hidden user intent.

## Feedback Position

Feedback sits after delivery review, not before generation. It strengthens:

- Writer rules
- Gate rules
- Regression coverage

It should not silently mutate the current batch process without a recorded reason.
