# Phase 31: Reference-workbook UI-spec standardization for shared Vue components - Research

**Researched:** 2026-04-09 [VERIFIED: local date]
**Domain:** Component-mode UI-spec generation for shared Vue components using the `itemBox` reference workbook and the live `itembox.vue` contract. [VERIFIED: `31-CONTEXT.md`; `reference/21.UI設計書-共通部品(項目表示ボックス).xlsx`; `E:\WorkSpace\socia2026\front\front\src\view\components\itembox.vue`]
**Confidence:** HIGH for source structure, MEDIUM for execution design choices. [VERIFIED: local workbook/component inspection] [ASSUMED]

<user_constraints>
## User Constraints

- The planning target is the shared-component workbook `reference/21.UI設計書-共通部品(項目表示ボックス).xlsx`, not a generic screen or API workbook. [VERIFIED: user prompt; `31-CONTEXT.md`]
- The paired implementation source is `E:\WorkSpace\socia2026\front\front\src\view\components\itembox.vue`. Workbook behavior claims must be reconciled against this file. [VERIFIED: user prompt; local file read]
- Work must stay in the `ui-spec-core` lane and follow the repo startup/harness contract. [VERIFIED: `AGENTS.md`; `harness/feature-list.json`]
- Prefer scripted generation and validation over manual `.xlsx` edits. The workbook under `reference/` is a donor/reference, not an editable output target. [VERIFIED: `AGENTS.md`]
- If workbook prose and Vue implementation disagree, the plan must surface drift explicitly instead of silently normalizing it away. [VERIFIED: `31-CONTEXT.md`; local workbook/component inspection]
- Automated tests must not depend on the external `E:\WorkSpace\...` component path. A repo-local fixture or frozen sample is required for deterministic regression coverage. [ASSUMED]

### Out of Scope For This Phase

- Manual correction of the donor workbook in `reference/`. [VERIFIED: `AGENTS.md`]
- Treating shared components as if they were page-level screen + API specs. [VERIFIED: `31-CONTEXT.md`]
- Full raster-image extraction or screenshot automation as a requirement for the first component-mode standard. [ASSUMED]
- Silently aliasing workbook names to code names, including `repeatDrag` -> `repeatDragFlag`. [VERIFIED: `31-CONTEXT.md`; local workbook/component inspection]
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| QUAL-07 | The promoted `web-ui-spec` pipeline can generate a shared-component UI-spec workbook from curated workbook structure plus Vue component evidence, covering cover/header linkage, external overview, layout-object catalog, and internal prop/event/example blocks without forcing page/API-only assumptions. [ASSUMED] | `## Workbook Findings`, `## Component Findings`, `## Recommended Architecture`, `## Validation Architecture` |
| QUAL-08 | Component-mode validation can compare workbook contract blocks against extracted Vue evidence and report drift explicitly, including prop/event mismatches and unresolved illustration placeholders. [ASSUMED] | `## Component Findings`, `## Recommended Architecture`, `## Common Pitfalls`, `## Validation Architecture` |
</phase_requirements>

## Summary

The `itemBox` workbook is structurally different from the screen-oriented samples that the promoted `web-ui-spec` package already handles. It has five stable sheets: `表紙`, `外部-機能概要`, `外部-画面レイアウト-項目表示ボックス`, `内部-処理詳細`, and `改定履歴`. The internal sheet is not an API processing-detail block. It is a shared-component contract sheet with prop/default rows, event rows, a usage example snippet, visual-rule prose, and embedded illustrative examples. [VERIFIED: local workbook inspection]

The live `itembox.vue` implementation confirms that the canonical contract is component-centric. `defineProps(...)` exposes caller-facing props such as `groupName`, `widthSettingFlag`, `repeatDragFlag`, `widthOption`, and `checkBoxStatus`. `defineEmits(...)` exposes four events: `operateClick`, `widthSetting`, `sortOrderClick`, and `checkBoxOnChange`. The template and helper methods map directly to workbook sections for layout objects, visual rules, and width-setting behavior. [VERIFIED: local file read]

The correct Phase 31 design is to keep the existing external overview/layout model, but add one explicit component-mode contract block for internal processing details. The generator should not overload `processing.apis` with fake request/response content. Instead, it should branch on a new `component_contract.mode = "shared_component"` model that drives internal-sheet generation, while validator logic compares workbook rows back to extracted Vue evidence and reports drift such as `repeatDrag` vs `repeatDragFlag`. [ASSUMED]

**Primary recommendation:** add a new top-level `component_contract` data model, extend `analyze_code.py` with a component-focused extraction mode, keep existing `screens`/`layouts` support for external sheets, and add validator support for workbook-to-code drift reporting with explicit placeholder warnings. [ASSUMED]

## Workbook Findings

