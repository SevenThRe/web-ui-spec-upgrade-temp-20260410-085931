# Roadmap: web-ui-spec-upgrade

## Milestones

- 🚧 **v0.3 Team Ops & Quality Hardening** — Phases 12-15 (active)
- ✅ **v0.2 CLI Distribution & Hot Update** — Phases 5-11 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.2-ROADMAP.md`
- ✅ **v0.1 Local Agentic API Docs** — Phases 1-4 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.1-ROADMAP.md`

## Phases

## Current Milestone Summary

- Phases: 4
- Requirements mapped: 4 / 4
- Starting phase number: 12

## Milestone Checklist

- [ ] **Phase 12: Batch control plane and status tracking** not started
- [ ] **Phase 13: Stage-owned team workflow execution** not started
- [ ] **Phase 14: Multi-pattern workbook validation** not started
- [ ] **Phase 15: Glossary intelligence expansion** not started

## Plan Progress

| Phase | Plans Complete | Status | Last Updated |
|---|---|---|---|
| 12 | 0 / 0 | Not Planned | 2026-04-08 |
| 13 | 0 / 0 | Not Planned | 2026-04-08 |
| 14 | 0 / 0 | Not Planned | 2026-04-08 |
| 15 | 0 / 0 | Not Planned | 2026-04-08 |

## Current Milestone Phases

| # | Phase | Goal | Requirements | Success Criteria |
|---|-------|------|--------------|------------------|
| 12 | Batch control plane and status tracking | Make multi-API batch work visible and operable through durable shared state instead of ad hoc command coordination | TEAM-01 | 3 |
| 13 | Stage-owned team workflow execution | Make scan, draft, review, and repair explicitly assignable to distinct worker roles using shared artifacts and handoff contracts | TEAM-02 | 3 |
| 14 | Multi-pattern workbook validation | Expand validation beyond single-path checks so operators can compare generated workbooks against multiple reference patterns with structured evidence | QUAL-01 | 3 |
| 15 | Glossary intelligence expansion | Expand glossary extraction and reuse so writer and gates can apply richer business terminology from code, docs, and prior outputs | QUAL-02 | 3 |

## Current Status

Milestone `v0.3 Team Ops & Quality Hardening` is initialized and ready for phase work.

Next action: discuss and plan Phase 12.

### Phase 12: Batch control plane and status tracking

**Goal:** Make multi-API batch work visible and operable through durable shared state instead of ad hoc command coordination.
**Requirements**: TEAM-01
**Depends on:** Phase 11
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd:plan-phase 12 to break down)

**Success criteria:**
1. Operators can inspect per-target and per-stage batch status without opening individual run directories manually.
2. Shared batch state persists enough metadata to support resume, triage, and follow-up stage routing.
3. The control-plane layer stays compatible with the current repo-local `docapi-batch-runner` artifacts rather than replacing them wholesale.

### Phase 13: Stage-owned team workflow execution

**Goal:** Make scan, draft, review, and repair explicitly assignable to distinct worker roles using shared artifacts and handoff contracts.
**Requirements**: TEAM-02
**Depends on:** Phase 12
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd:plan-phase 13 to break down)

**Success criteria:**
1. The workflow defines stage ownership and required handoff artifacts for scan, draft, review, and repair.
2. Execution scripts or contracts can record which stage owner produced or consumed each artifact transition.
3. Multi-worker operation does not require hidden conversational state to understand the current batch lifecycle.

### Phase 14: Multi-pattern workbook validation

**Goal:** Expand validation beyond single-path checks so operators can compare generated workbooks against multiple reference patterns with structured evidence.
**Requirements**: QUAL-01
**Depends on:** Phase 13
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd:plan-phase 14 to break down)

**Success criteria:**
1. Validation can evaluate workbook output against more than one reference pattern or expectation set.
2. Validation output stays machine-readable and compatible with existing trust/quality gate flow.
3. Operators can distinguish hard structural failures from review-level pattern mismatches.

### Phase 15: Glossary intelligence expansion

**Goal:** Expand glossary extraction and reuse so writer and gates can apply richer business terminology from code, docs, and prior outputs.
**Requirements**: QUAL-02
**Depends on:** Phase 14
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd:plan-phase 15 to break down)

**Success criteria:**
1. Glossary extraction can consume more than one evidence source family and produce reusable normalized terms.
2. Writer and gate logic can both consume the richer glossary output without duplicating incompatible mapping rules.
3. The expanded glossary path improves document terminology while preserving deterministic audit artifacts.

---
*Roadmap updated on 2026-04-08 for milestone v0.3*
