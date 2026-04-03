# Template Marker System Design Document

## Problem Statement

The `generate_from_template.py` script relies on hardcoded row numbers in a `PROTO` dictionary to reference template rows in the Excel file `template_clean.xlsx`. This creates a brittle dependency: any changes to the template structure (adding or removing rows) break the script unless the hardcoded row numbers are manually updated.

### Current Implementation Issues

**Current PROTO dictionary:**
```python
PROTO = {
    'spacer':        8,
    'component':     9,
    'spacer2':      10,
    'action_first': 11,
    'api_label':    12,
    'api_value':    13,
    'req_label':    14,
    'req_header':   15,
    'req_data':     16,
    'spacer_api':   19,
    'resp_label':   20,
    'resp_desc':    21,
    'resp_mode':    22,
    'resp_header':  23,
    'resp_data':    24,
    'note':         29,
    'end_spacer1':  39,
    'end_spacer2':  40,
    'sub_action':   41,
}

# Also LAYOUT_PROTO with similar issues:
LAYOUT_PROTO = {
    'screen_id':     95,
    'screen_name':   96,
    'spacer':        97,
    'init_header':   98,
    # ... etc
}
```

**Problems:**
1. If a row is inserted above row 8, all subsequent row numbers become incorrect
2. No way to know which rows are "active" in the template without reading the code
3. Template maintainers cannot self-document their changes
4. Different templates with different structures require forking the entire script

---

## Proposed Solution: Marker-Based Row Discovery

### Overview

Instead of hardcoding row numbers, we embed **markers** in the Excel template itself. The script scans for these markers on load and dynamically builds the PROTO dictionaries. This approach:

- **Self-documents the template** – the markers are visible in the Excel file
- **Survives row insertions** – as long as markers move with their rows, the script adapts
- **Supports multiple template variants** – different templates can have different structures
- **Maintains backward compatibility** – if markers aren't found, falls back to hardcoded values

### Marker Storage Strategy

**Option A: Hidden Column (Recommended)**
- Add a hidden column (e.g., `BA` or `BB`) to store marker strings
- Example marker in cell `BA9`: `__PROTO_COMPONENT__`
- Markers are human-readable, easily searchable in Excel
- Can be viewed by unhiding the column for debugging

**Option B: Cell Comments**
- Store markers in cell comments (notes) on column A or B
- Less visible but also less cluttered
- Requires opening comment dialog to see markers

**Option C: Cell Values with Prefix**
- Use a special prefix in regular cells (e.g., "🔖__PROTO_COMPONENT__")
- Visible but requires careful placement to avoid breaking layout
- Not recommended for production use

### Recommended Implementation: Hidden Column with Prefix Row

**Marker Column:** Column `BA` (hidden by default)
**Marker Format:** `__PROTO_{SECTION}_{NAME}__`

**Example marker mapping in template_clean.xlsx:**

| Row | Description | Column BA Marker |
|-----|-------------|-----------------|
| 8   | Spacer      | `__PROTO_PROCESSING_SPACER__` |
| 9   | Component   | `__PROTO_PROCESSING_COMPONENT__` |
| 10  | Spacer2     | `__PROTO_PROCESSING_SPACER2__` |
| 11  | Action First| `__PROTO_PROCESSING_ACTION_FIRST__` |
| 12  | API Label   | `__PROTO_PROCESSING_API_LABEL__` |
| 13  | API Value   | `__PROTO_PROCESSING_API_VALUE__` |
| ... | ... | ... |
| 95  | Screen ID   | `__PROTO_LAYOUT_SCREEN_ID__` |
| 96  | Screen Name | `__PROTO_LAYOUT_SCREEN_NAME__` |

---

## Python Implementation: Marker Scanner Function

### Core Scanning Function

```python
def scan_template_markers(worksheet, marker_column='BA'):
    """
    Scan a worksheet for template markers and return a dict mapping
    marker names to row numbers.

    Args:
        worksheet: openpyxl worksheet object
        marker_column: column letter containing markers (default: 'BA')

    Returns:
        dict: {marker_name: row_number}

    Example:
        >>> markers = scan_template_markers(ws)
        >>> markers['__PROTO_PROCESSING_COMPONENT__']
        9
    """
    markers = {}

    for row_idx, row in enumerate(worksheet.iter_rows(min_col=column_index_from_string(marker_column),
                                                       max_col=column_index_from_string(marker_column),
                                                       values_only=False), start=1):
        cell = row[0]
        if cell.value and isinstance(cell.value, str):
            marker_str = cell.value.strip()
            # Check if it looks like a marker (starts and ends with __)
            if marker_str.startswith('__PROTO_') and marker_str.endswith('__'):
                markers[marker_str] = row_idx

    return markers
```

### Builder Function to Create PROTO Dictionaries

