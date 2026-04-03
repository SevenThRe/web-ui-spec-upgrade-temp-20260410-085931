#!/usr/bin/env python3
"""
API設計書 Excel ジェネレーター v2
===============================
1つのAPIエンドポイント単位で、日本のSIer標準フォーマットの
API設計書（Excel）を生成する。

v2 改善点:
  - 処理詳細: wrap_text=False でテキスト溢れ表示（原本準拠）
  - パラメーター: wrap_text=False, vertical=center（原本準拠）
  - 処理概要: Excel図形（DrawingML XML注入）で編集可能なフローチャート
  - APIシーケンス&DFD: 矢印コネクター追加（DrawingML）

シート構成:
  - 表紙
  - 処理概要          （テキスト＋Excelフローチャート図形）
  - APIシーケンス&DFD （シーケンステキスト＋矢印コネクター）
  - リクエストAPIパラメーター（階層インデント付き）
  - レスポンスAPIパラメーター（同上）
  - 処理詳細          （疑似コード＋SQL、テキスト溢れ表示）
  - 改定履歴

Usage:
    python generate_api_spec.py config.json [-t template.xlsx] [-o output.xlsx]
"""

import argparse
import json
import io
import os
import re
import sys
import shutil
import tempfile
import zipfile
from pathlib import Path
from copy import copy
from datetime import datetime
from xml.etree import ElementTree as ET

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
THIN_BORDER = Border(
    left=Side(style='thin'), right=Side(style='thin'),
    top=Side(style='thin'), bottom=Side(style='thin')
)

FONT_HEADER = Font(name='Kosugi', size=9, bold=True)
FONT_NORMAL = Font(name='Kosugi', size=9)
FONT_META   = Font(name='Kosugi', size=8)    # header rows 2-5 metadata only
FONT_TITLE  = Font(name='Kosugi', size=20)   # sheet title (row 1)

# ★ v2: wrap_text=False (原本準拠 - テキストはセルを溢れて表示)
ALIGN_VCL   = Alignment(vertical='center', horizontal='left', wrap_text=False)
ALIGN_VCC   = Alignment(vertical='center', horizontal='center', wrap_text=False)
ALIGN_VTL   = Alignment(vertical='top', horizontal='left', wrap_text=False)

# 処理詳細: indent column mapping
# depth 0 → col B(2), depth 1 → col C(3), ..., depth 6 → col H(8)
DETAIL_BASE_COL = 2
# Arrow offset for [data] assignments: param_col + ARROW_OFFSET → '←' column
ARROW_OFFSET = 6

# DrawingML namespaces
NSMAP_XDR = 'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'
NSMAP_A   = 'http://schemas.openxmlformats.org/drawingml/2006/main'
NSMAP_R   = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def copy_cell_style(src, tgt):
    """Copy cell style from src to tgt."""
    tgt.font = copy(src.font)
    tgt.border = copy(src.border)
    tgt.fill = copy(src.fill)
    tgt.number_format = src.number_format
    tgt.alignment = copy(src.alignment)


