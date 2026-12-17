# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""精确检测 PDF 每页文字/图形是否越出右边界（用 pdfplumber 的字符坐标，不用估算）。"""
import sys
import pdfplumber

pdf = sys.argv[1] if len(sys.argv) > 1 else '[WORKSPACE]/sandbox/tmp/论文手稿.pdf'

with pdfplumber.open(pdf) as f:
    print('总页数:', len(f.pages))
    print()
    for i, pg in enumerate(f.pages, 1):
        # A4 宽 595.3pt，右边距 2.5cm=70.87pt → 右边界 524.4
        right_limit = pg.width - 70.87
        # 字符级
        chars = [c for c in pg.chars if c['x1'] > right_limit + 1]
        # 线段级
        lines = [l for l in pg.lines if l['x1'] > right_limit + 1]
        rects = [r for r in pg.rects if r['x1'] > right_limit + 1]
        if chars or lines or rects:
            mx = max([c['x1'] for c in chars] + [l['x1'] for l in lines]
                     + [r['x1'] for r in rects])
            over = mx - right_limit
            tag = '明显溢出' if over > 6 else '轻微(悬挂标点)'
            print('p%-3d 右界%.1f 最右%.1f 超出%.1fpt 字符%d 线段%d 矩形%d  [%s]'
                  % (i, right_limit, mx, over, len(chars), len(lines), len(rects), tag))
            if chars:
                worst = max(chars, key=lambda c: c['x1'])
                txt = ''.join(c['text'] for c in sorted(
                    [x for x in pg.chars if abs(x['top'] - worst['top']) < 3],
                    key=lambda x: x['x0']))[:110]
                print('        内容: %s' % txt)