```python
def build_proto_from_markers(worksheet, marker_column='BA', fallback_proto=None):
    """
    Build PROTO dictionaries by scanning markers in the template.
    Falls back to hardcoded PROTO if markers not found.

    Args:
        worksheet: openpyxl worksheet object
        marker_column: column letter containing markers (default: 'BA')
        fallback_proto: dict of fallback values (default: current hardcoded PROTO)

    Returns:
        dict: marker_name -> row_number mapping
    """
    if fallback_proto is None:
        fallback_proto = {
            'spacer':        8,
            'component':     9,
            'spacer2':      10,
            'action_first': 11,
            'api_label':    12,
            'api_value':    13,
            'req_label':    14,
            'req_header':   15,
            'req_data':     16,
            'spacer_api':   19,
            'resp_label':   20,
            'resp_desc':    21,
            'resp_mode':    22,
            'resp_header':  23,
            'resp_data':    24,
            'note':         29,
            'end_spacer1':  39,
            'end_spacer2':  40,
            'sub_action':   41,
        }

    # Scan for markers
    markers = scan_template_markers(worksheet, marker_column)

    # If no markers found, use fallback
    if not markers:
        logging.warning(
            "No template markers found in column %s. Using hardcoded PROTO values. "
            "Consider adding markers to the template for robustness.",
            marker_column
        )
        return fallback_proto

    # Convert marker names to short keys (e.g., '__PROTO_PROCESSING_COMPONENT__' -> 'component')
    proto = {}
    for marker, row_num in markers.items():
        # Extract short key from marker: __PROTO_PROCESSING_COMPONENT__ -> component
        parts = marker.replace('__PROTO_', '').replace('__', '').split('_', 1)
        if len(parts) == 2:
            section, key_name = parts
            short_key = key_name.lower()
            proto[short_key] = row_num

    # Log what was found
    logging.info(
        "Found %d template markers in column %s. Built PROTO dict with %d entries.",
        len(markers), marker_column, len(proto)
    )

    return proto
```

### Integration into TemplateGenerator Class

```python
class TemplateGenerator:
    """テンプレートベースのUI設計書ジェネレーター"""

    def __init__(self, config, template_path=None, use_markers=True):
        self.config = config
        self.use_markers = use_markers

        if template_path is None:
            template_path = Path(__file__).parent.parent / "assets" / "template_clean.xlsx"

        self.tpl_path = Path(template_path)
        if not self.tpl_path.exists():
            raise FileNotFoundError(f"テンプレートが見つかりません: {template_path}")

        self.wb = load_workbook(self.tpl_path)
        self._proto_wb = load_workbook(self.tpl_path)
        self._proto_ws = self._proto_wb["内部-処理詳細"]
        self._proto_max_col = self._proto_ws.max_column

        # Build PROTO dictionaries using markers if available
        if use_markers:
            self.PROTO = self._build_proto_dicts()
        else:
            # Use hardcoded fallback
            self.PROTO = PROTO  # Original hardcoded dict

        # Existing code for layout proto...
        if LAYOUT_PROTO_SHEET in self._proto_wb.sheetnames:
            self._layout_proto_ws = self._proto_wb[LAYOUT_PROTO_SHEET]
            self._layout_proto_max_col = self._layout_proto_ws.max_column
            if use_markers:
                self.LAYOUT_PROTO = self._build_layout_proto_dicts()
            else:
                self.LAYOUT_PROTO = LAYOUT_PROTO  # Original hardcoded dict

    def _build_proto_dicts(self):
        """Build PROTO dict from template markers."""
        return build_proto_from_markers(self._proto_ws, marker_column='BA', fallback_proto=PROTO)

    def _build_layout_proto_dicts(self):
        """Build LAYOUT_PROTO dict from template markers."""
        return build_proto_from_markers(self._layout_proto_ws, marker_column='BA', fallback_proto=LAYOUT_PROTO)
```

---

## Migration Steps

### Phase 1: Add Markers to Template (One-time Setup)

1. **Open `template_clean.xlsx` in Excel**
2. **Unhide column BA** (right-click column header → Unhide)
3. **Add marker strings** to column BA for each row used in PROTO dictionaries:
   ```
   Row 8:  __PROTO_PROCESSING_SPACER__
   Row 9:  __PROTO_PROCESSING_COMPONENT__
   Row 10: __PROTO_PROCESSING_SPACER2__
   Row 11: __PROTO_PROCESSING_ACTION_FIRST__
   Row 12: __PROTO_PROCESSING_API_LABEL__
   Row 13: __PROTO_PROCESSING_API_VALUE__
   Row 14: __PROTO_PROCESSING_REQ_LABEL__
   Row 15: __PROTO_PROCESSING_REQ_HEADER__
   Row 16: __PROTO_PROCESSING_REQ_DATA__
   Row 19: __PROTO_PROCESSING_SPACER_API__
   Row 20: __PROTO_PROCESSING_RESP_LABEL__
   Row 21: __PROTO_PROCESSING_RESP_DESC__
   Row 22: __PROTO_PROCESSING_RESP_MODE__
   Row 23: __PROTO_PROCESSING_RESP_HEADER__
   Row 24: __PROTO_PROCESSING_RESP_DATA__
   Row 29: __PROTO_PROCESSING_NOTE__
   Row 39: __PROTO_PROCESSING_END_SPACER1__
   Row 40: __PROTO_PROCESSING_END_SPACER2__
   Row 41: __PROTO_PROCESSING_SUB_ACTION__
   ```
