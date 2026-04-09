# AI Team Product Specification

This document is the canonical product contract for the AI agent team and workflow in `web-ui-spec-upgrade`.

Use this file as the product-level source of truth for:

- role boundaries
- workflow state transitions
- operator-visible surfaces
- feedback intake and classification contracts
- product-to-runtime traceability

Supporting documents such as [docs/ai-team-workflow.md](/C:/Users/ISI202502/Desktop/web-ui-spec-upgrade/docs/ai-team-workflow.md) and [docs/feedback-learning-loop.md](/C:/Users/ISI202502/Desktop/web-ui-spec-upgrade/docs/feedback-learning-loop.md) remain important, but they are runtime references. They must not redefine the product contract independently.

## Scope and Non-Goals

This specification freezes the current product contract for the AI team that generates, reviews, and hardens Japanese Excel-based API and UI design workbooks.

This phase covers:

- product-facing actors and their boundaries
- canonical workflow states and handoff artifacts
- the current operator surface
- the formal feedback intake and classification contract
- traceability from product clauses to current repository evidence
- implementation hooks for later phases

This phase does not cover:

- a browser-first orchestration console
- a portal-native feedback submission screen
- automatic work-item creation from classified feedback
- historical accepted-workbook comparison logic
- changes to the current XLSX generation runtime

Those are later implementation phases. This phase is contract-first and documentation-first.

## Canonical Actors and Role Boundaries

The product actor model intentionally separates product responsibilities from today's script implementation surfaces.

| Actor / Role | Product responsibility | Current implementation surface | Must not own |
|---|---|---|---|
| Operator | Starts runs, inspects status, reviews outputs, submits feedback, approves follow-up direction | CLI commands, JSON artifacts, workbook review | Generator internals or silent rule changes |
| Coordinator | Owns batch lifecycle and route-level orchestration decisions | Planning docs, operator guidance, batch orchestration conventions | Workbook generation details |
| Planner | Converts targets into deterministic execution units and wave order | `batch-plan.json`, planner scripts | Delivery approval |
| Inventory / Scope | Resolves target identity and scope before generation | scan output, normalized targets | Gate decisions |
| Wave Executor | Runs planned waves and persists run progress | `batch-execution-state.json`, run directories | Redefining batch scope |
| Writer | Produces draft/export workbook artifacts and run-local metadata | `docapi generate`, `manifest.json`, `api_spec.xlsx`, `export.json` | Approving its own output |
| Trust Gate | Judges correctness and evidence fidelity | approval-stage artifacts and reports | Repairing silently |
| Quality Gate | Judges workbook delivery quality and postcheck quality | validation and postcheck artifacts | Repairing silently |
| Arbiter / Triage | Collapses gate signals into operational routing such as `passed`, `review`, or `failed` | review and control-plane synthesis | Rewriting artifacts |
| Repair | Applies deterministic, config-level repair to the current run | `repair_report.json`, repaired workbook | Freeform workbook surgery as a normal path |
| Debug | Investigates hard failures outside safe repair boundaries | logs, failed run artifacts, troubleshooting notes | Normal batch routing |
| Summary | Aggregates many run-local results into an operator view | `batch-summary.json`, control-plane outputs | Reinterpreting source artifacts without evidence |
| Harness Recorder | Keeps planning and session continuity restartable | `.planning/*`, `harness/*` | Batch execution itself |
| Feedback Collector | Captures user-reported workbook defects into a durable record | currently CLI/file-based via `ingest_docapi_feedback.py` | Rule promotion or artifact mutation |
| Feedback Classifier | Decides ownership and follow-up direction from a feedback record | currently CLI/file-based via `classify_docapi_feedback.py` | Direct workbook editing |

Boundary rules:

- Writer is not a gate.
- Gates do not rewrite workbooks.
- Repair is downstream of findings, not a hidden first-class generation step.
- Feedback collection is a product responsibility even though the current surface is only CLI/file-based.
- A portal-native feedback intake does not exist yet. That is a known product gap, not an undocumented omission.

