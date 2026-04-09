# Phase 31: Reference-workbook UI-spec standardization for shared Vue components - Context

**Gathered:** 2026-04-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Define a component-mode UI-spec extraction and generation standard using the `itemBox` workbook/component pair as the first canonical reference.

This phase should strengthen how `web-ui-spec/` handles shared Vue components. It should not assume that every workbook follows the screen-plus-API pattern used by page specs.

</domain>

<decisions>
## Implementation Decisions

### Treat the workbook as a shared-component spec
- `reference/21.UI設計書-共通部品(項目表示ボックス).xlsx` is not a normal page workbook.
- The workbook documents one reusable component and its caller-facing contract.
- The internal sheet is closer to a component contract sheet than to an API request/response sheet.

### Split extraction into five stable blocks
- `表紙`: document metadata and the source of linked header cells
- `外部-機能概要`: component purpose and caller-controlled behavior summary
- `外部-画面レイアウト-項目表示ボックス`: object-level UI contract
- `内部-処理詳細`: props/defaults/events/usage example/visual rules/example blocks
- `改定履歴`: revision rows plus header linkage to the cover

### Use the workbook and Vue source for different truths
- Treat the workbook as the documentation-shape truth.
- Treat `E:\WorkSpace\socia2026\front\front\src\view\components\itembox.vue` as the implementation/behavior truth.
- Future extraction rules should compare the two instead of trusting either one blindly.

### Surface source drift explicitly
- Do not silently normalize mismatches between workbook labels and component code.
- The first known mismatch is:
  - workbook parameter table: `repeatDrag`
  - actual prop / usage example: `repeatDragFlag`

### Keep the reference workbook immutable for now
- Use the workbook in `reference/` as a donor and analysis source.
- Do not modify or promote it unless a later planning/execution step explicitly calls for that.

</decisions>

<specifics>
## Specific Ideas

### Object model from the layout sheet
- The layout sheet currently encodes these visible object groups:
  - drag icon
  - group-name label
  - item-type icon states for reserved/multi/calculation variants
  - setting icon
  - delete icon
  - selected-mark icon
  - item-title label
  - checkbox
  - sort-order icons
  - 12-split width-setting and error block

### Contract model from the internal sheet
- The internal sheet enumerates caller-facing props with optional defaults and prose descriptions.
- It also documents emitted events and their payload order.
- It includes a concrete component usage snippet and visual-rule prose for background colors and width-setting examples.
- The sheet embeds example images, so the phase should decide whether generation needs real images, image placeholders, or deterministic appendix/example blocks.

### Mapping to the current component implementation
- `defineProps(...)` in `itembox.vue` is the primary prop inventory.
- `defineEmits(...)` is the event contract source.
- `getItemBgType()` maps the visual background rules.
- `widthBoxes` and `widthSetting(...)` map the 12-split placement state model.
- The template's conditional icons and controls map directly to the layout-sheet object catalog.

</specifics>

<canonical_refs>
## Canonical References

**Downstream planning or execution should read these first.**

- `reference/21.UI設計書-共通部品(項目表示ボックス).xlsx`
- `E:\WorkSpace\socia2026\front\front\src\view\components\itembox.vue`
- `web-ui-spec/SKILL.md`
- `web-ui-spec/scripts/generate_from_template.py`
- `web-ui-spec/scripts/validate_spec.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable behavior already present
- The promoted UI generator already knows how to write layout object rows for screen-oriented specs.
- That existing capability should be extended intentionally instead of rewritten wholesale.

### New modeling need
- Shared-component specs need a data model for props, defaults, emitted events, usage snippets, visual-rule notes, and example blocks.
- That model is separate from API request/response generation and should not be forced into the same schema shape.

### Validation implications
- Validation and generation should eventually check workbook-to-code alignment for component props/events and flag mismatches.
- Embedded images in the reference workbook mean the phase must define a deterministic rule for preserving or representing illustrative examples.

</code_context>

<deferred>
## Deferred Ideas

- Automatic screenshot capture from rendered Vue components
- Full image reproduction or raster extraction during the first standardization pass
- Generalizing beyond the first canonical `itemBox` pair before the component-mode schema is stable

</deferred>

---

*Phase: 31-reference-workbook-ui-spec-standardization-for-shared-vue-co*
*Context gathered: 2026-04-09*
