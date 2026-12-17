# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""
把竞赛论文 Markdown 渲染为 Word（docx）手稿，并做交付前校验。

在 render_word.py 的基础上增加：
  1. 公式留存校验：统计 docx 内 OMML 公式对象数量，与 Markdown 中的 $...$ / $$...$$ 对比
  2. 图片留存校验：统计 inline shape 数量，应为 9
  3. 表格留存校验：统计 table 数量
  4. 页面溢出校验：转 PDF 后逐页检测文字是否越出右边界
  5. 结构校验：AI 声明在参考文献之前、附录 D 存在

用法：python sandbox/build_docx.py
"""
import os
import re
import subprocess
import sys
import zipfile

import pypdf
from docx import Document

sys.path.insert(0, '[WORKSPACE]/sandbox')
from render_word import style_docx  # 复用版式函数

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
OUT = '[WORKSPACE]/papers/论文手稿.docx'
RAW = '[WORKSPACE]/sandbox/tmp/_raw_hand.docx'
TMP = '[WORKSPACE]/sandbox/tmp'


def count_md_math(md_text):
    body = md_text.split('## 附录')[0]
    disp = len(re.findall(r'\$\$.*?\$\$', body, re.S))
    inline = len(re.findall(r'(?<!\$)\$[^$\n]{1,200}\$(?!\$)', body))
    return disp, inline


def count_omml(docx_path):
    """统计 docx 中的 OMML 公式对象（m:oMath 与 m:oMathPara）。"""
    with zipfile.ZipFile(docx_path) as z:
        xml = z.read('word/document.xml').decode('utf-8')
    # oMathPara 内含 oMath，行间公式应只计一次：先数 oMathPara，再数不在其中的 oMath
    n_para = len(re.findall(r'<m:oMathPara[ >]', xml))
    n_all = len(re.findall(r'<m:oMath[ >]', xml))
    return n_all, n_para


def check_overflow(pdf_path):
    """逐页检测文字是否越出右边界。"""
    reader = pypdf.PdfReader(pdf_path)
    bad = []
    for i, page in enumerate(reader.pages, 1):
        try:
            w = float(page.mediabox.width)
        except Exception:
            continue
        # A4 宽 595pt，右边界 = 595 - 2.5cm(71pt) = 524pt，留 8pt 容差
        right = w - 71 + 8
        try:
            for x0, y0, x1, y1, txt, *_ in page.extract_text(visitor_text=lambda *a: a):
                pass
        except Exception:
            pass
        # 用 visitor_text 收集坐标
        coords = []

        def visit(text, cm, tm, fd, fs):
            if text and text.strip():
                x = tm[4]
                # 估算行宽：按字符数与字号
                width = len(text.strip()) * fs * 0.5
                coords.append(x + width)

        page.extract_text(visitor_text=visit)
        if coords:
            mx = max(coords)
            if mx > right + 12:
                bad.append((i, round(mx, 1), round(right, 1)))
    return len(reader.pages), bad


def main():
    md_text = open(MD, encoding='utf-8').read()
    os.makedirs(TMP, exist_ok=True)

    # 1. pandoc 转 docx
    r = subprocess.run(['pandoc', MD, '-o', RAW, '--from', 'markdown+tex_math_dollars'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print('pandoc 失败:', r.stderr)
        return 1

    # 2. 套用模板版式
    style_docx(RAW, OUT)

    # 2b. 修正表格列宽（pandoc 默认 tblW=50% 且等宽，中文会逐字折行）
    from fix_table_width import fix_table
    from fix_math_width import scale_math
    _d = Document(OUT)
    for _t in _d.tables:
        fix_table(_t)
    _n = scale_math(_d)   # 超宽行间公式按长度分级缩字号
    _d.save(OUT)

    # 3. 校验
    disp, inline = count_md_math(md_text)
    n_omml, n_para = count_omml(OUT)
    doc = Document(OUT)
    n_img = len(doc.inline_shapes)
    n_tbl = len(doc.tables)

    pdf = OUT[:-5] + '.pdf'
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', OUT, '--outdir', TMP],
                   capture_output=True)
    pdf_tmp = os.path.join(TMP, os.path.basename(pdf))
    n_pages, overflow = check_overflow(pdf_tmp)

    print('=' * 62)
    print(f'输出：{OUT}')
    print(f'  页数（LibreOffice 渲染，Word 中可能有 ±3 页偏差）：{n_pages}')
    print(f'  文件大小：{os.path.getsize(OUT)/1024/1024:.2f} MB')
    print('-' * 62)
    print(f'公式：Markdown 行间 {disp} / 行内 {inline}')
    print(f'      docx OMML 对象 {n_omml}（其中行间 oMathPara {n_para}）')
    print(f'      → 期望总数约 {disp + inline}，实际 {n_omml}',
          '✓' if abs(n_omml - (disp + inline)) <= 3 else '⚠ 数量不符，需核查')
    print(f'图片：{n_img} 个（期望 9）', '✓' if n_img == 9 else '⚠')
    print(f'表格：{n_tbl} 个')
    print(f'右侧溢出页：{len(overflow)} 页', '✓' if not overflow else f'⚠ {overflow[:5]}')

    # 结构校验
    body = doc.paragraphs
    idx_ai = idx_ref = -1
    for i, p in enumerate(body):
        t = p.text.strip()
        if t == 'AI 工具使用声明' and idx_ai < 0:
            idx_ai = i
        if t == '参考文献' and idx_ref < 0:
            idx_ref = i
    print(f'AI 声明（段 {idx_ai}）在参考文献（段 {idx_ref}）之前：',
          '✓' if 0 <= idx_ai < idx_ref else '⚠')
    heads = [p.text.strip() for p in body if p.style.name.startswith('Heading')]
    for h in ('附录 A', '附录 B', '附录 C', '附录 D'):
        print(f'  {h}：', '✓' if any(x.startswith(h) for x in heads) else '⚠ 缺失')
    print('=' * 62)
    return 0


if __name__ == '__main__':
    sys.exit(main())