## Workflow State Contract

The canonical machine-readable workflow states are:

- `not_started`
- `ready`
- `running`
- `passed`
- `review`
- `failed`
- `missing`
- `completed`

These states normalize vocabulary already used across planning, control-plane, review, repair, and continuity artifacts.

| State | Entry criteria | Exit criteria | Typical handoff artifacts |
|---|---|---|---|
| `not_started` | No stage work has begun for the target or phase | stage becomes actionable or data becomes available | none yet, placeholder control-plane record |
| `ready` | Prerequisites are satisfied and the next owner can act without discovery work | owner starts execution or stage becomes blocked by missing input | control-plane target entry, owner queue entry |
| `running` | A stage owner has started work and evidence is being produced | stage reaches `passed`, `review`, `failed`, or `completed` | in-flight run dir, execution log, temporary outputs |
| `passed` | A validation or gate stage finished and found no blocking issue | next stage consumes the pass result or final triage closes out | validation report, approval/postcheck report, pass signal |
| `review` | Evidence exists, but human or deterministic follow-up is required before delivery or closure | review resolves into repair, debug, approval, or recheck result | `review_findings.json`, gate findings, operator notes |
| `failed` | A stage cannot proceed safely due to a hard error or blocking defect | debug or rerun returns the target to `ready` or `running` | stderr/stdout, failed report, debug notes |
| `missing` | Required input or artifact is absent even though the stage expects it | upstream stage produces the missing artifact or operator changes scope | control-plane missing-artifact evidence |
| `completed` | A non-gate stage such as planning, execution bookkeeping, or continuity recording finished its contract | the next dependent stage consumes the finished artifact | `batch-plan.json`, `batch-execution-state.json`, summary docs |

State usage guidance:

- `passed` is strongest for validation and gate stages.
- `completed` is strongest for orchestration and bookkeeping stages.
- `review` means the pipeline has useful evidence but must not silently self-certify.
- `missing` is explicit and should not be collapsed into `failed` unless the missing artifact is itself caused by a hard failure.

## Operator Surface Contract

The operator surface defines where human action begins and ends in the product.

Current surface:

- CLI commands such as `docapi run`, `docapi runs`, and `docapi gate`
- operator-facing batch commands such as `docapi batch-plan`, `docapi batch-execute`, `docapi batch-status`, `docapi batch-route`, and `docapi batch-summary`
- feedback hardening commands such as `docapi feedback-work` and `docapi work-items`
- accepted-baseline evidence commands such as `docapi accepted-compare` and `docapi gate --accepted-baseline ...`
- file-based artifacts such as `batch-plan.json`, `batch-execution-state.json`, `batch-control-plane.json`, `manifest.json`, `review_findings.json`, and `repair_report.json`
- hardening queue artifacts such as `feedback/work-items/*.json`
- accepted-comparison evidence such as `accepted_comparison.json`
- workbook review against generated `.xlsx` outputs
- CLI/file-based feedback ingestion and classification

Current operator actions:

1. define or choose a target or batch scope
2. start a run or batch execution
3. inspect current state and gate output
4. review the generated workbook
5. submit feedback against a delivered artifact
6. inspect classification and choose follow-up routing

System-triggered responsibilities:

1. generate run-local artifacts
2. persist gate and validation evidence
3. maintain stage-state views
4. derive ownership routing from explicit evidence

Explicit current gap:

- `portal-native feedback intake` is not yet implemented.

Interpretation rule:

- The absence of a portal-native feedback intake is a product gap. It is not a signal that feedback is unsupported. Feedback is supported today, but only through CLI/file-based intake.

Future seam:

- A later portal or browser-first operator experience must preserve this contract instead of inventing a parallel feedback schema or alternate workflow vocabulary.

## Feedback Intake Contract

