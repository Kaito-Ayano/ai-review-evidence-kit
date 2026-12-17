# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""
修正 Word 表格版式：pandoc 默认输出 tblW=pct:5000（仅占页宽 50%）且各列等宽，
导致 13 列以上的附录大表每列仅约 1cm，"工业巡检"被逐字折行。

处理：
  1. 表格宽度改为 100% 页宽（pct:5000 -> pct:10000），并设 tblLayout=autofit
  2. 按列内容长度重新分配 gridCol 宽度（中文按 2 个西文字宽计），并设最小宽度
  3. 单元格禁止逐字换行（不设 w:noWrap，仅保证足够列宽）

用法：python sandbox/fix_table_width.py <docx>
"""
import re
import sys

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# A4 21cm - 左右边距各 2.5cm = 16cm 可用宽度
USABLE_TWIPS = int(16.0 / 2.54 * 1440)  # 9070 twips
MIN_COL_TWIPS = 420  # 约 0.74cm，容得下 2 个汉字


def _text_w(s):
    """估算显示宽度：汉字/全角记 2，其余记 1。"""
    n = 0
    for ch in s:
        n += 2 if ('\u4e00' <= ch <= '\u9fff' or '\u3000' <= ch <= '\u303f'
                   or '\uff00' <= ch <= '\uffef') else 1
    return n


def fix_table(tbl):
    t = tbl._tbl
    ncols = len(tbl.columns)
    if ncols == 0:
        return None

    # --- 1. 表格整体宽度 = 页宽，允许自动调整 ---
    tblPr = t.tblPr
    tblW = tblPr.find(qn('w:tblW'))
    if tblW is None:
        tblW = OxmlElement('w:tblW')
        tblPr.append(tblW)
    tblW.set(qn('w:type'), 'pct')
    tblW.set(qn('w:w'), '5000')  # pct 单位下 5000 = 100%（Word 的 pct 以 1/50 % 计）

    layout = tblPr.find(qn('w:tblLayout'))
    if layout is None:
        layout = OxmlElement('w:tblLayout')
        tblPr.append(layout)
    layout.set(qn('w:type'), 'autofit')

    # --- 2. 按内容估算列宽 ---
    # 取前 12 行（含表头）估算每列最大显示宽度
    sample = tbl.rows[:12]
    weights = []
    for ci in range(ncols):
        mx = 2
        for row in sample:
            cells = row.cells
            if ci < len(cells):
                txt = cells[ci].text.strip()
                # 表头里的 <br> 已转成换行，取最长一段
                for seg in re.split(r'[\n/]', txt):
                    mx = max(mx, _text_w(seg))
        weights.append(min(mx, 26))  # 上限 26，避免单列过宽

    total_w = sum(weights)
    widths = [max(MIN_COL_TWIPS, int(USABLE_TWIPS * w / total_w)) for w in weights]

    # 若合计超出可用宽度，按比例回缩（不低于最小宽度）
    s = sum(widths)
    if s > USABLE_TWIPS:
        scale = USABLE_TWIPS / s
        widths = [max(MIN_COL_TWIPS, int(w * scale)) for w in widths]

    # --- 3. 写回 tblGrid 与每个 tc 的 tcW ---
    grid = t.find(qn('w:tblGrid'))
    if grid is not None:
        for gc, w in zip(grid.findall(qn('w:gridCol')), widths):
            gc.set(qn('w:w'), str(w))

    for row in tbl.rows:
        for ci, cell in enumerate(row.cells):
            if ci >= len(widths):
                break
            tcPr = cell._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn('w:tcW'))
            if tcW is None:
                tcW = OxmlElement('w:tcW')
                tcPr.append(tcW)
            tcW.set(qn('w:type'), 'dxa')
            tcW.set(qn('w:w'), str(widths[ci]))
    return widths


if __name__ == '__main__':
    path = sys.argv[1]
    doc = Document(path)
    for i, tbl in enumerate(doc.tables):
        w = fix_table(tbl)
        if i in (23, 24, 25):
            print(f'表{i}: {len(w)} 列 -> {w[:6]}... 合计 {sum(w)/567:.2f}cm')
    doc.save(path)
    print(f'已修正 {len(doc.tables)} 张表的列宽')