### Sheet Contract

- `表紙` provides user/project/system/feature header cells that are linked into `内部-処理詳細`. [VERIFIED: local workbook inspection]
- `外部-機能概要` summarizes component purpose and caller-visible behavior. [VERIFIED: local workbook inspection]
- `外部-画面レイアウト-項目表示ボックス` contains one component-level object catalog, not a page screen flow. [VERIFIED: local workbook inspection]
- `内部-処理詳細` has these stable row groups:
  - rows `13-41`: parameter names such as `groupName`, `itemName`, `widthSettingFlag`, `repeatDrag`, and `checkBoxStatus`
  - rows `45-62`: event names and return-value notes for `operateClick`, `widthSetting`, `sortOrderClick`, and `checkBoxOnChange`
  - rows `67-86`: concrete Vue usage snippet
  - rows `90-112`: visual rules and width-setting example prose
  - embedded images anchored around rows `98`, `113`, and `115`
  [VERIFIED: local workbook inspection]
- `改定履歴` is part of the component workbook contract and should be preserved by generation/validation like the other UI-spec sheets. [VERIFIED: local workbook inspection]

### Layout Object Inventory

The layout sheet encodes stable object groups that map cleanly to the Vue template:

- object 1: drag icon
- object 2: group-name label
- object 3: item-type icon state group
- object 4: settings icon
- object 5: delete icon
- object 6: selected-mark icon
- object 7: item-title label
- object 8: checkbox
- object 9: sort-order icons
- object 10 plus error block: 12-split width-setting area and error row

[VERIFIED: local workbook inspection]

## Component Findings

### Prop Contract

`itembox.vue` defines these relevant props in code:

- `groupName`
- `itemName`
- `productType`
- `widthSettingFlag`
- `settingDsp`
- `deleteDsp`
- `checkBoxDsp`
- `selectMarkUsed`
- `selectMarkDsp`
- `appendClass`
- `itemKey`
- `itemTileType`
- `itemGroupType`
- `backgroundColorUsed`
- `structureType`
- `keyWord`
- `multiFlag`
- `reservedFlag`
- `repeatDragFlag`
- `widthOption`
- `firstFlag`
- `lastFlag`
- `sortOrderFlag`
- `sortOrderType`
- `itemCategory`
- `checkBoxStatus`

[VERIFIED: local file read]

The workbook parameter block closely matches this list but still uses `repeatDrag`, while the code and usage example use `repeatDragFlag`. This is the first mandatory drift case for Phase 31. [VERIFIED: local workbook/component inspection]

### Event And Behavior Contract

`defineEmits(...)` exposes:

- `operateClick`
- `widthSetting`
- `sortOrderClick`
- `checkBoxOnChange`

[VERIFIED: local file read]

The visual-rule and example sections map directly to code helpers:

- `getItemBgType()` describes the background-color rules shown in workbook rows `90-96`
- `widthBoxes` and `widthSetting(...)` describe the 12-split placement rules shown in workbook rows `110+`
- `sortOrderChange(...)` and `checkBoxOnChange(...)` explain the event payload and caller interaction patterns

[VERIFIED: local file read; local workbook inspection]

## Recommended Architecture

### Pattern 1: Keep External Sheets On The Existing `screens` / `layouts` Path

The promoted generator already handles `overview.screens`, `screens[]`, and `layouts[]` for external overview and layout sheets. Phase 31 should reuse that for the shared-component workbook instead of creating a separate external-sheet model. [VERIFIED: `web-ui-spec/scripts/generate_from_template.py`; local workbook inspection]

### Pattern 2: Add One Explicit Top-Level `component_contract`

The new internal-sheet model should live under a top-level block such as:

```json
{
  "component_contract": {
    "mode": "shared_component",
    "component_id": "itemBox",
    "component_name": "項目表示ボックス（itemBox）",
    "summary": "パラメータにより、活性・非活性、表示・非表示を制御する",
    "props": [],
    "events": [],
    "usage_example": { "lines": [] },
    "visual_rules": [],
    "drift_candidates": []
  }
}
```

This avoids abusing `processing.apis` for non-API workbooks while staying close to the current config-driven generator. [ASSUMED]

### Pattern 3: Add Component Extraction Mode To `analyze_code.py`

`analyze_code.py` should gain a component-focused mode, for example:

- `--component-file <path>`
- optional `--component-id <itemBox>`
- output keys for `component_contract`, `layout_hints`, and `drift_candidates`

The first canonical output should be able to seed the `itemBox` sample/config surface from a repo-local Vue fixture rather than relying on the live external workspace path during tests. [ASSUMED]

### Pattern 4: Generator Branches On `component_contract.mode`

When `component_contract.mode == "shared_component"`:

