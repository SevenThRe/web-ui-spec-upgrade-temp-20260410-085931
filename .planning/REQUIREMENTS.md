# Requirements: web-ui-spec-upgrade

**Defined:** 2026-04-08
**Core Value:** Generate trustworthy, reviewable API and UI design documents from real code and real templates without leaking sensitive source data to the cloud.

## v1 Requirements

### Promotion & Productization

- [ ] **PROM-01**: Operator can run the promoted API-spec pipeline from the primary package surface without depending on the unpacked snapshot layout.
- [ ] **PROM-02**: Operator can launch batch planning, execution, control-plane refresh, and owner routing from a more user-facing command surface than direct script paths.

### Quality Intelligence

- [ ] **QUAL-03**: Classified feedback can open deterministic regression or hardening work items instead of remaining advisory-only JSON.
- [ ] **QUAL-04**: Gates can compare a generated workbook against historically accepted outputs for the same API family and report structured drift evidence.

## v2 Requirements

### Product Surface Expansion

- **UX-01**: Operator can manage batch workflows from a browser-first orchestration console.
- **UX-02**: Operator can review promoted pipeline capabilities through task-focused guided flows instead of command-line flags alone.

### Learning Automation

- **QUAL-05**: Feedback-driven hardening can automatically update allowlisted writer or gate rule packs after approval.
- **QUAL-06**: Historical workbook comparison can learn family baselines from more than one accepted output generation.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Browser-first orchestration console | CLI and file-driven coordination are still the fastest path for this codebase |
| Freeform direct `.xlsx` editing as a normal repair path | Deterministic config, validation, and rule hardening remain safer and more auditable |
| Mandatory cloud-hosted AI coordination | The project remains local-first and enterprise-oriented |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| PROM-01 | Phase 16 | Pending |
| PROM-02 | Phase 17 | Pending |
| QUAL-03 | Phase 18 | Pending |
| QUAL-04 | Phase 19 | Pending |

**Coverage:**
- v1 requirements: 4 total
- Mapped to phases: 4
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-08*
*Last updated: 2026-04-08 after starting milestone v0.4*
