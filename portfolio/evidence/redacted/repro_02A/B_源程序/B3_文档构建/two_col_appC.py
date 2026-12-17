#!/usr/bin/env python3
# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把附录 C 及其源码块设为双栏，正文与附录 A/B 保持单栏；代码用 8pt/固定 9pt 行距。

docx 分节规则：
  - body 末尾的 sectPr 管辖"最后一节"（即从上一个分节符之后到文末）；
  - 段落 pPr 里的 sectPr 管辖"到该段落结束为止的那一节"。
因此：末节 sectPr 设 cols=2；在"附录 C"标题前那个段落里插入一个 cols=1 的 sectPr 收口。
"""
import copy
import subprocess
import sys

import pypdf
from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


def set_cols(sectPr, n, space_cm=0.4):
    cols = sectPr.find(qn('w:cols'))
    if cols is None:
        cols = OxmlElement('w:cols')
        sectPr.append(cols)
    cols.set(qn('w:num'), str(n))
    cols.set(qn('w:space'), str(int(space_cm * 567)))
    for attr in ('w:equalWidth',):
        cols.set(qn(attr), '1')


def two_col_code(path, code_pt=8, line_pt=9):
    d = Document(path)
    body = d.element.body
    final_sectPr = body.find(qn('w:sectPr'))
    assert final_sectPr is not None, '无 body 级 sectPr'

    # 1) 找 "附录 C" 标题段落
    head = None
    for p in d.paragraphs:
        if p.text.strip().startswith('附录 C'):
            head = p
            break
    assert head is not None, '附录 C 未找到'

    # 2) 在它前一个段落里插入 cols=1 的 sectPr（收口前一节）
    prev = head._p.getprevious()
    while prev is not None and prev.tag != qn('w:p'):
        prev = prev.getprevious()
    assert prev is not None
    pPr = prev.find(qn('w:pPr'))
    if pPr is None:
        pPr = OxmlElement('w:pPr')
        prev.insert(0, pPr)
    if pPr.find(qn('w:sectPr')) is not None:
        pPr.remove(pPr.find(qn('w:sectPr')))
    cut = copy.deepcopy(final_sectPr)
    set_cols(cut, 1)
    pPr.append(cut)

    # 3) 末节改为双栏
    set_cols(final_sectPr, 2)

    # 4) 代码段：8pt / 固定行距
    for p in d.paragraphs:
        if p.style is not None and p.style.name == 'Source Code':
            pf = p.paragraph_format
            pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            pf.line_spacing = Pt(line_pt)
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            for r in p.runs:
                r.font.size = Pt(code_pt)
    d.save(path)


def report(pdf):
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf',
                    pdf.replace('.pdf', '.docx'), '--outdir',
                    '[WORKSPACE]/sandbox/tmp'], capture_output=True)
    import pdfplumber
    with pdfplumber.open(pdf) as f:
        n = len(f.pages)
        narrow = []
        for i, pg in enumerate(f.pages):
            ws = pg.extract_words()
            if not ws:
                continue
            mx = max(w['x1'] for w in ws)
            # 双栏页：右栏文字会到达右边界(约 524)，但也有页窄；用 x0 分布判断
            xs = [w['x0'] for w in ws]
            right = [x for x in xs if x > pg.width * 0.55]
            if len(right) >= 3:
                narrow.append(i + 1)
        print(f'总 {n} 页；检测到双栏的页: {narrow[:5]} ... {narrow[-3:] if len(narrow)>5 else ""}')
        print(f'  双栏页数 {len(narrow)}，单栏页数 {n - len(narrow)}')
    return n


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    import shutil
    shutil.copy(src, out)
    two_col_code(out)
    n = report(out.replace('.docx', '.pdf'))
    print(f'{out}: {n} 页')
