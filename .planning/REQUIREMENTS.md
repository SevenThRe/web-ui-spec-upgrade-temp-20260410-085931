# Requirements: web-ui-spec-upgrade

**Defined:** 2026-04-08
**Core Value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## v1 Requirements

### Team Operations

- [x] **TEAM-01**: Operator can submit multiple APIs into one batch workflow and inspect stage-by-stage status for each target from shared run artifacts.
- [x] **TEAM-02**: Operator can route scan, draft, review, and repair stages to distinct worker roles without losing run context or artifact lineage.

### Quality Hardening

- [x] **QUAL-01**: Operator can validate generated workbooks against multiple reference patterns and receive structured pass/review/fail evidence.
- [x] **QUAL-02**: Writer and gates can reuse richer glossary mappings inferred from code, checked-in docs, and prior generated workbooks.

## v2 Requirements

### Promotion & Productization

- **PROM-01**: Selected API-spec capabilities can be promoted from `web-ui-spec-unpacked-20260327/` into the primary package without regressing current runs.
- **PROM-02**: Batch/team workflows can be exposed through a more operator-friendly surface than raw script invocation.

### Quality Intelligence

- **QUAL-03**: Feedback classifications can automatically open regression or hardening work items instead of remaining advisory only.
- **QUAL-04**: Gates can compare current workbook snapshots against historically accepted outputs for the same API family.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Browser-first orchestration console | CLI and file-driven coordination are still the fastest path for this codebase |
| Freeform direct `.xlsx` editing as a normal repair path | Deterministic config, validation, and rule hardening remain safer and more auditable |
| Mandatory cloud-hosted AI coordination | The project remains local-first and enterprise-oriented |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| TEAM-01 | Phase 12 | Complete |
| TEAM-02 | Phase 13 | Complete |
| QUAL-01 | Phase 14 | Complete |
| QUAL-02 | Phase 15 | Complete |

**Coverage:**
- v1 requirements: 4 total
- Mapped to phases: 4
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-08*
*Last updated: 2026-04-08 after completing milestone v0.3 on disk*
