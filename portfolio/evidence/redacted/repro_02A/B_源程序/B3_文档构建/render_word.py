#!/usr/bin/env python3
# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把竞赛论文 Markdown 渲染为符合模板版式的 Word（docx）。

版式依据 02-论文格式规范与提交要求.md 与 04-竞赛论文模板.md：
  A4 / 页边距 2.5cm / 正文宋体小四(12pt) 单倍行距 / 标题黑体
  代码 8pt Consolas 固定行距 9pt（自动折行，不裁切）
  表格 9pt、零段距、窄单元格边距（附录大表否则要占十余页）
  页脚居中阿拉伯数字页码，自第 1 页起连编

用法：python sandbox/render_word.py <in.md> <out.docx>
"""
import subprocess
import sys
import os

import pypdf
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

CODE_PT = 8
CODE_LINE_PT = 9.5
TABLE_PT = 9
BODY_PT = 12


def _set_font(style, latin, east_asia, size, bold=None):
    style.font.name = latin
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts')
        rpr.append(rf)
    for k in ('w:ascii', 'w:hAnsi'):
        rf.set(qn(k), latin)
    rf.set(qn('w:eastAsia'), east_asia)


def _page_number_footer(section):
    p = section.footer.paragraphs[0] if section.footer.paragraphs else section.footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r = OxmlElement('w:r')
    t = OxmlElement('w:t')
    t.text = '1'
    r.append(t)
    fld.append(r)
    p._p.append(fld)


def style_docx(path_in, path_out):
    doc = Document(path_in)
    by_name = {s.name: s for s in doc.styles}

    for sec in doc.sections:
        # 纸张尺寸：pandoc 默认输出 Letter(612×792pt)，必须显式改为 A4(595×842pt)
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = sec.bottom_margin = Cm(2.5)
        sec.left_margin = sec.right_margin = Cm(2.5)
        _page_number_footer(sec)

    for name in ('Normal', 'Body Text', 'First Paragraph', 'Compact'):
        if name in by_name:
            st = by_name[name]
            _set_font(st, 'Times New Roman', '宋体', BODY_PT)
            pf = st.paragraph_format
            pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            if name in ('Body Text', 'First Paragraph'):
                pf.first_line_indent = Pt(BODY_PT * 2)

    for name, size in {'Title': 18, 'Heading 1': 14, 'Heading 2': 12,
                       'Heading 3': 12, 'Heading 4': 12}.items():
        if name in by_name:
            st = by_name[name]
            st.font.color.rgb = RGBColor(0, 0, 0)
            _set_font(st, 'Times New Roman', '黑体', size, bold=True)
            pf = st.paragraph_format
            pf.space_before = Pt(6 if name != 'Title' else 0)
            pf.space_after = Pt(3)
            pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
            pf.first_line_indent = Pt(0)

    # 代码段：允许自动折行（pandoc 默认 wordWrap=off 会让长行溢出页面被裁切）
    if 'Source Code' in by_name:
        st = by_name['Source Code']
        _set_font(st, 'Consolas', '宋体', CODE_PT, bold=False)
        pPr = st.element.find(qn('w:pPr'))
        if pPr is not None:
            ww = pPr.find(qn('w:wordWrap'))
            if ww is not None:
                ww.set(qn('w:val'), 'on')

    for p in doc.paragraphs:
        if p.style is not None and p.style.name == 'Source Code':
            pf = p.paragraph_format
            pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            pf.line_spacing = Pt(CODE_LINE_PT)
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.first_line_indent = Pt(0)
            for r in p.runs:
                r.font.size = Pt(CODE_PT)
                r.font.name = 'Consolas'

    # 表格紧凑化：附录 A 三张长表若不压，单表可占 5 页
    for tbl in doc.tables:
        tblPr = tbl._tbl.tblPr
        if tblPr.find(qn('w:tblCellMar')) is None:
            mar = OxmlElement('w:tblCellMar')
            for side, w in (('top', 0), ('left', 40), ('bottom', 0), ('right', 40)):
                e = OxmlElement(f'w:{side}')
                e.set(qn('w:w'), str(w))
                e.set(qn('w:type'), 'dxa')
                mar.append(e)
            tblPr.append(mar)
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    pf = p.paragraph_format
                    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
                    pf.space_before = Pt(0)
                    pf.space_after = Pt(0)
                    pf.first_line_indent = Pt(0)
                    for r in p.runs:
                        r.font.size = Pt(TABLE_PT)

    doc.save(path_out)


def count_pages(docx_path):
    outdir = os.path.dirname(docx_path) or '.'
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf',
                    docx_path, '--outdir', outdir], capture_output=True)
    pdf = docx_path[:-5] + '.pdf'
    return pdf, len(pypdf.PdfReader(pdf).pages)


if __name__ == '__main__':
    md, out_docx = sys.argv[1], sys.argv[2]
    raw = '[WORKSPACE]/sandbox/tmp/_raw.docx'
    os.makedirs('[WORKSPACE]/sandbox/tmp', exist_ok=True)
    subprocess.run(['pandoc', md, '-o', raw], check=True)
    style_docx(raw, out_docx)
    pdf, n = count_pages(out_docx)
    print(f'{out_docx}: {n} 页')
