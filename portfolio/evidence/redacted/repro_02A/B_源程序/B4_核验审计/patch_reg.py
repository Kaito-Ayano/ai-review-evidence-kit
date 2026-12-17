# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""补登记 register_left.py / register_appendix_left.py 到 package_build.py 与附录清单。"""
from pathlib import Path

SB = Path('[WORKSPACE]/sandbox')

# ---- 1. package_build.py ----
p = SB / 'package_build.py'
s = p.read_text(encoding='utf-8')
if "'register_appendix_left.py'" not in s:
    old = "    'classify_left.py':   B4,"
    assert old in s, '锚点缺失'
    new = old + "\n    'register_left.py':   B4,\n    'register_appendix_left.py': B4,"
    s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')
    print('package_build：已补 2 个')
else:
    print('package_build：已存在，跳过')

# ---- 2. rebuild_appendix.py ----
r = SB / 'rebuild_appendix.py'
t = r.read_text(encoding='utf-8')
if "'register_appendix_left.py'" not in t:
    old = ("    ('register_left.py',       'B4_核验审计', '归档辅助', "
           "'把新增脚本登记到 package_build.py 的分类映射（幂等）', False),")
    assert old in t, '附录锚点缺失'
    new = old + ("\n    ('register_appendix_left.py', 'B4_核验审计', '归档辅助', "
                 "'把新增脚本登记到 rebuild_appendix.py 的 FILES 清单（幂等）', False),")
    t = t.replace(old, new)
    r.write_text(t, encoding='utf-8')
    print('rebuild_appendix：已补 1 个')
else:
    print('rebuild_appendix：已存在，跳过')
