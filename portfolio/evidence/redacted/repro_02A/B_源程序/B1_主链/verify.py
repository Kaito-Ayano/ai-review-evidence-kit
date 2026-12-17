# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import csv, json

prod = list(csv.DictReader(open(_MWP('data', 'products.csv'), encoding='utf-8-sig')))
sites = list(csv.DictReader(open(_MWP('data', 'sites.csv'), encoding='utf-8-sig')))
mj = json.load(open(_MWP('data', 'matrix.json')))
mat, pids = mj['mat'], mj['pids']

P = {p['产品编号']: p for p in prod}
IP = {'IP54': 54, 'IP55': 55, 'IP65': 65, 'IP66': 66, 'IP67': 67}
LVL = {'R1': ('IP54', False, 6), 'R2': ('IP55', False, 6), 'R3': ('IP65', False, 7),
       'R4': ('IP66', False, 8), 'R5': ('IP67', True, 8)}

# --- 检验列映射假设：危险等级列取值 & 台数上限列取值 ---
print("危险等级取值:", sorted(set(s['危险等级'] for s in sites)))
print("台数上限取值:", sorted(set(s['单站台数上限'] for s in sites)))
print("服务时段取值样本:", sorted(set(s['服务时段'] for s in sites))[:6])
print("最低续航取值:", sorted(set(s['最低续航'] for s in sites)))
print("适配分阈值:", sorted(set(float(s['适配分阈值']) for s in sites)))
print("最高定位精度:", sorted(set(float(s['最高定位精度']) for s in sites)))
print("最低负载:", sorted(set(float(s['最低负载']) for s in sites)))
print("最低泛化:", sorted(set(float(s['最低泛化分']) for s in sites)))
print("最低自由度:", sorted(set(float(s['最低自由度']) for s in sites)))
print("可接受机型集合:", sorted(set(s['可接受机型'] for s in sites)))

# --- 规则反演 ---
err = 0; total = 0; detail = []
for s in sites:
    ip_min, ex_req, trl_min = LVL[s['危险等级']]
    accept = set(s['可接受机型'].split(';'))
    for pid in pids:
        p = P[pid]
        neg = (p['机型类别'] not in accept) \
              or (IP.get(p['防护等级'], 0) < IP[ip_min]) \
              or (ex_req and p['防爆认证'] != '是') \
              or (float(p['TRL成熟度']) < trl_min)
        pred = -1 if neg else 1
        act = -1 if float(mat[s['站点编号']][pid]) == -1 else 1
        total += 1
        if pred != act:
            err += 1
            detail.append((s['站点编号'], pid, pred, act))
print("\n矩阵 -1 规则复现: %d 格, %d 误差 (%.2f%%)" % (total, err, 100*err/total))
if detail: print("误差样本:", detail[:10])

# --- 每场景可行机型数 ---
from collections import defaultdict
cnt = defaultdict(int); task = defaultdict(float)
for s in sites:
    c = sum(1 for pid in pids if float(mat[s['站点编号']][pid]) != -1)
    cnt[s['场景类别']] += 0
for sc in sorted(set(s['场景类别'] for s in sites)):
    ss = [s for s in sites if s['场景类别'] == sc]
    # 场景级可行机型 = 该场景内任一站点可行的机型数
    feas = set()
    for s in ss:
        for pid in pids:
            if float(mat[s['站点编号']][pid]) != -1: feas.add(pid)
    tk = sum(float(s['日均任务量']) for s in ss)
    print(f"{sc}: 站{len(ss)} 可行机型{len(feas)} 任务量{tk:.0f} 缺口强度{tk/len(feas):.1f}")

# --- 每站点可行机型数下限 ---
mn = min(sum(1 for pid in pids if float(mat[s['站点编号']][pid]) != -1) for s in sites)
print("\n单站点可行产品数最小值:", mn)
print("不可行占比: %.1f%%" % (100*sum(1 for s in sites for pid in pids if float(mat[s['站点编号']][pid])==-1)/1728))
