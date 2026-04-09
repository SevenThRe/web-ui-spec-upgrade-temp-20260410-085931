# Quality Rubric

## Approval Checks

- Japanese item names are business-facing rather than raw code names.
- Generic filler text is removed from overview, sequence, and processing detail.
- Parameter descriptions are specific enough to guide implementation.
- Draft structure is compatible with the workbook template.

## Postcheck Checks

- Request/response sheets preserve hierarchy and indentation.
- Style extends correctly beyond the donor template range.
- `処理詳細` remains readable and does not shrink long text into tiny font.
- Sequence header rows, table labels, and metadata cells are visually coherent.
- Workbook sheet layout remains consistent with the reference template.

## Blocking Examples

- Style disappears on generated rows.
- Hierarchy is flattened or indent columns are lost.
- Processing detail becomes unreadable because of shrink-to-fit or overpacked cells.
- Item naming collapses into raw parameter keys instead of Japanese labels.