- keep existing cover / overview / layout generation
- replace the internal API-detail branch with component contract rendering
- write prop rows, event rows, usage-example lines, and visual-rule/example blocks into `内部-処理詳細`
- preserve donor images if the template already includes them, otherwise emit deterministic placeholder text with a fixed prefix such as `[ILLUSTRATION PLACEHOLDER]`

[ASSUMED]

### Pattern 5: Validator Accepts Optional Component Analysis Input

The validator should keep workbook-structure checks local to the generated file, but optional `--analysis-json` input should enable workbook-to-code drift reporting:

- missing workbook prop for a code prop
- missing code prop for a workbook row
- prop-name mismatch such as `repeatDrag` vs `repeatDragFlag`
- event drift
- unresolved illustration placeholders

[ASSUMED]

## Common Pitfalls

### Pitfall 1: Overloading `processing.apis` With Fake Component APIs

This would keep old generator code paths alive, but it would distort the meaning of the workbook and make validation rules harder to read. The internal sheet is documenting component props/events, not request/response payloads. [ASSUMED]

### Pitfall 2: Letting Tests Read `E:\WorkSpace\...` Directly

That would make regression coverage machine-specific and brittle. The plan should freeze a repo-local fixture for deterministic tests while keeping the live `itembox.vue` path as the research/manual truth source. [ASSUMED]

### Pitfall 3: Preserving Images Only When The Template Happens To Have Them

If the generation path silently drops examples whenever the donor template lacks embedded images, the resulting workbook will look complete but lose important review context. A deterministic placeholder rule is required. [ASSUMED]

### Pitfall 4: Auto-Normalizing Drift

If `repeatDrag` is silently rewritten to `repeatDragFlag`, the system hides exactly the mismatch reviewers need to see. Drift must be reported, not erased. [VERIFIED: `31-CONTEXT.md`; local workbook/component inspection]

## Likely Scope Split

Phase 31 should be executed as three plans:

1. `31-01` — component-mode schema, extractor, canonical `itemBox` sample, and docs
2. `31-02` — generator rendering for shared-component workbooks, including deterministic example-block behavior
3. `31-03` — validator support and workbook-to-code drift reporting

[ASSUMED]

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | `pytest` via `python -m pytest` [VERIFIED: repo convention] |
| Quick run command | `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py tests/test_component_spec_validation.py -q` [ASSUMED] |
| Full suite command | `python -m pytest tests -q` [VERIFIED: `AGENTS.md`] |

### Requirement -> Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| QUAL-07 | Component contract extraction and generation can produce a shared-component workbook without screen/API-only assumptions. [ASSUMED] | unit + integration | `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py -q` [ASSUMED] | ❌ created in phase |
| QUAL-08 | Validator can compare workbook contract blocks with extracted component evidence and report drift plus unresolved illustration placeholders. [ASSUMED] | unit + integration | `python -m pytest tests/test_component_spec_validation.py -q` [ASSUMED] | ❌ created in phase |

### Sampling Rate

- After `31-01` task commits: `python -m pytest tests/test_component_contract_analysis.py -q`
- After `31-02` task commits: `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py -q`
- After `31-03` task commits: `python -m pytest tests/test_component_contract_analysis.py tests/test_component_template_generation.py tests/test_component_spec_validation.py -q`
- Before phase verification: `python -m pytest tests -q`

### Wave 0 Gaps

- `tests/test_component_contract_analysis.py` must be created with a repo-local `itembox.vue` fixture
- `tests/test_component_template_generation.py` must lock the shared-component workbook layout and internal-sheet rows
- `tests/test_component_spec_validation.py` must lock drift reporting and placeholder warnings

## Sources

### Primary (HIGH confidence)

- `.planning/phases/31-reference-workbook-ui-spec-standardization-for-shared-vue-co/31-CONTEXT.md`
- `reference/21.UI設計書-共通部品(項目表示ボックス).xlsx`
- `E:\WorkSpace\socia2026\front\front\src\view\components\itembox.vue`
- `web-ui-spec/SKILL.md`
- `web-ui-spec/scripts/analyze_code.py`
- `web-ui-spec/scripts/generate_from_template.py`
- `web-ui-spec/scripts/validate_spec.py`
- `web-ui-spec/references/config-generation-rules.md`
- `web-ui-spec/references/quality-criteria.md`
- `tests/test_ui_template_generation.py`

### Secondary (MEDIUM confidence)

- `web-ui-spec/samples/comprehensive_sample.json`
- `web-ui-spec/QUICK_START.md`

## Metadata

- Research date: 2026-04-09 [VERIFIED: local date]
- Valid until: the component workbook template or `itembox.vue` contract changes materially. [ASSUMED]
- No external web research was required because the phase is defined by local workbook and code evidence. [VERIFIED: research scope]
