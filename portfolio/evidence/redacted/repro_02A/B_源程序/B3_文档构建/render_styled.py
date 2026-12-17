#!/usr/bin/env python3
# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把 Markdown 渲染为符合竞赛模板版式的 Word，并测量页数。

用途：给用户一份"已排好版式"的 docx，避免他自己转出来一百多页。
版式参数取自 02-论文格式规范与提交要求.md 与 04-竞赛论文模板.md：
  A4 / 上下左右 2.5cm / 正文宋体小四(12pt) / 单倍行距 / 首行缩进 2 字符
  标题黑体 / 代码段 Consolas 小五(9pt) 单倍行距 / 页脚居中阿拉伯数字页码
"""
import re
import subprocess
import sys
import os
import pypdf
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def set_style_font(style, latin, east_asia, size, bold=None):
    style.font.name = latin
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), east_asia)
    rfonts.set(qn('w:ascii'), latin)
    rfonts.set(qn('w:hAnsi'), latin)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r = OxmlElement('w:r')
    t = OxmlElement('w:t')
    t.text = '1'
    r.append(t)
    fld.append(r)
    run._r.addnext(fld)


def style_docx(path_in, path_out, code_pt=9, body_pt=12):
    doc = Document(path_in)

    # 页边距 + 页码
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        add_page_number_footer(section)

    by_name = {s.name: s for s in doc.styles}

    # 正文
    for name in ('Normal', 'Body Text', 'First Paragraph', 'Compact'):
        if name in by_name:
            st = by_name[name]
            set_style_font(st, 'Times New Roman', '宋体', body_pt)
            pf = st.paragraph_format
            pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            if name in ('Body Text', 'First Paragraph'):
                pf.first_line_indent = Pt(body_pt * 2)

    # 标题：黑体，层级递减
    head_sizes = {'Title': 18, 'Heading 1': 14, 'Heading 2': 12, 'Heading 3': 12, 'Heading 4': 12}
    for name, size in head_sizes.items():
        if name in by_name:
            st = by_name[name]
            st.font.color.rgb = RGBColor(0, 0, 0)
            set_style_font(st, 'Times New Roman', '黑体', size, bold=True)
            pf = st.paragraph_format
            pf.space_before = Pt(6 if name != 'Title' else 0)
            pf.space_after = Pt(3)
            pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
            pf.first_line_indent = Pt(0)

    # 代码：小五、Consolas、无缩进、无段间距
    for name in ('Source Code', 'HTML Preformatted', 'Preformatted Text'):
        if name in by_name:
            st = by_name[name]
            set_style_font(st, 'Consolas', '宋体', code_pt, bold=False)
            pf = st.paragraph_format
            pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.first_line_indent = Pt(0)
            pf.left_indent = Cm(0.4)

    # 直接改所有含 code 样式的段落（pandoc 有时不给段落套样式而给 run）
    for p in doc.paragraphs:
        if p.style is not None and 'Source Code' in p.style.name:
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)

    doc.save(path_out)


def count_pages(docx_path):
    outdir = os.path.dirname(docx_path)
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf',
                    docx_path, '--outdir', outdir], capture_output=True)
    pdf = docx_path[:-5] + '.pdf'
    return len(pypdf.PdfReader(pdf).pages)


if __name__ == '__main__':
    src_md, tag = sys.argv[1], sys.argv[2]
    code_pt = float(sys.argv[3]) if len(sys.argv) > 3 else 9
    tmpdir = '[WORKSPACE]/sandbox/tmp'
    os.makedirs(tmpdir, exist_ok=True)
    raw = f'{tmpdir}/_{tag}_raw.docx'
    sty = f'{tmpdir}/_{tag}_styled.docx'
    subprocess.run(['pandoc', src_md, '-o', raw], check=True)
    style_docx(raw, sty, code_pt=code_pt)
    n = count_pages(sty)
    print(f'{tag}: code={code_pt}pt  styled_pages={n}')
