# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""
修正超宽行间公式：按公式文本长度分级缩小字号，使 16cm 版心内不溢出。

背景：pandoc 把 $$...$$ 转为 OMML 后，长公式（如可行域集合 F_i、约束组 C1—C6、
净现值 NPV 表达式）按 12pt 排版会超出右边界，LibreOffice/Word 都不会自动缩放。
处理：len>=150 用 8pt，>=100 用 9pt，>=70 用 10pt，其余保持原样。
"""
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def scale_math(doc):
    changed = []
    for i, p in enumerate(doc.paragraphs):
        omp = p._p.find(f'{M}oMathPara')
        if omp is None:
            continue
        txt = ''.join(t.text or '' for t in omp.iter(f'{M}t'))
        n = len(txt)
        if n >= 150:
            pt = 8
        elif n >= 100:
            pt = 9
        elif n >= 70:
            pt = 10
        else:
            continue
        half = str(int(pt * 2))  # w:sz 以半磅计
        # 给 oMath 内每个 m:r 插入 w:rPr/w:sz（OMML 的 m:r 支持 w:rPr）
        for mr in omp.iter(f'{M}r'):
            rPr = mr.find(f'{W}rPr')
            if rPr is None:
                rPr = OxmlElement('w:rPr')
                mr.insert(0, rPr)
            for tag in ('w:sz', 'w:szCs'):
                e = rPr.find(f'{W}{tag[2:]}')
                if e is None:
                    e = OxmlElement(tag)
                    rPr.append(e)
                e.set(qn('w:val'), half)
        changed.append((i, n, pt))
    return changed


if __name__ == '__main__':
    import sys
    d = Document(sys.argv[1])
    for i, n, pt in scale_math(d):
        print(f'  段{i}: 公式长 {n} -> {pt}pt')
    d.save(sys.argv[1])
    print('公式缩放完成')
