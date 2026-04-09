---
phase: 30
slug: controlled-self-learning-upgrade-surface-for-docapi
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-09
---

# Phase 30 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.0.2` via `python -m pytest` |
| **Config file** | none in repo root |
| **Quick run command** | `Wave 1: python -m pytest tests/test_learning_rule_promotions.py -q ; Wave 1 closeout: python -m pytest tests/test_learning_rule_promotions.py tests/test_docapi_learning_cli.py -q ; Wave 2 closeout: python -m pytest tests/test_baseline_family_registry.py tests/test_docapi_learning_cli.py tests/test_accepted_workbook_compare.py -q` |
| **Full suite command** | `python -m pytest tests -q` |
| **Estimated runtime** | ~25 seconds for the quick suite, ~45 seconds for the full suite |

---

## Sampling Rate

- **After every Plan 30-01 task commit:** Run `python -m pytest tests/test_learning_rule_promotions.py -q`, and after Task 2 closeout expand to `python -m pytest tests/test_learning_rule_promotions.py tests/test_docapi_learning_cli.py -q`
- **After every Plan 30-02 task commit:** Run `python -m pytest tests/test_baseline_family_registry.py -q`, and after Task 2 closeout expand to `python -m pytest tests/test_baseline_family_registry.py tests/test_docapi_learning_cli.py tests/test_accepted_workbook_compare.py -q`
- **After every plan wave:** Run `python -m pytest tests -q`
- **Before `$gsd-verify-work`:** Full suite must be green and CLI smoke must prove proposal lifecycle plus baseline-family resolution
- **Max feedback latency:** 25 seconds for quick suites, 45 seconds for full-suite wave gates

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 30-01-01 | 01 | 1 | QUAL-05 | T-30-01-03 | proposal payloads fail closed until validated and approved | unit | `python -m pytest tests/test_learning_rule_promotions.py -q` | ❌ created in phase | ⬜ pending |
| 30-01-02 | 01 | 1 | QUAL-05 | T-30-01-01 | active rule packs do not change before explicit promote/activate | integration | `python -m pytest tests/test_learning_rule_promotions.py tests/test_docapi_learning_cli.py -q` | ❌ created in phase | ⬜ pending |
| 30-02-01 | 02 | 2 | QUAL-06 | T-30-02-04 | accepted baseline families admit only curated managed copies with provenance | unit | `python -m pytest tests/test_baseline_family_registry.py -q` | ❌ created in phase | ⬜ pending |
| 30-02-02 | 02 | 2 | QUAL-06 | T-30-02-05 | compare/gate flows resolve deterministic baseline sets from the family registry | integration | `python -m pytest tests/test_baseline_family_registry.py tests/test_docapi_learning_cli.py tests/test_accepted_workbook_compare.py -q` | ❌ created in phase | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] No separate pre-phase Wave 0 scaffolding is required because the quick suites are defined per wave/task and only reference tests once that wave creates them.
- [x] The phase still creates `tests/test_learning_rule_promotions.py`, `tests/test_baseline_family_registry.py`, and `tests/test_docapi_learning_cli.py`, but they are sampled at the wave where they first exist.
- [x] `tests/test_accepted_workbook_compare.py` becomes part of the quick suite once Plan 30-02 Task 2 touches `scripts/accepted_workbook_compare.py`.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Proposal lifecycle is clearly governed instead of silently mutating runtime behavior | QUAL-05 | Requires reviewing CLI/user flow plus stored artifacts together | Create a proposal, inspect stored state, confirm active aliases remain unchanged until explicit `activate` |
| Active runtime surfaces remain deterministic after learning features are added | QUAL-05 | Requires semantic review of command boundaries and execution flow | Review `docapi` commands and verify generate/gate paths read only the active pack metadata rather than pending proposals |
| Baseline-family adoption only accepts curated managed copies, not arbitrary `output/` references | QUAL-06 | Requires provenance review across copied files and metadata | Adopt one accepted workbook, verify copied storage location, hash, source run, and acceptance rationale are all recorded |
| Automatic baseline resolution is understandable and reviewable by an operator | QUAL-06 | Requires inspecting CLI output and registry contents together | Run the family-list or resolution surface and confirm operators can see which exemplars are active for a family and why |
| Rollback and re-activation semantics are explicit and recoverable | QUAL-05 | Requires judgment across state transitions and audit records | Promote two versions, activate the later one, then rollback or reactivate the earlier one and verify the audit trail remains coherent |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all missing references
- [x] No watch-mode flags
- [x] Feedback latency < 30s for quick suites
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
