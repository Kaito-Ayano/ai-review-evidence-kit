# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""把技术路线图插入正文 1.2 节末尾作为图 1，并把原图 1—图 8 顺延为图 2—图 9。

降序替换（8→9 先做，最后 1→2），避免连环覆盖。
只匹配"图"后跟阿拉伯数字，不触碰 fig1_xxx.png 之类的文件名。
"""
import re

MD = '[WORKSPACE]/papers/具身智能机器人示范应用产品的评价与优化.md'
URL9 = ('../C_数据结果/C3_图表产物/fig01_route.png')

s = open(MD, encoding='utf-8').read()
body_end = s.find('\n## 参考文献')
head, tail = s[:body_end], s[body_end:]

# 1) 降序重编号（仅正文部分）
for n in range(8, 0, -1):
    head = re.sub(r'图\s*%d(?![0-9])' % n, lambda m: '图 %d' % (n + 1), head)

# 2) 在 1.2 节末尾（"---\n\n## 二、模型假设" 之前）插入新图 1
anchor = '---\n\n## 二、模型假设'
assert anchor in head, 'anchor not found'

block = f"""本文的建模路线如图 1 所示：以数据核验为强制前置，逐级向四个问题推进，问题之间通过"短名单 → 可行机型集合"与"推荐解 → 灵敏度基线"两层耦合衔接，最后以精确解与启发式交叉校验收口。

![图 1 全文技术路线]({URL9})

*图 1 全文技术路线。自上而下为数据层、数据核验层、四问求解层、耦合层、结论层与验证层；四问从左至右依次推进，灰色箭头表示层级衔接。*

{anchor}"""

head = head.replace(anchor, block, 1)
open(MD, 'w', encoding='utf-8').write(head + tail)

# 3) 校验
nums = re.findall(r'图\s*([0-9]+)([a-c]?)', head)
from collections import Counter
print('caption order:', [m for m in re.findall(r'!\[图\s*[0-9]+', head)])
print('图号出现统计:', sorted(Counter(n for n, _ in nums).items(), key=lambda x: int(x[0])))
print('残留 图9 说明性文字:', head.count('图 9'))
