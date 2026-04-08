# Roadmap: web-ui-spec-upgrade

## Milestones

- 🚧 **v0.4 Promotion & Historical Quality Intelligence** — Phases 16-19 (active)
- ✅ **v0.3 Team Ops & Quality Hardening** — Phases 12-15 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.3-ROADMAP.md`
- ✅ **v0.2 CLI Distribution & Hot Update** — Phases 5-11 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.2-ROADMAP.md`
- ✅ **v0.1 Local Agentic API Docs** — Phases 1-4 (shipped 2026-04-08)
  Archive: `.planning/milestones/v0.1-ROADMAP.md`

## Phases

## Current Milestone Summary

- Phases: 4
- Requirements mapped: 4 / 4
- Starting phase number: 16

## Milestone Checklist

- [ ] **Phase 16: Promote API-spec tooling into the primary package**
- [ ] **Phase 17: Operator-facing batch workflow surface**
- [ ] **Phase 18: Feedback-driven hardening work item automation**
- [ ] **Phase 19: Historical accepted-workbook comparison**

## Plan Progress

| Phase | Plans Complete | Status | Last Updated |
|---|---|---|---|
| 16 | 0 / 1 | Planned | 2026-04-08 |
| 17 | 0 / 0 | Not Planned | 2026-04-08 |
| 18 | 0 / 0 | Not Planned | 2026-04-08 |
| 19 | 0 / 0 | Not Planned | 2026-04-08 |

## Current Milestone Phases

| # | Phase | Goal | Requirements | Success Criteria |
|---|-------|------|--------------|------------------|
| 16 | Promote API-spec tooling into the primary package | Move proven API-spec generation and quality-hardening capabilities out of the unpacked snapshot into the primary package surface with verification parity | PROM-01 | 3 |
| 17 | Operator-facing batch workflow surface | Replace raw repo-local script invocation with a more operator-friendly workflow surface for batch planning, execution, control-plane refresh, and owner routing | PROM-02 | 3 |
| 18 | Feedback-driven hardening work item automation | Turn classified feedback into deterministic hardening or regression work items that operators can queue and track | QUAL-03 | 3 |
| 19 | Historical accepted-workbook comparison | Compare generated workbooks against historically accepted outputs for the same API family and emit structured drift evidence | QUAL-04 | 3 |

## Current Status

Milestone `v0.4 Promotion & Historical Quality Intelligence` is initialized and has a first executable plan for Phase 16.

Next action: execute or refine `16-01` before moving to Phase 17.

### Phase 16: Promote API-spec tooling into the primary package

**Goal:** Move proven API-spec generation and quality-hardening capabilities out of the unpacked snapshot into the primary package surface with verification parity.
**Requirements**: PROM-01
**Depends on:** Phase 15
**Plans:** 1 plan

Plans:
- [ ] 16-01: Promote minimal verified API-spec spine into the primary package surface

**Success criteria:**
1. The promoted primary-package surface can run the selected API-spec workflow without depending on `web-ui-spec-unpacked-20260327/` as the execution root.
2. Promotion preserves verified behavior for at least one real or fixture-backed API-spec flow.
3. Snapshot-only assumptions are identified explicitly rather than leaking silently into the promoted surface.

### Phase 17: Operator-facing batch workflow surface

**Goal:** Replace raw repo-local script invocation with a more operator-friendly workflow surface for batch planning, execution, control-plane refresh, and owner routing.
**Requirements**: PROM-02
**Depends on:** Phase 16
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd:plan-phase 17 to break down)

**Success criteria:**
1. Operators can invoke batch planning, execution, control-plane refresh, and owner routing from a more user-facing command surface.
2. The new surface still preserves the durable JSON artifacts introduced in earlier milestones.
3. Existing repo-local flows remain debuggable and scriptable rather than becoming opaque wrappers.

### Phase 18: Feedback-driven hardening work item automation

**Goal:** Turn classified feedback into deterministic hardening or regression work items that operators can queue and track.
**Requirements**: QUAL-03
**Depends on:** Phase 17
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd:plan-phase 18 to break down)

**Success criteria:**
1. Classified feedback can emit durable work-item artifacts instead of only advisory classification output.
2. Work items distinguish writer hardening, gate hardening, and regression follow-up clearly enough for operators to route them.
3. Operators can inspect pending or completed hardening work without re-reading raw feedback JSON manually.

### Phase 19: Historical accepted-workbook comparison

**Goal:** Compare generated workbooks against historically accepted outputs for the same API family and emit structured drift evidence.
**Requirements**: QUAL-04
**Depends on:** Phase 18
**Plans:** 0 plans

Plans:
- [ ] TBD (run /gsd:plan-phase 19 to break down)

**Success criteria:**
1. Gates can evaluate a generated workbook against one or more accepted historical family baselines.
2. Drift reports stay machine-readable and distinguish review-level wording/layout drift from harder structural failures.
3. Historical comparison complements rather than replaces the deterministic validation and control-plane artifacts already in place.

---
*Roadmap updated on 2026-04-08 after starting milestone v0.4*
