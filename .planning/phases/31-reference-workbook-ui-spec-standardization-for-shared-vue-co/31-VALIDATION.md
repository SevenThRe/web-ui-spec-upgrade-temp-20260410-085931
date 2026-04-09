---
phase: 31
slug: reference-workbook-ui-spec-standardization-for-shared-vue-co
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-09
---

# Phase 31 — Validation Strategy

> Per-phase validation contract for shared-component UI-spec generation and drift reporting.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest` via `python -m pytest` |
| **Config file** | none in repo root |
| **Quick run command** | `31-01: python -m pytest tests/test_component_contract_analysis.py -q ; 31-02 closeout: python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py -q ; 31-03 closeout: python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py tests/test_component_spec_validation.py -q` |
| **Full suite command** | `python -m pytest tests -q` |
| **Estimated runtime** | ~10 seconds for quick suites, ~45 seconds for the full suite |

---

## Sampling Rate

- **After every Plan 31-01 task commit:** Run `python -m pytest tests/test_component_contract_analysis.py -q`
- **After every Plan 31-02 task commit:** Run `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py -q`
- **After every Plan 31-03 task commit:** Run `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py tests/test_component_spec_validation.py -q`
- **After every plan wave:** Run `python -m pytest tests -q`
- **Before `$gsd-verify-work`:** Full suite must be green and a component-mode smoke path must prove workbook generation plus drift-aware validation
- **Max feedback latency:** 10 seconds for quick suites, 45 seconds for the full suite

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 31-01-01 | 01 | 1 | QUAL-07 | T-31-01-01 | component extraction reads managed fixture/config inputs and emits explicit contract keys instead of ad hoc parsing output | unit | `python -m pytest tests/test_component_contract_analysis.py -q` | ❌ created in phase | ⬜ pending |
| 31-01-02 | 01 | 1 | QUAL-07 | T-31-01-02 | canonical sample/config preserves workbook/code drift explicitly instead of normalizing prop names | integration | `python -m pytest tests/test_component_contract_analysis.py -q` | ❌ created in phase | ⬜ pending |
| 31-02-01 | 02 | 2 | QUAL-07 | T-31-02-01 | generator writes component internal-sheet blocks without requiring fake API request/response content | integration | `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py -q` | ❌ created in phase | ⬜ pending |
| 31-02-02 | 02 | 2 | QUAL-07 | T-31-02-02 | example blocks preserve donor images or emit deterministic placeholders with a fixed prefix | integration | `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py -q` | ❌ created in phase | ⬜ pending |
| 31-03-01 | 03 | 3 | QUAL-08 | T-31-03-01 | validator compares workbook props/events against extracted component evidence and reports drift codes deterministically | unit + integration | `python -m pytest tests/test_component_spec_validation.py -q` | ❌ created in phase | ⬜ pending |
| 31-03-02 | 03 | 3 | QUAL-08 | T-31-03-02 | unresolved illustration placeholders are reported explicitly rather than treated as invisible success | integration | `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py tests/test_component_spec_validation.py -q` | ❌ created in phase | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] No separate pre-phase Wave 0 scaffolding is required; each quick suite starts only after the corresponding phase files exist.
- [x] `tests/test_component_contract_analysis.py`, `tests/test_component_template_generation.py`, and `tests/test_component_spec_validation.py` are all introduced inside this phase and sampled in the wave where they first exist.
- [x] Existing `tests/test_ui_template_generation.py` remains a non-regression guard for screen-oriented layout generation; component-mode tests supplement it rather than replacing it.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Generated workbook still reads like the `itemBox` donor workbook rather than a generic screen/API export | QUAL-07 | Requires human comparison of sheet flow, captions, and row-group intent | Generate the component sample workbook and compare the five-sheet flow plus `内部-処理詳細` blocks against `reference/21.UI設計書-共通部品(項目表示ボックス).xlsx` |
| Layout object catalog still matches the visual intent of `itembox.vue` | QUAL-07 | Requires code/workbook interpretation rather than only string equality | Review the layout sheet object rows against the Vue template blocks for drag icon, group name, item-type icon states, settings, delete, selected mark, checkbox, sort order, and width-setting area |
| Drift reporting is reviewer-friendly, especially for `repeatDrag` vs `repeatDragFlag` | QUAL-08 | Requires judgment on warning language and reviewer actionability | Run validator with `--analysis-json` and confirm the drift output names both workbook and code values explicitly |
| Placeholder behavior is understandable when donor images are not available | QUAL-08 | Requires workbook inspection | Generate from a template path without embedded example images and confirm placeholder captions are visible and validator warnings are actionable |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all missing references
- [x] No watch-mode flags
- [x] Feedback latency < 30s for quick suites
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