# ===================================================================
# DrawingML XML Generators
# ===================================================================
def _make_flowchart_xml(steps):
    """Generate DrawingML XML for a flowchart (処理概要図).

    Creates editable Excel shapes (rectangles + rounded rectangles + connectors).
    Returns XML string for a wsDr element.
    """
    # Build items: start + steps + end
    items = [('開始', 'roundRect', True)] + \
            [(s, 'rect', False) for s in steps] + \
            [('終了', 'roundRect', True)]

    n = len(items)
    shapes_xml = []
    shape_id = 2

    # Layout constants (EMU units: 1cm = 360000 EMU)
    box_w = 2700000     # ~7.5cm
    box_h = 350000      # ~1cm
    x_off = 600000      # left margin
    y_start = 2800000   # start Y (below header area)
    y_spacing = 550000  # spacing between boxes

    # Fill colors
    fill_terminal = '<a:solidFill><a:srgbClr val="C8E6C9"/></a:solidFill>'
    fill_process  = '<a:solidFill><a:srgbClr val="BBDEFB"/></a:solidFill>'

    for i, (text, geom, is_terminal) in enumerate(items):
        y = y_start + i * y_spacing
        fill = fill_terminal if is_terminal else fill_process

        shape_xml = f'''<xdr:oneCellAnchor>
  <xdr:from><xdr:col>1</xdr:col><xdr:colOff>100000</xdr:colOff><xdr:row>{12 + i * 3}</xdr:row><xdr:rowOff>20000</xdr:rowOff></xdr:from>
  <xdr:ext cx="{box_w}" cy="{box_h}"/>
  <xdr:sp macro="" textlink="">
    <xdr:nvSpPr>
      <xdr:cNvPr id="{shape_id}" name="Shape {shape_id}"/>
      <xdr:cNvSpPr/>
    </xdr:nvSpPr>
    <xdr:spPr>
      <a:xfrm><a:off x="{x_off}" y="{y}"/><a:ext cx="{box_w}" cy="{box_h}"/></a:xfrm>
      <a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>
      {fill}
      <a:ln w="9525"><a:solidFill><a:srgbClr val="555555"/></a:solidFill></a:ln>
    </xdr:spPr>
    <xdr:txBody>
      <a:bodyPr vertOverflow="clip" wrap="square" lIns="36000" tIns="36000" rIns="36000" bIns="36000" anchor="ctr"/>
      <a:lstStyle/>
      <a:p>
        <a:pPr algn="ctr"/>
        <a:r>
          <a:rPr lang="ja-JP" sz="900">
            <a:latin typeface="Kosugi"/>
            <a:ea typeface="Kosugi"/>
          </a:rPr>
          <a:t>{text}</a:t>
        </a:r>
      </a:p>
    </xdr:txBody>
  </xdr:sp>
  <xdr:clientData/>
</xdr:oneCellAnchor>'''
        shapes_xml.append(shape_xml)
        shape_id += 1

    # Add arrow connectors between boxes
    for i in range(n - 1):
        y1 = y_start + i * y_spacing + box_h
        y2 = y_start + (i + 1) * y_spacing
        cx = x_off + box_w // 2
        arrow_h = y2 - y1

        row_from = 12 + i * 3 + 2  # approximate row for bottom of box
        row_to = 12 + (i + 1) * 3  # approximate row for top of next box

        connector_xml = f'''<xdr:twoCellAnchor>
  <xdr:from><xdr:col>3</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{row_from}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>
  <xdr:to><xdr:col>3</xdr:col><xdr:colOff>10000</xdr:colOff><xdr:row>{row_to}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>
  <xdr:cxnSp macro="">
    <xdr:nvCxnSpPr>
      <xdr:cNvPr id="{shape_id}" name="Arrow {shape_id}"/>
      <xdr:cNvCxnSpPr/>
    </xdr:nvCxnSpPr>
    <xdr:spPr>
      <a:xfrm><a:off x="{cx}" y="{y1}"/><a:ext cx="0" cy="{arrow_h}"/></a:xfrm>
      <a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>
      <a:ln w="9525">
        <a:solidFill><a:srgbClr val="333333"/></a:solidFill>
        <a:tailEnd type="arrow"/>
      </a:ln>
    </xdr:spPr>
  </xdr:cxnSp>
  <xdr:clientData/>
</xdr:twoCellAnchor>'''
        shapes_xml.append(connector_xml)
        shape_id += 1

    xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<xdr:wsDr xmlns:xdr="{NSMAP_XDR}" xmlns:a="{NSMAP_A}">
{''.join(shapes_xml)}
</xdr:wsDr>'''
    return xml


def _make_sequence_arrows_xml(request_rows, response_rows):
    """Generate DrawingML XML for APIシーケンス&DFD arrow connectors.

    request_rows: list of row numbers where request arrows should be
    response_rows: list of row numbers where response arrows should be
    """
    shapes_xml = []
    shape_id = 2

    # Request arrow: → from col C to col D (client → backend)
    for row in request_rows:
        shapes_xml.append(f'''<xdr:twoCellAnchor>
  <xdr:from><xdr:col>3</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{row - 1}</xdr:row><xdr:rowOff>66675</xdr:rowOff></xdr:from>
  <xdr:to><xdr:col>3</xdr:col><xdr:colOff>277628</xdr:colOff><xdr:row>{row - 1}</xdr:row><xdr:rowOff>67652</xdr:rowOff></xdr:to>
  <xdr:cxnSp macro="">
    <xdr:nvCxnSpPr>
      <xdr:cNvPr id="{shape_id}" name="Arrow {shape_id}"/>
      <xdr:cNvCxnSpPr/>
    </xdr:nvCxnSpPr>
    <xdr:spPr>
      <a:xfrm flipV="1"><a:off x="3705225" y="{1647825 + (row - 10) * 162000}"/><a:ext cx="277628" cy="977"/></a:xfrm>
      <a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>
      <a:ln w="12700"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:tailEnd type="arrow"/></a:ln>
    </xdr:spPr>
    <xdr:style>
      <a:lnRef idx="1"><a:schemeClr val="accent1"/></a:lnRef>
      <a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef>
      <a:effectRef idx="0"><a:schemeClr val="accent1"/></a:effectRef>
      <a:fontRef idx="minor"><a:schemeClr val="tx1"/></a:fontRef>
    </xdr:style>
  </xdr:cxnSp>
  <xdr:clientData/>
</xdr:twoCellAnchor>''')
        shape_id += 1

    # Response arrow: ← from col D to col C (backend → client)
    for row in response_rows:
        shapes_xml.append(f'''<xdr:twoCellAnchor>
  <xdr:from><xdr:col>2</xdr:col><xdr:colOff>1638300</xdr:colOff><xdr:row>{row - 1}</xdr:row><xdr:rowOff>76200</xdr:rowOff></xdr:from>
  <xdr:to><xdr:col>3</xdr:col><xdr:colOff>267626</xdr:colOff><xdr:row>{row - 1}</xdr:row><xdr:rowOff>77177</xdr:rowOff></xdr:to>
  <xdr:cxnSp macro="">
    <xdr:nvCxnSpPr>
      <xdr:cNvPr id="{shape_id}" name="Arrow {shape_id}"/>
      <xdr:cNvCxnSpPr/>
    </xdr:nvCxnSpPr>
    <xdr:spPr>
      <a:xfrm flipV="1"><a:off x="3695700" y="{1647825 + (row - 10) * 162000}"/><a:ext cx="277151" cy="977"/></a:xfrm>
      <a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>
      <a:ln w="12700"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:headEnd type="arrow"/><a:tailEnd type="none"/></a:ln>
    </xdr:spPr>
    <xdr:style>
      <a:lnRef idx="1"><a:schemeClr val="accent1"/></a:lnRef>
      <a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef>
      <a:effectRef idx="0"><a:schemeClr val="accent1"/></a:effectRef>
      <a:fontRef idx="minor"><a:schemeClr val="tx1"/></a:fontRef>
    </xdr:style>
  </xdr:cxnSp>
  <xdr:clientData/>
</xdr:twoCellAnchor>''')
        shape_id += 1

    xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<xdr:wsDr xmlns:xdr="{NSMAP_XDR}" xmlns:a="{NSMAP_A}">
{''.join(shapes_xml)}
</xdr:wsDr>'''
    return xml


