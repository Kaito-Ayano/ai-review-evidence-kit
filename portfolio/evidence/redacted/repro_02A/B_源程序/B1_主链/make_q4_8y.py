# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""从 q4.json 确定性派生 q4_8y.json（8 年期滚动采购的净现值口径快照）。

背景：q4_8y.json 原先是一个手工抽出的孤立快照，没有任何脚本生成它，
随时可能与 q4.json 脱节（本轮独立复现中即出现"文件不存在"）。
本脚本把派生关系固化：q4_8y.json 完全由 q4.json 的 plans / plan_delta 生成，
不引入任何新数值，因此可随时重算校验。

用法：python sandbox/make_q4_8y.py
"""
import json
import os

_ROOT = os.environ.get('MW_ROOT', '[WORKSPACE]')


def _MWP(*parts):
    return os.path.join(_ROOT, *parts)


Q4 = json.load(open(_MWP('data', 'q4.json'), encoding='utf-8'))

OUT = {}
for name, pl in Q4['plans'].items():
    OUT[name] = {
        '净现值': pl['净现值'],
        '站点数': pl['站点数'],
        '年份分布': pl['年份分布'],
    }
OUT['_差额'] = dict(Q4['plan_delta'])   # {'R1 ...': 0.0, 'R2 ...': -817.09, ...}
OUT['_说明'] = ('本文件由 sandbox/make_q4_8y.py 从 q4.json 的 plans / plan_delta '
                '确定性派生，数值口径为 2027—2034 八年期、5% 折现率，'
                '人力上涨系数 2030 年起冻结于 1.17（保守设定）。'
                '论文 8.3 节引用本文件。')

json.dump(OUT, open(_MWP('data', 'q4_8y.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('=== q4_8y.json 已从 q4.json 派生 ===')
for k, v in OUT.items():
    if k.startswith('_'):
        continue
    print('  %-18s 净现值 %10.2f  站点数 %d' % (k, v['净现值'], v['站点数']))

r1 = OUT['R1 2027一次性']['净现值']
r2 = OUT['R2 三批滚动']['净现值']
delta_r2 = OUT['_差额']['R2 三批滚动']
print('  差额 R2: %.2f' % delta_r2)

# 自洽校验：R2 - R1 应等于 plan_delta 中 R2 的 -817.09
assert abs((r2 - r1) - delta_r2) < 0.02, '差额与净现值不勾稽'
print('  勾稽校验: R2-R1 = %.2f ↔ plan_delta[R2] = %.2f  OK' % (r2 - r1, delta_r2))
