# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""核对 S008/S030 空集机理、应急救援 8→7 收缩原因、S034 换型。只读。"""
import json

from openpyxl import load_workbook

ROOT = '[WORKSPACE]'
wb = load_workbook(f'{ROOT}/附件.xlsx', data_only=True)
wp = wb['01-附件1产品库']
pr = [[wp.cell(row=r, column=c).value for c in range(1, 19)] for r in range(3, 51)]
pr = [p for p in pr if p[0]]
prods = {p[0]: dict(cls=p[2], dof=float(p[4]), load=float(p[5]), end=float(p[7]),
                    acc=float(p[8]), gen=float(p[10]), ip=p[11], ex=p[12],
                    price=float(p[13]), trl=float(p[16]), cap=float(p[17])) for p in pr}
M = json.load(open(f'{ROOT}/data/matrix.json', encoding='utf-8'))
MAT = M['mat']

ws = wb['02-附件2站点需求']
rows = {ws.cell(row=r, column=1).value:
        [ws.cell(row=r, column=c).value for c in range(1, 21)]
        for r in range(3, 39)}

print('=' * 78)
print('S008（工业巡检, R4）逐款候选排查：矩阵非-1 的 8 款')
r = rows['S008']
print(f"  门槛: 负载c14={r[13]} 自由度c15={r[14]} 续航c13={r[12]} "
      f"精度c17={r[16]} 泛化c18={r[17]} 阈值c19={r[18]} 台数c16={r[15]}")
for pid in M['pids']:
    sc = MAT['S008'][pid]
    if sc < 0:
        continue
    p = prods[pid]
    reasons = []
    if p['load'] < r[13]:
        reasons.append(f"负载{p['load']}<{r[13]}")
    if p['dof'] < r[14]:
        reasons.append(f"自由度{p['dof']}<{r[14]}")
    if p['end'] < r[12]:
        reasons.append(f"续航{p['end']}<{r[12]}")
    if p['acc'] > r[16]:
        reasons.append(f"精度{p['acc']}>{r[16]}")
    if p['gen'] < r[17]:
        reasons.append(f"泛化{p['gen']}<{r[17]}")
    print(f"  {pid} {p['cls']:6s} 分{sc:3d} 精度{p['acc']:5.2f}mm 负载{p['load']:5.1f}kg "
          f"TRL{p['trl']:.0f} → {'; '.join(reasons) if reasons else '通过'}")

print()
print('=' * 78)
print('S030（政务接待, R1）')
r = rows['S030']
sc = {k: v for k, v in MAT['S030'].items() if v >= 0}
print(f"  阈值 c19={r[18]}   矩阵非-1 {len(sc)} 款, 最高分 {max(sc.values())}, "
      f"次高 {sorted(sc.values())[-2]}")
print(f"  → 最高 {max(sc.values())} < 阈值 {r[18]} ⇒ 全部不达阈值")

print()
print('=' * 78)
print('应急救援场景 4 站：矩阵层 8 款，门槛层为何变 7？')
LVL = {'R1': (54, 0, 6), 'R2': (55, 0, 6), 'R3': (65, 0, 7),
       'R4': (66, 1, 7), 'R5': (67, 1, 8)}
for sid in ('S031', 'S032', 'S033', 'S034'):
    r = rows[sid]
    ip, ex, trl = LVL[r[9]]
    ok = []
    for pid in M['pids']:
        scv = MAT[sid][pid]
        if scv < 0 or scv < r[18]:
            continue
        p = prods[pid]
        if (p['load'] >= r[13] and p['dof'] >= r[14] and p['end'] >= r[12]
                and p['acc'] <= r[16] and p['gen'] >= r[17]
                and int(str(p['ip']).replace('IP', '')) >= ip and p['trl'] >= trl
                and (ex == 0 or str(p['ex']) == '是')):
            ok.append(pid)
    print(f"  {sid} 精度门槛c17={r[16]} 阈值c19={r[18]} → 可行 {len(ok)} 款 {ok}")

print()
print('=' * 78)
print('对比 V1：S031—S034 的 c17（精度门槛）原为 2.0，现为 1.6')
print('  R035 精度 =', prods['R035']['acc'], 'mm')
print('  R028 精度 =', prods['R028']['acc'], 'mm')
print('  ⇒ 门槛 1.6mm 时 R035(1.77) 淘汰，R028(1.32) 可用')