4. **Repeat for `LAYOUT_PROTO_SHEET`** rows 95, 96, 97, 98, 103, 104, 107, 119, 127, 128
5. **Hide column BA** (right-click → Hide) for cleaner appearance
6. **Save `template_clean.xlsx`**

### Phase 2: Update Python Script

1. **Add marker scanning functions** to `generate_from_template.py` (see code above)
2. **Update `TemplateGenerator.__init__`** to use `use_markers=True` by default
3. **Keep hardcoded PROTO as fallback** for backward compatibility
4. **Add logging** to report whether markers were found or fallback was used
5. **Test thoroughly** – ensure output is identical to original when markers are present

### Phase 3: Testing & Validation

**Test Cases:**
- Template with markers → script detects and uses them
- Template without markers → script falls back to hardcoded values (same output)
- Template with markers, but rows moved → script still finds them correctly
- Template with rows inserted → markers move with their rows, no manual update needed

---

## Backward Compatibility

### Fallback Behavior

If no markers are found in the template:
1. Script logs a **warning** (not an error)
2. Falls back to hardcoded PROTO dictionaries
3. Continues execution normally
4. Output is identical to current behavior

This ensures:
- Existing templates without markers continue to work
- Gradual migration path (not all templates need markers immediately)
- No breaking changes when script is upgraded

### Migration Timeline

**Immediate (upon code deployment):**
- New code supports markers but uses hardcoded fallback
- All existing templates work without modification

**Within 1-2 weeks:**
- Add markers to `template_clean.xlsx` (one-time effort)
- Update any template variants used in production

**Long-term:**
- All new templates created with markers included
- Old templates without markers gradually fade out
- Eventually, fallback can be removed (after confidence period)

---

## Code Placement

**File:** `/sessions/jolly-wizardly-mendel/mnt/web-ui-spec-upgrade/web-ui-spec-unpacked-20260327/scripts/generate_from_template.py`

**Location in file:**
1. Import `logging` at top (if not already present)
2. Add marker scanning functions after helper functions (around line 100-150)
3. Update `TemplateGenerator.__init__` to call marker scanner (around line 180-200)
4. Update `_copy_proto_row` method to use `self.PROTO` instead of global `PROTO` (already uses `PROTO[proto_key]`)

**Changes required:**
- ~50 lines: new marker scanning functions
- ~10 lines: modified `__init__` method
- ~5 lines: logging imports
- **0 lines:** existing PROTO usage (works with both hardcoded and dynamic PROTO)

---

## Advantages Over Alternatives

| Approach | Pros | Cons |
|----------|------|------|
| **Markers (Proposed)** | Self-documenting, survives row moves, supports variants | Requires template update |
| Hardcoded (Current) | Simple, no template changes | Brittle, breaks easily |
| Config file | Flexible | Requires separate config sync, harder to maintain |
| Auto-detect patterns | Minimal template changes | Complex logic, fragile heuristics |
| Named ranges in Excel | Native Excel feature | Limited to Excel, harder to script |

---

## Example Workflow: Template Maintenance

### Scenario: Adding a new row to the template

**Current approach (hardcoded):**
1. Add row in Excel template
2. Update all PROTO row numbers manually
3. Risk of missing an update → script breaks
4. Users report issues → debug and fix

**With markers:**
1. Add row in Excel template
2. If inserting above existing markers: they automatically shift (Excel preserves values)
3. If adding new template section: add corresponding marker to column BA
4. No code changes needed
5. Script auto-adapts on load

---

## Future Enhancements

### Version 2 Features
- **Marker schema file**: JSON or YAML file documenting all expected markers
- **Validation**: check template has all required markers at startup
- **Multi-template support**: scan for template variant ID in cell and load appropriate PROTO set
- **Template diffing**: compare two templates to identify structural changes

### Integration with Template Designer
- Web UI to add/edit markers visually
- Template preview showing which rows are "active"
- Auto-generation of marker strings from row labels

---

## References

**Related files:**
- `/scripts/generate_from_template.py` – main script using PROTO
- `/assets/template_clean.xlsx` – template file (needs markers)
- `/scripts/config_schema.py` – config validation (may need marker schema added)

**Documentation:**
- openpyxl API: https://openpyxl.readthedocs.io/
- Excel column references: openpyxl.utils.column_index_from_string()

---

## Decision Record

**Date:** 2026-03-30
**Status:** Design (not yet implemented)
**Decision:** Implement marker-based row discovery using hidden column BA
**Rationale:** Balances simplicity, maintainability, and backward compatibility
**Next Step:** Phase 1 – add markers to template_clean.xlsx
