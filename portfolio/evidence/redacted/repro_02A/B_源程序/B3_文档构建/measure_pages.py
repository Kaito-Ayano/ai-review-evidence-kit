# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""按模板版式参数精确估算正文页数：A4、2.5cm 边距、小四(12pt)、单倍行距。

仅用于核对页数，不产出交付文件。图片宽度沿用正文中的 {width=70%} 设定。
"""
import re, subprocess, os, pathlib

from weasyprint import HTML

SRC = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
s = open(SRC, encoding='utf-8').read()
i = s.index('\n## 附录')
main = s[:i]

# pandoc 转 HTML（保留表格、公式、图片）
html_body = subprocess.run(
    ['pandoc', '-f', 'markdown', '-t', 'html5', '--standalone', '--mathml',
     '--metadata', 'title=tmp'],
    input=main.encode('utf-8'), capture_output=True, check=True).stdout.decode()

CSS = """
@page { size: A4; margin: 2.5cm; }
body { font-family: "Noto Serif CJK SC", serif; font-size: 12pt; line-height: 1.0; }
h1 { font-family: "Noto Sans CJK SC", sans-serif; font-size: 16pt; text-align: center; }
h2 { font-family: "Noto Sans CJK SC", sans-serif; font-size: 14pt; }
h3 { font-family: "Noto Sans CJK SC", sans-serif; font-size: 12.5pt; }
table { border-collapse: collapse; font-size: 8.5pt; width: 100%; }
th, td { border: 1px solid #888; padding: 1px 2px; }
img { max-width: 100%; height: auto; }
"""

html_body = re.sub(r'<style>.*?</style>', '', html_body, flags=re.S)
html_body = html_body.replace('</head>', f'<style>{CSS}</style></head>')

out = '/tmp/trial/meter.pdf'
HTML(string=html_body, base_url='[WORKSPACE]/').write_pdf(out)

import pypdf
n = len(pypdf.PdfReader(out).pages)
print('按模板版式(A4/2.5cm/12pt/单倍行距) 正文页数 =', n)

# 摘要页是否单独一页：找第一页末尾内容
r = pypdf.PdfReader(out).pages[0].extract_text()
print('--- 第 1 页尾部 ---')
print(repr(r[-200:]))
print()
print('关键词落在第 1 页:', '关键词' in r)
print('摘要落在第 1 页:', '摘要' in r)
# 各章起始页（便于核对篇幅分布）
rd = pypdf.PdfReader(out)
print('--- 各章起始页 ---')
for i, pg in enumerate(rd.pages, 1):
    t = pg.extract_text()
    for m in re.finditer(r'^\s*([一二三四五六七八九十]、[^\n]{2,20})', t, re.M):
        print(f'  p{i:>2}  {m.group(1)[:30]}')