The current feedback intake contract is frozen to the behavior implemented by [ingest_docapi_feedback.py](/C:/Users/ISI202502/Desktop/web-ui-spec-upgrade/skills/docapi-batch-runner/scripts/ingest_docapi_feedback.py) and [classify_docapi_feedback.py](/C:/Users/ISI202502/Desktop/web-ui-spec-upgrade/skills/docapi-batch-runner/scripts/classify_docapi_feedback.py).

### Feedback Record Schema

Required top-level fields:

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

Current `issue_type` vocabulary:

- `layout`
- `mapping`
- `hierarchy`
- `naming`
- `sequence`
- `processing_detail`
- `evidence_mismatch`
- `missing_content`
- `extra_content`

Current severity vocabulary:

- `low`
- `medium`
- `high`
- `critical`

Current scope vocabulary:

- `single`
- `family`
- `global`

Nested contract details:

- `evidence_source` currently carries `kind`, `path`, and `note`.
- `run_context` may be enriched from `manifest.json` and sibling reports, including `manifest_path`, `api_id`, `api_path`, `engine`, `provider`, `approval_gate`, `postcheck_gate`, `workbook_validation`, `review_status`, and `repair_count`.

### Classification Output Contract

Required classification output fields:

- `feedback_id`
- `classification_version`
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

Current `recommended_actions` values:

- `update_writer_rules`
- `tighten_gate_rules`
- `add_regression_coverage`
- `repair_current_run_only`

Current ownership intent:

- `primary_owner = writer` when the defect should primarily harden deterministic generation
- `primary_owner = gate` when the main failure is gate visibility
- `primary_owner = shared` when both writer and gate hardening are warranted
- `primary_owner = operator` when the record remains a point fix only

### Product Rules for Feedback

- Feedback is collected after workbook delivery review, not before generation.
- Feedback must not bypass classification and directly mutate runtime behavior.
- Portal-native intake, when it arrives later, must emit the same record/classification contract or a backward-compatible additive extension.
- Additive future portal fields are allowed only if they do not break the existing CLI/file-based contract.

## Product-to-Runtime Traceability Matrix

| Product clause | Canonical meaning | Current runtime evidence |
|---|---|---|
| Planner owns deterministic batch planning | Convert targets into ordered execution units | `batch-plan.json`, `skills/docapi-batch-runner/scripts/plan_docapi_batch.py` |
| Wave Executor owns persisted execution progress | Run waves and preserve resumable state | `batch-execution-state.json` |
| Operator-facing batch surface exists | Operators can plan, execute, inspect, and route batch work from the promoted CLI | `docapi batch-plan`, `docapi batch-execute`, `docapi batch-status`, `docapi batch-route`, `docapi batch-summary` |
| Shared operator status view exists | Operators can inspect per-target stage status | `batch-control-plane.json`, `skills/docapi-batch-runner/references/batch-control-plane.md` |
| Owner routing is explicit | Current stage maps to current owner and next owner | `batch-stage-workflow.json`, `skills/docapi-batch-runner/references/stage-owned-workflow.md` |
| Writer produces run-local evidence | Generation emits durable artifacts before approval | `manifest.json`, `api_spec.xlsx`, `export.json` |
| Trust and Quality Gates are separate | Evidence fidelity and delivery quality remain distinct | `approval_gate.json`, `postcheck_gate.json`, trust/quality reports |
| Review and repair are downstream of findings | Findings route to repair instead of silent mutation | `review_findings.json`, `repair_report.json` |
| Feedback intake is formalized | User comments become structured product feedback | `ingest_docapi_feedback.py`, feedback record JSON |
| Feedback classification controls follow-up | Feedback strengthens writer, gate, or regression paths | `classify_docapi_feedback.py`, classification JSON |
| Classified feedback opens durable work items | Operators can queue and track writer/gate/regression follow-up | `docapi feedback-work`, `docapi work-items`, `feedback/work-items/*.json` |
| Historical comparison is part of gate evidence | Accepted workbook baselines can add pass/review/fail drift evidence | `accepted_comparison.json`, `docapi accepted-compare`, `docapi gate --accepted-baseline ...` |
| Continuity is a product concern | Product workflow remains restartable across sessions | `.planning/STATE.md`, `harness/progress.md`, `harness/session-handoff.md` |
| State vocabulary is canonical | Control-plane and orchestration share one state contract | `not_started`, `ready`, `running`, `passed`, `review`, `failed`, `missing`, `completed` in batch references |

