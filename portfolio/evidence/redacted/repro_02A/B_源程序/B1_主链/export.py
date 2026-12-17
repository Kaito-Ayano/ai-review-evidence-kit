# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import openpyxl, csv, os
os.makedirs(_MWP('data'), exist_ok=True)

wb = openpyxl.load_workbook(_MWP('附件.xlsx'), data_only=True)

# ---- 附件1 产品库 ----
ws = wb['01-附件1产品库']
rows = list(ws.iter_rows(values_only=True))
hdr = rows[1]
prod_hdr = [str(h).replace('\n', '') for h in hdr]
prod = []
for r in rows[2:]:
    if r[0] is None: continue
    prod.append(dict(zip(prod_hdr, [c for c in r])))
print("产品数:", len(prod), prod_hdr)

# ---- 附件2 站点 ----
ws = wb['02-附件2站点需求']
rows = list(ws.iter_rows(values_only=True))
site_hdr = [str(h).replace('\n', '') for h in rows[1]]
sites_raw = []
for r in rows[2:]:
    if r[0] is None: continue
    sites_raw.append(list(r))
print("站点数:", len(sites_raw), site_hdr)
print("S001 raw:", sites_raw[0])

# 修正列映射（基于09笔记假设，稍后验证）
CORRECT = ['站点编号','场景类别','站点名称','所在区域','经度','纬度','站点面积',
           '日均任务量','可替代人力','危险等级','现有人工成本','服务时段','最低续航',
           '最低负载','最低自由度','单站台数上限','最高定位精度','最低泛化分',
           '适配分阈值','可接受机型']
sites = []
for r in sites_raw:
    sites.append(dict(zip(CORRECT, r)))

with open(_MWP('data', 'products.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=prod_hdr); w.writeheader(); w.writerows(prod)
with open(_MWP('data', 'sites.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=CORRECT); w.writeheader(); w.writerows(sites)

# ---- 附件3 矩阵 ----
ws = wb['03-附件3适配矩阵']
mrows = list(ws.iter_rows(values_only=True))
pids = [str(x) for x in mrows[1][2:]]
mat = {}
for r in mrows[2:]:
    if r[0] is None: continue
    mat[r[0]] = {pids[j]: r[2+j] for j in range(len(pids))}
print("矩阵:", len(mat), "x", len(pids))

# 校验：编号连续、出发
print("产品编号连续:", [p['产品编号'] for p in prod][:3], "...", [p['产品编号'] for p in prod][-1])
print("站点编号:", [s['站点编号'] for s in sites][0], "...", [s['站点编号'] for s in sites][-1])
print("任务量合计:", sum(float(s['日均任务量']) for s in sites))
print("人力合计:", sum(float(s['可替代人力']) for s in sites))
print("人工成本合计:", round(sum(float(s['现有人工成本']) for s in sites),2))
print("单价均值:", round(sum(float(p['单价(万元/台)']) for p in prod)/48,2))

import json
json.dump({'pids':pids,'mat':mat}, open(_MWP('data', 'matrix.json'),'w'), ensure_ascii=False)
