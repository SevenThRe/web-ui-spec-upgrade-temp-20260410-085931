# AI Team Workflow

This document defines the canonical AI workflow for `web-ui-spec-upgrade`. It describes how a batch moves from planning to generation, validation, repair, and learning using the repository's actual artifacts and tools.

## Goals

- Keep batch execution deterministic and auditable
- Separate artifact production from approval decisions
- Make failures and review states resumable instead of conversationally implicit
- Ensure user feedback strengthens Writer rules, Gate rules, and regressions over time

## Canonical Flow

```mermaid
flowchart LR
    A["User / Operator"] --> B["Coordinator"]
    B --> C["Planner"]
    C --> D["Inventory / Scope"]
    D --> E["Wave Executor"]
    E --> F["Writer"]
    F --> G["Trust Gate"]
    F --> H["Quality Gate"]
    G --> I["Arbiter / Triage"]
    H --> I
    I -->|pass| J["Summary"]
    I -->|review| K["Repair"]
    I -->|fail| L["Debug"]
    K --> M["Recheck"]
    M --> I
    J --> N["Harness Recorder"]
    A --> O["Feedback Collector"]
    O --> P["Feedback Classifier"]
    P --> F
    P --> G
    P --> H
```

## Role Map

| Role | Primary responsibility | Typical artifact inputs | Typical artifact outputs |
|---|---|---|---|
| Coordinator | Own the batch lifecycle and phase ordering | roadmap, context, batch plan | decisions, next-step routing |
| Planner | Convert target lists into deterministic execution plans | target list, roots, defaults | `batch-plan.json`, optional `.ps1` |
| Inventory / Scope | Normalize config-dir or API/package/path targets | user request, scan results | task list, scope notes |
| Wave Executor | Run planned waves in order and persist execution state | `batch-plan.json` | `batch-execution-state.json`, logs |
| Writer | Produce run-local docapi artifacts | `docapi generate` inputs | `manifest.json`, `api_spec.xlsx`, `export.json`, validation/gate inputs |
| Trust Gate | Judge evidence fidelity and correctness | run dir, `api_config.json`, validation, snapshot | trust status and findings |
| Quality Gate | Judge workbook delivery quality | run dir, workbook, snapshot | quality status and findings |
| Arbiter / Triage | Collapse gate signals into operational next steps | trust + quality + validation results | `pass`, `review`, `fail` classification |
| Repair | Apply deterministic config-level fixes and regenerate | `review_findings.json`, run dir | `repair_report.json`, repaired workbook |
| Debug | Investigate hard failures that are not safe repairs | failed run artifacts, stderr/stdout | root-cause notes, retry guidance |
| Summary | Aggregate many runs into one batch view | run dirs, execution state | `batch-summary.json`, operator summary |
| Harness Recorder | Keep state files restartable across sessions | roadmap/state/progress/handoff | updated planning and harness docs |
| Feedback Collector | Turn user workbook comments into structured records | user comments, run dir | feedback record JSON |
| Feedback Classifier | Decide whether feedback should harden Writer, Gates, or Regression | feedback record, run context | classification JSON and follow-up actions |

## Ownership Boundaries

### Writer is not a gate

The Writer can create:

- `analysis.json`
- `api_config.json`
- `api_spec.xlsx`
- `export.json`
- `manifest.json`

The Writer cannot decide whether its own output should ship.

### Gates do not rewrite workbooks

Trust and Quality Gates decide whether the workbook can be believed and delivered. They emit findings and statuses. They do not silently fix artifacts.

### Repair is not freeform editing

Repair should stay deterministic and config-level whenever possible. If a problem requires ad hoc workbook surgery, that is a debug or future design issue, not ordinary repair.

## Artifact Handoffs

| From | To | Required handoff artifacts |
|---|---|---|
| Planner | Wave Executor | `batch-plan.json` |
| Wave Executor | Summary | `batch-execution-state.json`, per-target logs |
| Writer | Trust / Quality Gates | run-local `manifest.json`, workbook, validation, gate inputs |
| Gates | Arbiter / Triage | gate statuses and findings |
| Arbiter / Triage | Repair / Debug | classified run state and referenced artifacts |
| Summary | Harness Recorder | batch-level results worth recording |
| Feedback Collector | Feedback Classifier | normalized feedback record JSON |

## Phase Alignment

- Phase 9 owns the execution-state layer
- Phase 10 owns the workflow and role contract definitions
- Phase 11 owns the user-feedback learning loop that strengthens Writer and Gate behavior

## Hard Rules

- Do not skip run-local artifacts and decide from the workbook alone.
- Do not merge Writer and Gate responsibilities.
- Do not let feedback bypass classification.
- Do not introduce a second batch-plan format without a strong reason.