Traceability rule:

- If a future implementation changes a runtime artifact name or location, the product contract remains here and traceability must be updated deliberately.

## End-to-End Scenario Walkthrough

1. The operator chooses a batch scope.
   Current evidence path: planner inputs and target normalization.

2. The Planner produces `batch-plan.json`.
   This moves planning to `completed` and execution to `ready`.

3. The Wave Executor starts a target.
   Execution becomes `running` and creates a run directory.

4. The Writer generates `manifest.json`, `api_spec.xlsx`, and `export.json`.
   These artifacts make validation and gate stages `ready`.

5. Workbook validation and gates run.
   They may result in `passed`, `review`, or `failed`.

6. Arbiter / Triage collapses the evidence into an operator-relevant next step.
   A `review` outcome routes to reviewer or repairer instead of silently shipping.

7. The operator reviews the generated XLSX and identifies a problem in a specific sheet/cell.
   The current submission surface is CLI/file-based, not portal-native.

8. Feedback Collector records the issue using the frozen feedback schema.
   The record captures `feedback_id`, workbook location, defect category, and enriched `run_context`.

9. Feedback Classifier evaluates ownership and follow-up.
   It emits `primary_owner`, `recommended_actions`, and whether to promote writer, gate, or regression changes.

10. Deterministic hardening work items are opened from the classification output.
   Current route examples:
   - current-run repair only
   - deterministic writer hardening
   - gate hardening
   - regression coverage

11. Accepted baseline comparison can be added as extra gate evidence.
   Generated workbooks can now be compared against one or more accepted family baselines, and the resulting `accepted_comparison.json` contributes pass/review/fail drift evidence without replacing deterministic validation.

This walkthrough proves the product supports a full learning loop today, while still exposing the portal-native feedback intake as a missing operator surface.

## Explicit Gaps and Deferred Items

Known current gaps:

- No portal-native feedback intake surface exists yet.
- No browser-first orchestration console exists yet.
- No portal-native work-item queue surface exists yet; work-item tracking is currently CLI/file-based.
- Accepted baseline comparison still depends on explicit baseline workbook selection rather than a fully curated registry.

Deliberate deferrals:

- Portal-native feedback intake remains deferred even after Phase 18 work-item automation.
- A curated accepted-baseline registry and family auto-discovery remain deferred even after Phase 19 evidence integration.

Non-regression constraint:

- This product-spec phase must not weaken or replace the current XLSX generation runtime. The current script-driven generation path remains authoritative until later promotion work changes it intentionally.

## Implemented Outcomes for Phases 17-19

| Phase | Contract clauses consumed | Shipped outcome |
|---|---|---|
| Phase 17 | `## Operator Surface Contract`, `## Workflow State Contract`, traceability rows for planner/executor/status views | Promoted batch planning, execution, control-plane refresh, owner routing, and summary into the main `docapi` CLI without hiding durable JSON artifacts |
| Phase 18 | `## Feedback Intake Contract`, traceability rows for feedback collector/classifier, scenario steps 7-10 | Converted classified feedback into durable writer/gate/regression work items that operators can queue and track through CLI/file-based surfaces |
| Phase 19 | `## Workflow State Contract`, traceability rows for writer/gates/review, scenario steps 4-6 | Added accepted-baseline comparison as additional gate evidence through `accepted_comparison.json` and `docapi gate --accepted-baseline ...` |

Implementation rule for later phases:

- Later phases must implement against this contract rather than inventing alternate actor names, alternate state vocabularies, or alternate feedback payloads.
