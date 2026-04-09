# Requirements: web-ui-spec-upgrade

**Defined:** 2026-04-08
**Core Value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## v1 Requirements

### Promotion & Productization

- [x] **PROM-01**: Operator can run the promoted API-spec pipeline from the primary package surface without depending on the unpacked snapshot layout.
- [x] **PROM-02**: Operator can launch batch planning, execution, control-plane refresh, and owner routing from a more user-facing command surface than direct script paths.

### Quality Intelligence

- [x] **QUAL-03**: Classified feedback can open deterministic regression or hardening work items instead of remaining advisory-only JSON.
- [x] **QUAL-04**: Gates can compare a generated workbook against historically accepted outputs for the same API family and report structured drift evidence.

### Product Workflow Specification

- [x] **PROD-05**: The project has a canonical product-grade AI agent team and workflow specification covering roles, state transitions, operator surface, and a formal feedback intake contract, including the current absence of a portal-native feedback entrypoint.

## v2 Requirements

### Product Surface Expansion

- **UX-01**: Operator can manage batch workflows from a browser-first orchestration console.
- **UX-02**: Operator can review promoted pipeline capabilities through task-focused guided flows instead of command-line flags alone.
- **UX-03**: The homepage clearly states what DocAPI is, who it serves, and why `/` and `/app` are intentionally separate surfaces.
- **UX-04**: The landing experience explains DocAPI's workflow through a flow-led narrative instead of dashboard-first framing.
- **UX-05**: The operator workspace is organized around workflow stages, queue state, evidence review, and next actions rather than raw implementation panes.
- **UX-06**: Homepage and operator workspace share bilingual terminology, reusable design tokens, and one coherent product language.
- **UX-07**: The product surface ships with acceptance guidance, docs alignment, and rollout-ready entrypoints for homepage and operator workspace use.
- **UX-08**: The live React homepage at `/` ships as the real product portal in `docapi-tools`, using real summary data and preserving `/app` as the operator route.
- **UX-09**: The production `/app` route can be refactored without losing task creation, queue review, candidate confirmation, or artifact access.
- **UX-10**: The production SPA shares one bilingual design system and product language across homepage and operator routes.
- **UX-11**: Production cutover removes prototype drift and leaves the live portal and docs in a reviewable, restartable state.

### Learning Automation

- **QUAL-05**: Feedback-driven hardening can automatically update allowlisted writer or gate rule packs after approval.
- **QUAL-06**: Historical workbook comparison can learn family baselines from more than one accepted output generation.

### Shared Component UI Specifications

- **QUAL-07**: The promoted `web-ui-spec` pipeline can generate a shared-component UI-spec workbook from curated workbook structure plus Vue component evidence, covering cover/header linkage, external overview, layout-object catalog, and internal prop/event/example blocks without forcing page/API-only assumptions.
- **QUAL-08**: Component-mode validation can compare workbook contract blocks against extracted Vue evidence and report drift explicitly, including prop/event mismatches and unresolved illustration placeholders.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Browser-first orchestration console | CLI and file-driven coordination are still the fastest path for this codebase |
| Freeform direct `.xlsx` editing as a normal repair path | Deterministic config, validation, and rule hardening remain safer and more auditable |
| Mandatory cloud-hosted AI coordination | The project remains local-first and enterprise-oriented |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| PROM-01 | Phase 16 | Complete |
| PROM-02 | Phase 17 | Complete |
| QUAL-03 | Phase 18 | Complete |
| QUAL-04 | Phase 19 | Complete |
| QUAL-05 | Phase 30 | Complete |
| QUAL-06 | Phase 30 | Complete |
| QUAL-07 | Phase 31 | Planned |
| QUAL-08 | Phase 31 | Planned |
| PROD-05 | Phase 20 | Complete |
| UX-03 | Phase 21 | Complete |
| UX-04 | Phase 22 | Complete |
| UX-05 | Phase 23 | Complete |
| UX-06 | Phase 24 | Complete |
| UX-07 | Phase 25 | Complete |
| UX-08 | Phase 26 | Complete |
| UX-09 | Phase 27 | Complete |
| UX-10 | Phase 28 | Complete |
| UX-11 | Phase 29 | Complete |

**Coverage:**
- v1 requirements: 5 total
- v2 requirements: 13 total
- Mapped to phases: 18
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-08*
*Last updated: 2026-04-09 after planning Phase 31*
