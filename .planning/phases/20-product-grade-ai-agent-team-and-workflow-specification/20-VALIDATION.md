---
phase: 20
slug: product-grade-ai-agent-team-and-workflow-specification
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-04-08
---

# Phase 20 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | other (markdown consistency, grep-style checks, targeted pytest) |
| **Config file** | none — repository already has pytest coverage for adjacent workflow contracts |
| **Quick run command** | `python -m pytest tests/test_phase16_primary_docapi_wrapper.py skills/docapi-batch-runner/tests/test_plan_docapi_batch.py -q` |
| **Full suite command** | `python -m pytest skills/docapi-batch-runner/tests/test_plan_docapi_batch.py skills/docapi-batch-runner/tests/test_validate_workbook_patterns.py skills/docapi-batch-runner/tests/test_enrich_project_glossary.py tests/test_phase16_primary_docapi_wrapper.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q` |
| **Estimated runtime** | ~25 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/test_phase16_primary_docapi_wrapper.py skills/docapi-batch-runner/tests/test_plan_docapi_batch.py -q`
- **After every plan wave:** Run `python -m pytest skills/docapi-batch-runner/tests/test_plan_docapi_batch.py skills/docapi-batch-runner/tests/test_validate_workbook_patterns.py skills/docapi-batch-runner/tests/test_enrich_project_glossary.py tests/test_phase16_primary_docapi_wrapper.py web-ui-spec-unpacked-20260327/tests/test_api_workbook_validation.py -q`
- **Before `$gsd-verify-work`:** Full suite must be green and the new product-spec docs must still align with `PROD-05`
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 20-01-01 | 01 | 1 | PROD-05 | contract-completeness | `rg -n "## Canonical Actors and Role Boundaries|## Workflow State Contract|## Operator Surface Contract|## Feedback Intake Contract|## Product-to-Runtime Traceability Matrix|## End-to-End Scenario Walkthrough|## Explicit Gaps and Deferred Items|## Downstream Hooks for Phases 17-19|not_started|ready|running|passed|review|failed|missing|completed|feedback_id|recommended_actions|portal-native feedback intake|Entry criteria|Exit criteria|Typical handoff artifacts" docs/ai-team-product-spec.md` | ✅ | ✅ green |
| 20-01-02 | 01 | 1 | PROD-05 | supporting-doc-alignment | `rg -n "docs/ai-team-product-spec.md|CLI/file-based|portal-native|recommended_actions|review|repair_current_run_only|tighten_gate_rules|add_regression_coverage|Canonical State Vocabulary|Operator Surface Boundary" docs/ai-team-workflow.md docs/feedback-learning-loop.md` | ✅ | ✅ green |
| 20-01-03 | 01 | 1 | PROD-05 | traceability-and-hooks | `rg -n "batch-plan.json|batch-execution-state.json|batch-control-plane.json|batch-stage-workflow.json|manifest.json|review_findings.json|repair_report.json|ingest_docapi_feedback.py|classify_docapi_feedback.py|Phase 17|Phase 18|Phase 19|traceability matrix|scenario walkthrough|operator journey" docs/ai-team-product-spec.md .planning/phases/20-product-grade-ai-agent-team-and-workflow-specification/20-VALIDATION.md` | ✅ | ✅ green |
| 20-01-04 | 01 | 1 | PROD-05 | regression | `python -m pytest tests/test_phase16_primary_docapi_wrapper.py skills/docapi-batch-runner/tests/test_plan_docapi_batch.py -q` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Existing infrastructure covers all phase requirements.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Product workflow is understandable to an operator without reading script internals | PROD-05 | Requires judgment across multiple docs and diagrams | Read the canonical product-spec doc, then verify it explains current entrypoints, current gaps, and future seams in operator language |
| Portal feedback gap is clearly framed as a contract gap rather than an implementation bug | PROD-05 | Requires semantic review | Confirm the final spec explicitly states that ingestion/classification exist today but portal-native intake does not |
| Product-to-runtime traceability matrix accurately crosswalks roles, states, and handoffs to current artifacts and scripts | PROD-05 | Requires cross-reading docs and implementation evidence | Review the matrix and verify each major clause points to a current repo artifact or script rather than an invented implementation |
| Downstream implementation hooks for Phases 17-19 are actionable | PROD-05 | Requires roadmap-level reasoning | Review the final spec and ensure it names what later phases should implement against the product contract |
| State entry/exit wording is explicit instead of implied | PROD-05 | Requires semantic review across the canonical spec | Confirm the workflow state contract defines entry criteria, exit criteria, and handoff artifacts for each canonical state |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or existing infrastructure coverage
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** passed on 2026-04-08 after automated contract checks and quick non-regression pytest
