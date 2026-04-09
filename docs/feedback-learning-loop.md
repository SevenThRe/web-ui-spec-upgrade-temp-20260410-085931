# Feedback Learning Loop

Canonical product contract: [docs/ai-team-product-spec.md](/C:/Users/ISI202502/Desktop/web-ui-spec-upgrade/docs/ai-team-product-spec.md)

This document defines how `web-ui-spec-upgrade` should collect and use user feedback after a workbook has been generated and reviewed.

It is the repository-level counterpart to `skills/docapi-batch-runner/references/feedback-loop.md`. The skill reference stays compact for execution. This document explains the durable workflow and how it strengthens Writer and Gate behavior over time.

This file remains workflow-oriented. It should not redefine the product contract independently, and it must preserve the fact that feedback intake is currently CLI/file-based while portal-native intake remains deferred.

## Why this exists

A generated workbook can be:

- structurally valid
- good enough to ship for one run
- still wrong in a repeatable way

When that happens, the system should not stop at "repair this workbook once". It should decide whether the problem should harden:

- Writer rules
- Gate rules
- Regression coverage
- or only the current run repair path

## Canonical Flow

```mermaid
flowchart LR
    A["Delivered workbook"] --> B["User review"]
    B --> C["Feedback ingest"]
    C --> D["Structured feedback record"]
    D --> E["Feedback classifier"]
    E --> F["Point fix only"]
    E --> G["Writer rule candidate"]
    E --> H["Gate rule candidate"]
    E --> I["Regression candidate"]
    G --> J["Future generator hardening"]
    H --> K["Future validation or gate hardening"]
    I --> L["Future regression coverage"]
```

## Required Inputs

Each feedback record should capture enough evidence to answer two questions:

1. What was wrong in the workbook?
2. Was this a writer problem, a gate miss, or just a run-local preference?

The current baseline record includes:

- `feedback_id`
- `created_at`
- `run_dir`
- `artifact`
- `sheet`
- `cell`
- `issue_type`
- `severity`
- `scope`
- `actual`
- `expected`
- `comment`
- `evidence_source`
- `run_context`

Current collection surface:

- CLI/file-based feedback capture through `ingest_docapi_feedback.py`
- CLI/file-based feedback classification through `classify_docapi_feedback.py`

Portal-native intake is not implemented yet.

`run_context` should come from run-local artifacts when available, especially `manifest.json`, gate statuses, review status, and repair metadata.

## Classification Outcomes

The classifier should produce a durable decision, not a vague suggestion. The current categories are:

- `update_writer_rules`
- `tighten_gate_rules`
- `add_regression_coverage`
- `repair_current_run_only`

The current classification payload also preserves:

- `primary_owner`
- `promote_writer_rule`
- `promote_gate_rule`
- `promote_regression`
- `point_fix_only`
- `likely_gate_miss`
- `writer_targets`
- `gate_targets`
- `recommended_actions`
- `rationale`

Those actions map to these meanings:

| Outcome | Meaning |
|---|---|
| Writer rule candidate | Deterministic generation should improve next time |
| Gate rule candidate | Validation or gates did not surface the issue strongly enough |
| Regression candidate | The issue is repeatable and important enough to encode |
| Point fix only | Repair this run, but do not broaden the rule set yet |

## Writer vs Gate vs Repair

Keep these boundaries stable:

- Writer generates artifacts.
- Gates decide whether the artifacts are trustworthy and deliverable.
- Repair updates the current run after findings exist.
- Feedback classification decides whether a problem should change future behavior.

Feedback must not silently bypass classification and mutate the current process without a recorded reason.

## Practical Baseline

The current repository primitives are:

- `skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py`
- `skills/docapi-batch-runner/scripts/classify_docapi_feedback.py`
- `skills/docapi-batch-runner/references/feedback-loop.md`

These scripts already support the minimum viable loop:

1. capture a user issue against a run directory and workbook location
2. enrich the record with run-local context
3. classify the issue into follow-up actions
4. open durable work items from that output
5. use the resulting queue to decide whether the next work is repair, writer hardening, gate hardening, or regression work

That makes the current learning loop product-real but surface-incomplete. The formal portal or browser submission experience remains a future product-surface phase.

Current work-item surface:

- `docapi feedback-work <classification.json>` opens deterministic writer/gate/regression work items
- `docapi work-items` lists queued work
- `docapi work-items --work-item-id <id> --set-status <status>` updates tracking state without mutating the source feedback record

## Promotion Rules

Use these rules consistently:

- Promote to Writer hardening when the issue can be fixed by deterministic generation logic.
- Promote to Gate hardening when the output was wrong and the current gate flow did not surface it clearly enough.
- Promote to Regression when the issue is stable, important, and likely to recur.
- Keep it as point-fix-only when it is a one-off preference or not yet broad enough to justify a durable rule.

## Non-Goals for This Phase

This phase does not yet automate:

- test generation from classified feedback
- automatic code patches from feedback records
- spreadsheet-side annotation UIs
- analytics over long-term feedback history

Those are valid follow-up phases once the feedback artifacts and boundaries are stable.

Additional non-goal for the current state:

- portal-native feedback intake UI