def inject_drawings_into_xlsx(xlsx_path, sheet_drawings):
    """Post-process xlsx to inject DrawingML drawings.

    sheet_drawings: dict of {sheet_name: drawing_xml_string}

    Rewrites the xlsx zip to add drawing XML files and wire them
    to the correct worksheet via relationships.
    """
    import html

    tmp_path = xlsx_path + '.tmp'

    with zipfile.ZipFile(xlsx_path, 'r') as zin:
        existing_files = zin.namelist()

        # Read workbook.xml to map sheet names → sheet file paths
        workbook_xml = zin.read('xl/workbook.xml').decode('utf-8')
        workbook_rels = zin.read('xl/_rels/workbook.xml.rels').decode('utf-8')

        # Parse: rId → target file (handle both possible attribute orders)
        rid_to_target = {}
        # Pattern 1: Target before Id
        for m in re.finditer(r'<Relationship[^>]*Target="([^"]+)"[^>]*Id="([^"]+)"', workbook_rels):
            target, rid = m.groups()
            target = target.lstrip('/')
            if not target.startswith('xl/'):
                target = 'xl/' + target
            rid_to_target[rid] = target
        # Pattern 2: Id before Target
        for m in re.finditer(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', workbook_rels):
            rid, target = m.groups()
            target = target.lstrip('/')
            if not target.startswith('xl/'):
                target = 'xl/' + target
            rid_to_target[rid] = target

        # Parse: sheet name → rId (handle XML-escaped names like &amp;)
        sheet_files = {}
        for m in re.finditer(r'<sheet\s[^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', workbook_xml):
            sname_escaped, rid = m.groups()
            sname = html.unescape(sname_escaped)
            if rid in rid_to_target:
                sheet_files[sname] = rid_to_target[rid]

        print(f'  [DrawingML] Sheet→File mapping: {sheet_files}')

        # Determine next drawing number
        existing_drawings = [f for f in existing_files if re.match(r'xl/drawings/drawing\d+\.xml', f)]
        next_num = len(existing_drawings) + 1

        # Collect all modifications
        new_files = {}          # path → content to add
        modified_files = {}     # path → modified content
        rels_to_create = {}     # rels path → content
        drawing_nums = []       # tracking drawing numbers added

        for sheet_name, drawing_xml in sheet_drawings.items():
            if sheet_name not in sheet_files:
                print(f'  [DrawingML] WARNING: Sheet "{sheet_name}" not found, skipping')
                continue

            sheet_file = sheet_files[sheet_name]
            drawing_file = f'xl/drawings/drawing{next_num}.xml'
            drawing_rel_id = f'rIdDraw{next_num}'

            # 1. Add drawing XML file
            new_files[drawing_file] = drawing_xml

            # 2. Modify sheet XML to add <drawing> element
            sheet_xml = zin.read(sheet_file).decode('utf-8')
            if '<drawing ' not in sheet_xml:
                sheet_xml = sheet_xml.replace(
                    '</worksheet>',
                    f'<drawing r:id="{drawing_rel_id}"/></worksheet>'
                )
                if 'xmlns:r=' not in sheet_xml:
                    sheet_xml = sheet_xml.replace(
                        '<worksheet',
                        f'<worksheet xmlns:r="{NSMAP_R}"',
                        1
                    )
            modified_files[sheet_file] = sheet_xml

            # 3. Create/update sheet .rels file
            sheet_dir = os.path.dirname(sheet_file)
            sheet_base = os.path.basename(sheet_file)
            rels_path = f'{sheet_dir}/_rels/{sheet_base}.rels'

            if rels_path in existing_files:
                rels_xml = zin.read(rels_path).decode('utf-8')
                rels_xml = rels_xml.replace(
                    '</Relationships>',
                    f'<Relationship Id="{drawing_rel_id}" '
                    f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" '
                    f'Target="../drawings/drawing{next_num}.xml"/>'
                    f'</Relationships>'
                )
            else:
                rels_xml = (
                    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    f'<Relationship Id="{drawing_rel_id}" '
                    f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" '
                    f'Target="../drawings/drawing{next_num}.xml"/>'
                    f'</Relationships>'
                )
            rels_to_create[rels_path] = rels_xml

            drawing_nums.append(next_num)
            next_num += 1

        # Write new zip
        with zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            written = set()

            for item in existing_files:
                if item in modified_files:
                    zout.writestr(item, modified_files[item])
                elif item in rels_to_create:
                    zout.writestr(item, rels_to_create[item])
                elif item == '[Content_Types].xml':
                    ct = zin.read(item).decode('utf-8')
                    for dnum in drawing_nums:
                        ct_entry = (f'<Override PartName="/xl/drawings/drawing{dnum}.xml" '
                                    f'ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>')
                        if ct_entry not in ct:
                            ct = ct.replace('</Types>', f'{ct_entry}</Types>')
                    zout.writestr(item, ct)
                else:
                    zout.writestr(item, zin.read(item))
                written.add(item)

            # Write new rels files (if not already existing in zip)
            for rp, rc in rels_to_create.items():
                if rp not in written:
                    zout.writestr(rp, rc)

            # Write new drawing files
            for dp, dc in new_files.items():
                zout.writestr(dp, dc)

    # Replace original with tmp
    shutil.move(tmp_path, xlsx_path)
    print(f'  ✓ DrawingML注入完了 ({len(sheet_drawings)}シート, {len(drawing_nums)}図面)')


# ===================================================================
# Generator Class
# ===================================================================
class ApiSpecGenerator:
    """API設計書を1エンドポイント単位で生成するジェネレーター。"""

    def __init__(self, config: dict, template_path: str):
        self.config = config
        self.wb = openpyxl.load_workbook(template_path)
        # Track arrow positions for post-processing
        self._seq_request_rows = []
        self._seq_response_rows = []

    # ------------------------------------------------------------------
    # 表紙
    # ------------------------------------------------------------------
    def fill_cover(self):
        ws = self.wb['表紙']
        cover = self.config.get('cover', {})
        company = cover.get('company', '')
        mapping = {
            'C4': company,
            'C5': cover.get('project', ''),
            'C6': cover.get('system', ''),
            'C7': cover.get('api_name', ''),
            'C8': cover.get('api_id', ''),
            # C9: 原版は空白。api_url が明示指定された場合のみ書き込む
            'C11': cover.get('create_date', ''),
            'C12': cover.get('author', ''),
            'C13': cover.get('update_date', datetime.now().strftime('%Y-%m-%d')),
            'C14': cover.get('update_author', cover.get('author', '')),
            # D16: コピーライト表示 = "©" + 会社名（テンプレートの固定値を上書き）
            'D16': f'©{company}' if company else '',
        }
        # C9 は api_url が明示的に指定された場合のみ
        api_url = cover.get('api_url')
        if api_url:
            mapping['C9'] = api_url
        for addr, val in mapping.items():
            ws[addr] = val

    # ------------------------------------------------------------------
    # リクエストAPIパラメーター / レスポンスAPIパラメーター
    # ------------------------------------------------------------------
    def fill_request_params(self):
        ws = self.wb['リクエストAPIパラメーター']
        api = self.config.get('api_info', {})

        # Row 8: method, url, description
        ws['A8'] = api.get('method', 'POST')
        ws['B8'] = api.get('url', '')
        ws['Q8'] = api.get('description', '')

        self._prepare_request_param_sheet(ws)
        params = self.config.get('request_params', [])
        self._write_request_param_table(ws, params, start_row=11)

    def fill_response_params(self):
        ws = self.wb['レスポンスAPIパラメーター']

        # Row 8: content type
        ws['A8'] = self.config.get('api_info', {}).get('content_type', 'application/json')

        params = self.config.get('response_params', [])
        self._write_response_param_table(ws, params, start_row=11)

    def _prepare_request_param_sheet(self, ws):
        """Reshape request sheet header closer to the SIer reference workbook."""
        merged_range = 'C10:J10'
        if merged_range in {str(rng) for rng in ws.merged_cells.ranges}:
            ws.unmerge_cells(merged_range)

        header_base = ws['C10']
        for cell_ref in ['D10', 'E10', 'F10', 'G10', 'H10', 'I10', 'J10']:
            copy_cell_style(header_base, ws[cell_ref])

        header_map = {
            'C10': 'パラメータ名/階層',
            'D10': '項目名',
            'E10': '項目説明',
            'F10': '記述例',
            'G10': '必須',
            'H10': 'データ型',
            'I10': 'データ長',
            'J10': '備考',
            'K10': None,
            'L10': None,
            'M10': None,
            'N10': None,
            'O10': None,
            'P10': None,
            'Q10': None,
        }
        for cell_ref, value in header_map.items():
            ws[cell_ref] = value
            if value is not None:
                ws[cell_ref].font = FONT_HEADER
                ws[cell_ref].alignment = ALIGN_VCC

    def _write_request_param_table(self, ws, params, start_row):
        """Write request parameter rows with the request-sheet column mapping."""
        row = start_row
        flat = self._flatten_params(params)

        for idx, p in enumerate(flat):
            depth = p.get('depth', 0)
            prefix = '　' * depth
            param_name = self._pick_param_value(
                p, 'name', 'param_name', 'field_name', 'api_name', 'item_name'
            )
            display_name = self._pick_param_value(
                p, 'display_name', 'jp_name', 'label', 'item_label'
            )
            if not display_name:
                description = p.get('description', '')
                display_name = description if description else param_name
            if not param_name:
                param_name = display_name

            # No
            ws[f'B{row}'] = idx + 1
            ws[f'B{row}'].font = FONT_NORMAL
            ws[f'B{row}'].alignment = ALIGN_VCC

            ws[f'C{row}'] = prefix + (display_name or '')
            ws[f'C{row}'].font = FONT_NORMAL
            ws[f'C{row}'].alignment = ALIGN_VCL

            ws[f'D{row}'] = param_name or ''
            ws[f'D{row}'].font = FONT_NORMAL
            ws[f'D{row}'].alignment = ALIGN_VCL

            desc = p.get('description', '')
            if desc:
                ws[f'E{row}'] = desc
                ws[f'E{row}'].font = FONT_NORMAL
                ws[f'E{row}'].alignment = ALIGN_VCL

            example = p.get('example', '')
            if example:
                ws[f'F{row}'] = example
                ws[f'F{row}'].font = FONT_NORMAL
                ws[f'F{row}'].alignment = ALIGN_VCL

            ws[f'G{row}'] = p.get('required', '')
            ws[f'G{row}'].font = FONT_NORMAL
            ws[f'G{row}'].alignment = ALIGN_VCC

            ws[f'H{row}'] = p.get('data_type', '')
            ws[f'H{row}'].font = FONT_NORMAL
            ws[f'H{row}'].alignment = ALIGN_VCL

            ws[f'I{row}'] = p.get('data_length', '-')
            ws[f'I{row}'].font = FONT_NORMAL
            ws[f'I{row}'].alignment = ALIGN_VCC

            note = p.get('note', '')
            if note:
                ws[f'J{row}'] = note
                ws[f'J{row}'].font = FONT_NORMAL
                ws[f'J{row}'].alignment = ALIGN_VCL

            # Response code (for response sheet only)
            rc = p.get('response_code', '')
            if rc:
                ws[f'B{row}'] = rc

            row += 1

        print(f'  ✓ パラメーター: {len(flat)}行書き込み')

    def _write_response_param_table(self, ws, params, start_row):
        """Write response parameter rows with hierarchical indentation."""
        row = start_row
        flat = self._flatten_params(params)

        for idx, p in enumerate(flat):
            depth = p.get('depth', 0)
            name_col = get_column_letter(3 + depth)  # C=0, D=1, E=2, ...

            ws[f'B{row}'] = p.get('response_code', idx + 1)
            ws[f'B{row}'].font = FONT_NORMAL
            ws[f'B{row}'].alignment = ALIGN_VCC

            ws[f'{name_col}{row}'] = self._pick_param_value(
                p, 'name', 'param_name', 'field_name', 'item_name'
            )
            ws[f'{name_col}{row}'].font = FONT_NORMAL
            ws[f'{name_col}{row}'].alignment = ALIGN_VCL

            item_name = self._pick_param_value(
                p, 'item_name', 'display_name', 'jp_name', 'label'
            )
            prefix = '　' * depth
            ws[f'K{row}'] = prefix + (item_name or '')
            ws[f'K{row}'].font = FONT_NORMAL
            ws[f'K{row}'].alignment = ALIGN_VCL

            desc = p.get('description', '')
            if desc:
                ws[f'L{row}'] = desc
                ws[f'L{row}'].font = FONT_NORMAL
                ws[f'L{row}'].alignment = ALIGN_VCL

            example = p.get('example', '')
            if example:
                ws[f'M{row}'] = example
                ws[f'M{row}'].font = FONT_NORMAL
                ws[f'M{row}'].alignment = ALIGN_VCL

            ws[f'N{row}'] = p.get('required', '')
            ws[f'N{row}'].font = FONT_NORMAL
            ws[f'N{row}'].alignment = ALIGN_VCC

            ws[f'O{row}'] = p.get('data_type', '')
            ws[f'O{row}'].font = FONT_NORMAL
            ws[f'O{row}'].alignment = ALIGN_VCL

            ws[f'P{row}'] = p.get('data_length', '-')
            ws[f'P{row}'].font = FONT_NORMAL
            ws[f'P{row}'].alignment = ALIGN_VCC

            note = p.get('note', '')
            if note:
                ws[f'Q{row}'] = note
                ws[f'Q{row}'].font = FONT_NORMAL
                ws[f'Q{row}'].alignment = ALIGN_VCL

            row += 1

        print(f'  ✓ パラメーター: {len(flat)}行書き込み')

    def _pick_param_value(self, param, *keys):
        for key in keys:
            value = param.get(key)
            if value not in (None, ''):
                return value
        return ''

    def _flatten_params(self, params, depth=0):
        """Flatten hierarchical param tree into list with depth info."""
        result = []
        for p in params:
            flat = dict(p)
            explicit_depth = flat.pop('depth', None)
            flat['depth'] = explicit_depth if explicit_depth is not None else depth
            children = flat.pop('children', [])
            result.append(flat)
            if children:
                result.extend(self._flatten_params(children, flat['depth'] + 1))
        return result

    # ------------------------------------------------------------------
    # 処理概要 (text + flowchart via DrawingML)
    # ------------------------------------------------------------------
    def fill_overview(self):
        ws = self.wb['処理概要']
        overview = self.config.get('overview', {})

        # Row 7: 機能概要 text (merged cell A7:K49 in template)
        ws['A7'] = overview.get('summary', '')
        ws['A7'].font = FONT_NORMAL
        ws['A7'].alignment = ALIGN_VTL

        # Flowchart will be injected as DrawingML in post-processing
        steps = overview.get('flow_steps', [])
        if steps:
            self._overview_steps = steps
            print(f'  ✓ 処理概要: {len(steps)}ステップ (DrawingML図形で生成予定)')
        else:
            self._overview_steps = []

    # ------------------------------------------------------------------
    # APIシーケンス&DFD
    # ------------------------------------------------------------------
    def fill_sequence(self):
        ws = self.wb['APIシーケンス&DFD']
        seq = self._build_sequence_config()

        # Row 9: Component name
        ws['A9'] = seq.get('client_component', '')
        ws['A9'].font = FONT_NORMAL
        ws['A9'].alignment = ALIGN_VCL

        row = 10
        title = seq.get('api_title', '')
        if title:
            ws[f'C{row}'] = title
            ws[f'C{row}'].font = FONT_NORMAL
            ws[f'C{row}'].alignment = ALIGN_VCL
            row += 1

        steps = seq.get('steps', [])
        for step in steps:
            step_type = step.get('type', 'backend')

            if step_type == 'request':
                # Client → Server communication
                self._seq_request_rows.append(row)  # Track for arrow injection
                step_no = step.get('step_no')
                if step_no not in (None, ''):
                    ws[f'A{row}'] = step_no
                    ws[f'A{row}'].font = FONT_NORMAL
                    ws[f'A{row}'].alignment = ALIGN_VCC
                ws[f'B{row}'] = step.get('trigger', '')
                ws[f'B{row}'].font = FONT_NORMAL
                ws[f'B{row}'].alignment = ALIGN_VCL
                ws[f'C{row}'] = step.get('communication', step.get('url', ''))
                ws[f'C{row}'].font = FONT_NORMAL
                ws[f'C{row}'].alignment = ALIGN_VCL
                description = step.get('description', '')
                if description:
                    ws[f'E{row}'] = description
                    ws[f'E{row}'].font = FONT_NORMAL
                    ws[f'E{row}'].alignment = ALIGN_VCL

                db_accesses = step.get('db_accesses', [])
                if db_accesses:
                    first_access = db_accesses[0]
                    ws[f'G{row}'] = first_access.get('op', '')
                    ws[f'G{row}'].font = FONT_NORMAL
                    ws[f'G{row}'].alignment = ALIGN_VCL
                    ws[f'H{row}'] = first_access.get('table', '')
                    ws[f'H{row}'].font = FONT_NORMAL
                    ws[f'H{row}'].alignment = ALIGN_VCL

                params = step.get('params', [])
                details = step.get('details', [])
                extra_rows = max(len(params), len(details), max(len(db_accesses) - 1, 0))
                for extra_idx in range(extra_rows):
                    row += 1
                    if extra_idx < len(params):
                        ws[f'C{row}'] = f'・{params[extra_idx]}'
                        ws[f'C{row}'].font = FONT_NORMAL
                        ws[f'C{row}'].alignment = ALIGN_VCL
                    if extra_idx < len(details):
                        ws[f'E{row}'] = f'　{details[extra_idx]}'
                        ws[f'E{row}'].font = FONT_NORMAL
                        ws[f'E{row}'].alignment = ALIGN_VCL
                    db_idx = extra_idx + 1
                    if db_idx < len(db_accesses):
                        ws[f'G{row}'] = db_accesses[db_idx].get('op', '')
                        ws[f'G{row}'].font = FONT_NORMAL
                        ws[f'G{row}'].alignment = ALIGN_VCL
                        ws[f'H{row}'] = db_accesses[db_idx].get('table', '')
                        ws[f'H{row}'].font = FONT_NORMAL
                        ws[f'H{row}'].alignment = ALIGN_VCL
                row += 1

            elif step_type == 'backend':
                step_no = step.get('step_no')
                if step_no not in (None, ''):
                    ws[f'A{row}'] = step_no
                    ws[f'A{row}'].font = FONT_NORMAL
                    ws[f'A{row}'].alignment = ALIGN_VCC
                ws[f'E{row}'] = step.get('description', '')
                ws[f'E{row}'].font = FONT_NORMAL
                ws[f'E{row}'].alignment = ALIGN_VCL
                # DB access
                db_op = step.get('db_op', '')
                db_table = step.get('db_table', '')
                if db_op:
                    ws[f'G{row}'] = db_op
                    ws[f'G{row}'].font = FONT_NORMAL
                    ws[f'G{row}'].alignment = ALIGN_VCL
                if db_table:
                    ws[f'H{row}'] = db_table
                    ws[f'H{row}'].font = FONT_NORMAL
                    ws[f'H{row}'].alignment = ALIGN_VCL
                # Sub-details
                for detail in step.get('details', []):
                    row += 1
                    ws[f'E{row}'] = f'　{detail}'
                    ws[f'E{row}'].font = FONT_NORMAL
                    ws[f'E{row}'].alignment = ALIGN_VCL
                row += 1

            elif step_type == 'response':
                self._seq_response_rows.append(row)  # Track for arrow injection
                step_no = step.get('step_no')
                if step_no not in (None, ''):
                    ws[f'A{row}'] = step_no
                    ws[f'A{row}'].font = FONT_NORMAL
                    ws[f'A{row}'].alignment = ALIGN_VCC
                trigger = step.get('trigger', '')
                if trigger:
                    ws[f'B{row}'] = trigger
                    ws[f'B{row}'].font = FONT_NORMAL
                    ws[f'B{row}'].alignment = ALIGN_VCL
                ws[f'C{row}'] = step.get('status', 'HTTPステータスコード:200')
                ws[f'C{row}'].font = FONT_NORMAL
                ws[f'C{row}'].alignment = ALIGN_VCL
                ws[f'E{row}'] = step.get('description', '　レスポンス返却')
                ws[f'E{row}'].font = FONT_NORMAL
                ws[f'E{row}'].alignment = ALIGN_VCL
                for param in step.get('params', []):
                    row += 1
                    ws[f'C{row}'] = f'・{param}'
                    ws[f'C{row}'].font = FONT_NORMAL
                    ws[f'C{row}'].alignment = ALIGN_VCL
                row += 1

        print(f'  ✓ APIシーケンス&DFD: {len(steps)}ステップ, {row - 10}行')

    def _build_sequence_config(self):
        seq = dict(self.config.get('sequence', {}) or {})
        if seq.get('steps'):
            seq.setdefault('client_component', self._infer_client_component())
            seq.setdefault('api_title', self._infer_sequence_title())
            return seq

        seq['client_component'] = seq.get('client_component') or self._infer_client_component()
        seq['api_title'] = seq.get('api_title') or self._infer_sequence_title()
        seq['steps'] = self._build_default_sequence_steps(seq)
        return seq

    def _infer_client_component(self):
        seq = self.config.get('sequence', {}) or {}
        if seq.get('client_component'):
            return seq['client_component']

        for candidate in (
            self.config.get('screen', {}).get('name') if self.config.get('screen') else '',
            self.config.get('cover', {}).get('screen_name') if self.config.get('cover') else '',
            self.config.get('api_info', {}).get('client_component') if self.config.get('api_info') else '',
        ):
            if candidate:
                return candidate

        description = self.config.get('api_info', {}).get('description', '')
        m = re.search(r'([^\s、。]+画面)', description)
        if m:
            return m.group(1)
        return self.config.get('cover', {}).get('api_name', '')

    def _infer_sequence_title(self):
        seq = self.config.get('sequence', {}) or {}
        if seq.get('api_title'):
            return seq['api_title']

        api_name = self.config.get('cover', {}).get('api_name', '')
        if api_name:
            return f'{api_name}API'
        description = self.config.get('api_info', {}).get('description', '')
        if description:
            return f'{description}API'
        return 'API処理'

    def _build_default_sequence_steps(self, seq):
        api = self.config.get('api_info', {})
        url = api.get('url', '')
        response_code = seq.get('response_code', 200)
        request_params = [
            self._pick_param_value(p, 'name', 'param_name', 'field_name', 'item_name')
            for p in self._flatten_params(self.config.get('request_params', []))
            if p.get('depth', 0) == 0
        ]
        response_params = [
            self._pick_param_value(p, 'name', 'param_name', 'field_name', 'item_name')
            for p in self._flatten_params(self.config.get('response_params', []))
            if p.get('depth', 0) == 0
        ]
        backend_desc = (
            seq.get('backend_summary')
            or api.get('description')
            or self.config.get('overview', {}).get('summary', '')
        )
        return [
            {
                'type': 'request',
                'step_no': 1,
                'trigger': seq.get('request_trigger', self._infer_request_trigger(url, backend_desc)),
                'communication': seq.get('request_communication', self._infer_request_operation(url)),
                'description': backend_desc,
                'params': request_params,
                'details': seq.get('request_details', []),
                'db_accesses': seq.get('db_accesses', []),
            },
            {
                'type': 'response',
                'trigger': seq.get('response_trigger', self._infer_response_trigger(url)),
                'status': seq.get('response_status', f'httpレスポンス:{response_code}'),
                'description': seq.get('response_description', 'レスポンス返却'),
                'params': response_params,
            },
        ]

    def _infer_request_operation(self, url):
        parts = [part for part in url.strip('/').split('/') if part]
        if not parts:
            return 'request'
        if len(parts) >= 2:
            return '/'.join(parts[-2:])
        return parts[-1]

    def _infer_request_trigger(self, url, description=''):
        key = f'{url} {description}'.lower()
        if 'delete' in key or '削除' in description:
            return '削除実行'
        if 'import' in key or '取込' in description:
            return '取込実行'
        if 'show' in key or 'initial' in key or '初期' in description:
            return '初期表示'
        if 'search' in key or 'list' in key or '一覧' in description:
            return '一覧取得'
        if 'save' in key or 'update' in key or '登録' in description or '更新' in description:
            return '登録・更新'
        return 'API呼出'

    def _infer_response_trigger(self, url):
        key = url.lower()
        if 'delete' in key:
            return '一覧再表示'
        if 'show' in key:
            return '画面表示'
        if 'import' in key:
            return '取込結果反映'
        return '処理結果反映'

    # ------------------------------------------------------------------
    # 処理詳細 (★ v2: wrap_text=False でテキスト溢れ表示)
    # ------------------------------------------------------------------
    def fill_processing_detail(self):
        ws = self.wb['処理詳細']
        detail = self.config.get('processing_detail', {})
        steps = detail.get('steps', [])

        if not steps:
            print('  - 処理詳細: データなし（スキップ）')
            return

        row = 9  # Start after header
        row = self._write_detail_steps(ws, steps, row, depth=0, parent_num='')
        print(f'  ✓ 処理詳細: {row - 9}行生成')

    def _write_detail_steps(self, ws, steps, row, depth, parent_num):
        """Recursively write processing detail steps.

        ★ v2: wrap_text=False — テキストはセルの右端を超えて表示される
              （原本と同じ振る舞い）
        """
        for idx, step in enumerate(steps):
            num = step.get('number', '')
            if not num:
                num = f'{parent_num}{idx + 1}' if not parent_num else f'{parent_num}-{idx + 1}'

            title = step.get('title', '')
            num_col = get_column_letter(DETAIL_BASE_COL + depth)          # number column
            content_col = get_column_letter(DETAIL_BASE_COL + depth + 1)  # title column

            # Write step number and title
            ws[f'{num_col}{row}'] = num
            ws[f'{num_col}{row}'].font = FONT_NORMAL
            ws[f'{content_col}{row}'] = title
            ws[f'{content_col}{row}'].font = FONT_NORMAL
            # ★ No wrap_text, no alignment set → text overflows naturally
            row += 1

            # blank line after title
            row += 1

            # Write content items
            content = step.get('content', [])
            row = self._write_content_items(ws, content, row, depth + 1)

            # Recurse children
            children = step.get('children', [])
            if children:
                row = self._write_detail_steps(ws, children, row, depth + 1, num)

            row += 1  # blank line between steps

        return row

    def _write_content_items(self, ws, items, row, depth):
        """Write content items with text overflow (wrap_text=False)."""
        base_col_num = DETAIL_BASE_COL + depth + 1  # content starts one deeper

        for item in items:
            if isinstance(item, str):
                col = get_column_letter(base_col_num)
                ws[f'{col}{row}'] = item
                ws[f'{col}{row}'].font = FONT_NORMAL
                # ★ No wrap_text set → text overflows
                row += 1

            elif isinstance(item, dict):
                item_type = item.get('type', 'text')

                if item_type == 'sub':
                    col = get_column_letter(base_col_num)
                    ws[f'{col}{row}'] = f"◎{item.get('text', '')}"
                    ws[f'{col}{row}'].font = FONT_NORMAL
                    row += 1

                elif item_type == 'call':
                    col = get_column_letter(base_col_num)
                    ws[f'{col}{row}'] = item.get('method', '')
                    ws[f'{col}{row}'].font = FONT_NORMAL
                    row += 1
                    param_col = get_column_letter(base_col_num + 1)
                    for p in item.get('params', []):
                        ws[f'{param_col}{row}'] = f'・{p}'
                        ws[f'{param_col}{row}'].font = FONT_NORMAL
                        row += 1

                elif item_type == 'sql':
                    col = get_column_letter(base_col_num)
                    ws[f'{col}{row}'] = '[取得SQL]'
                    ws[f'{col}{row}'].font = FONT_NORMAL
                    row += 1
                    sql_col = get_column_letter(base_col_num + 1)
                    for line in item.get('lines', []):
                        ws[f'{sql_col}{row}'] = line
                        ws[f'{sql_col}{row}'].font = FONT_NORMAL
                        row += 1
                    row += 1  # blank after SQL

                elif item_type == 'branch':
                    arrow_col = get_column_letter(base_col_num)
                    text_col = get_column_letter(base_col_num + 1)
                    cond = item.get('condition', '')
                    action = item.get('action', '')
                    ws[f'{arrow_col}{row}'] = '⇒'
                    ws[f'{arrow_col}{row}'].font = FONT_NORMAL
                    branch_text = f'{cond}、{action}' if cond and action else (cond or action)
                    ws[f'{text_col}{row}'] = branch_text
                    ws[f'{text_col}{row}'].font = FONT_NORMAL
                    # ★ No wrap_text → text overflows across cells
                    row += 1
                    # Nested content under branch
                    branch_content = item.get('content', [])
                    if branch_content:
                        row = self._write_content_items(ws, branch_content, row, depth + 1)

                elif item_type == 'data':
                    col = get_column_letter(base_col_num)
                    ws[f'{col}{row}'] = '[data]'
                    ws[f'{col}{row}'].font = FONT_NORMAL
                    row += 1
                    row = self._write_assignments(ws, item.get('assignments', []),
                                                  row, base_col_num + 1)

                elif item_type == 'text':
                    col = get_column_letter(base_col_num)
                    ws[f'{col}{row}'] = item.get('text', '')
                    ws[f'{col}{row}'].font = FONT_NORMAL
                    row += 1

        return row

    def _write_assignments(self, ws, assignments, row, param_col_num):
        """Write [data] block assignments: param ← source."""
        for a in assignments:
            param = a.get('param', '')
            source = a.get('source', '')

            pcol = get_column_letter(param_col_num)
            arrow_col = get_column_letter(param_col_num + ARROW_OFFSET)
            val_col = get_column_letter(param_col_num + ARROW_OFFSET + 1)

            ws[f'{pcol}{row}'] = param
            ws[f'{pcol}{row}'].font = FONT_NORMAL
            if source:
                ws[f'{arrow_col}{row}'] = '←'
                ws[f'{arrow_col}{row}'].font = FONT_NORMAL
                ws[f'{arrow_col}{row}'].alignment = ALIGN_VCC
                ws[f'{val_col}{row}'] = source
                ws[f'{val_col}{row}'].font = FONT_NORMAL
            row += 1

            # Nested children (deeper params)
            children = a.get('children', [])
            if children:
                row = self._write_assignments(ws, children, row, param_col_num + 1)

        return row

    # ------------------------------------------------------------------
    # 改定履歴
    # ------------------------------------------------------------------
    def fill_revision_history(self):
        ws = self.wb['改定履歴']
        cover = self.config.get('cover', {})
        ws['D8'] = cover.get('create_date', '')
        ws['E8'] = '新規作成'
        ws['K8'] = cover.get('author', '')

    # ------------------------------------------------------------------
    # Generate
    # ------------------------------------------------------------------
    def generate(self, output_path: str):
        """Run all generators and save."""
        print('=== API設計書 生成開始 (v2) ===')

        self.fill_cover()
        print('  ✓ 表紙')

        self.fill_request_params()
        self.fill_response_params()
        self.fill_overview()
        self.fill_sequence()
        self.fill_processing_detail()
        self.fill_revision_history()
        print('  ✓ 改定履歴')

        # Save workbook first
        self.wb.save(output_path)
        print(f'  ✓ ワークブック保存: {output_path}')

        # Post-process: inject DrawingML shapes
        drawings_to_inject = {}

        # 処理概要 flowchart
        if hasattr(self, '_overview_steps') and self._overview_steps:
            drawings_to_inject['処理概要'] = _make_flowchart_xml(self._overview_steps)

        # APIシーケンス&DFD arrows
        if self._seq_request_rows or self._seq_response_rows:
            drawings_to_inject['APIシーケンス&DFD'] = _make_sequence_arrows_xml(
                self._seq_request_rows, self._seq_response_rows)

        if drawings_to_inject:
            inject_drawings_into_xlsx(output_path, drawings_to_inject)

        print(f'\n✓ 完了: {output_path}')


# ===================================================================
# CLI
# ===================================================================
def merge_project_config(config, project_config):
    """Merge project-level config into endpoint config.

    Project config provides defaults for:
      - cover.company ← project_config.company.name
      - cover.project ← project_config.project.name
      - cover.system  ← project_config.project.system_name
      - cover.author  ← project_config.author.name
      - cover.create_date ← today (if not set)
      - cover.update_date ← today (if not set)
      - cover.update_author ← cover.author (if not set)

    Endpoint config values always take precedence over project defaults.
    """
    if not project_config:
        return config

    cover = config.setdefault('cover', {})

    # Company
    company = project_config.get('company', {})
    if not cover.get('company') and company.get('name'):
        cover['company'] = company['name']

    # Project
    project = project_config.get('project', {})
    if not cover.get('project') and project.get('name'):
        cover['project'] = project['name']
    if not cover.get('system') and project.get('system_name'):
        cover['system'] = project['system_name']

    # Author
    author = project_config.get('author', {})
    default_author = author.get('name') or 'isi'
    if not cover.get('author'):
        cover['author'] = default_author

    # Dates: auto-fill today if not specified
    today = datetime.now().strftime('%Y-%m-%d')
    if not cover.get('create_date'):
        cover['create_date'] = today
    if not cover.get('update_date'):
        cover['update_date'] = today
    if not cover.get('update_author'):
        cover['update_author'] = cover.get('author', default_author)

    return config


def main():
    parser = argparse.ArgumentParser(description='API設計書ジェネレーター v2')
    parser.add_argument('config', help='Config JSON path')
    parser.add_argument('-p', '--project-config', default=None,
                        help='Project config JSON path (shared metadata)')
    parser.add_argument('-t', '--template', default=None,
                        help='Template xlsx path')
    parser.add_argument('-o', '--output', default=None,
                        help='Output xlsx path')
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding='utf-8'))

    # Load and merge project config
    project_config = None
    pc_path = args.project_config
    if not pc_path:
        # Auto-detect project_config.json in configs/ directory
        auto_path = Path(__file__).parent.parent / 'configs' / 'project_config.json'
        if auto_path.exists():
            pc_path = str(auto_path)

    if pc_path:
        project_config = json.loads(Path(pc_path).read_text(encoding='utf-8'))
        config = merge_project_config(config, project_config)
        print(f'  ✓ プロジェクト設定読み込み: {pc_path}')

    # Resolve template path
    template = args.template
    if not template:
        if project_config and project_config.get('template_paths', {}).get('api_spec'):
            template = str(Path(__file__).parent.parent / project_config['template_paths']['api_spec'])
        else:
            template = str(Path(__file__).parent.parent / 'assets' / 'api_template_clean.xlsx')

    output = args.output or 'api_spec_output.xlsx'

    gen = ApiSpecGenerator(config, template)
    gen.generate(output)


if __name__ == '__main__':
    main()
