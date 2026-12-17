# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""公共数据层：读取并对齐附件1—4，提供全局参数。"""
import os as _os
_ROOT = _os.environ.get('MW_ROOT', '[WORKSPACE]')
def _MWP(*parts):
    return _os.path.join(_ROOT, *parts)
import csv, json
import numpy as np

BASE = _MWP('data')

prod_rows = list(csv.DictReader(open(f'{BASE}/products.csv', encoding='utf-8-sig')))
site_rows = list(csv.DictReader(open(f'{BASE}/sites.csv', encoding='utf-8-sig')))
_mj = json.load(open(f'{BASE}/matrix.json'))
MAT, PIDS = _mj['mat'], _mj['pids']
SIDS = [s['站点编号'] for s in site_rows]
N_P, N_S = len(PIDS), len(SIDS)

def f(x):
    return float(x)

# 产品字段
DOF   = np.array([f(p['自由度(DOF)']) for p in prod_rows])
LOAD  = np.array([f(p['额定负载(kg)']) for p in prod_rows])
SPEED = np.array([f(p['移动速度(m/s)']) for p in prod_rows])
BATT  = np.array([f(p['续航(h)']) for p in prod_rows])
PREC  = np.array([f(p['重复定位精度(mm)']) for p in prod_rows])   # 越小越好
GEN   = np.array([f(p['智能泛化评分(0-100)']) for p in prod_rows])
IPLV  = np.array([int(p['防护等级'].replace('IP', '')) for p in prod_rows])
EXPL  = np.array([1 if p['防爆认证'] == '是' else 0 for p in prod_rows])
PRICE = np.array([f(p['单价(万元/台)']) for p in prod_rows])
OM    = np.array([f(p['年运维(万元/台·年)']) for p in prod_rows])
WAR   = np.array([f(p['质保(年)']) for p in prod_rows])
TRL   = np.array([f(p['TRL成熟度']) for p in prod_rows])
CAP   = np.array([f(p['单台日均产能(单/日)']) for p in prod_rows])
CAT   = [p['机型类别'] for p in prod_rows]
MODEL = [p['产品型号'] for p in prod_rows]
VEND  = [p['厂商代号'] for p in prod_rows]
PIDX  = {p: i for i, p in enumerate(PIDS)}

# 站点字段
SCENE = [s['场景类别'] for s in site_rows]
DANGER = [s['危险等级'] for s in site_rows]
TASK  = np.array([f(s['日均任务量']) for s in site_rows])
LABOR = np.array([f(s['可替代人力']) for s in site_rows])
HCOST = np.array([f(s['现有人工成本']) for s in site_rows])
AREA  = np.array([f(s['站点面积']) for s in site_rows])
Q_LOAD  = np.array([f(s['最低负载']) for s in site_rows])
Q_DOF   = np.array([f(s['最低自由度']) for s in site_rows])
Q_BATT  = np.array([f(s['最低续航']) for s in site_rows])
Q_PREC  = np.array([f(s['最高定位精度']) for s in site_rows])   # 精度须 <= 此值
Q_GEN   = np.array([f(s['最低泛化分']) for s in site_rows])
Q_ADAPT = np.array([f(s['适配分阈值']) for s in site_rows])
CAPMAX  = np.array([int(s['单站台数上限']) for s in site_rows])
DWELL   = [s['服务时段'] for s in site_rows]
ACCEPT  = [set(s['可接受机型'].split(';')) for s in site_rows]
LON  = np.array([f(s['经度']) for s in site_rows])
LAT  = np.array([f(s['纬度']) for s in site_rows])
SCENES = ['工业巡检', '酒店商超服务', '养老陪护', '医疗辅助', '政务接待', '应急救援', '科普教育']
SCENE_CODE = {'工业巡检': 'HOS', '酒店商超服务': 'RET', '养老陪护': 'ELD',
              '医疗辅助': 'MED', '政务接待': 'GOV', '应急救援': 'EMG', '科普教育': 'EDU'}

# 适配矩阵为 numpy，-1 保持
A = np.zeros((N_S, N_P))
for i, sid in enumerate(SIDS):
    for j, pid in enumerate(PIDS):
        A[i, j] = f(MAT[sid][pid])

INFEA = (A < 0)          # 矩阵层不可行

# ---- 附件4 全局参数 ----
K_CAP = 0.92              # 产能折算系数
BUDGET_TOTAL = 12000.0    # 万元
YEAR_QUOTA = 4000.0
PURCH_RATIO = 0.85        # 采购支出占年度额度上限
OM_Y1_CAP = 900.0         # 首年运维上限
SUB = {2027: 0.30, 2028: 0.25, 2029: 0.15}
SUB_CAP = 25.0
DEFAULT_CAPMAX = 3
DISC = {2027: 1.00, 2028: 0.88, 2029: 0.80, 2030: 0.75}
LABOR_UP = {2027: 1.00, 2028: 1.08, 2029: 1.17}
OM_GROW = 1.03
LIFE = 6
SALVAGE = 0.10
RATE = 0.05
ELEC = 0.75               # 元/kWh
KWH = 2.2                 # kWh/台·日
OM_WARRANTY_DISC = 0.50
CHARGER = 6.0             # 万元/桩
CHARGER_RATIO = 3.0
SITE_RETRO = 8.0          # 万元/站
COVER_MIN = 0.85
ELEC_YEAR = ELEC * KWH * 365 / 10000.0   # 万元/台·年 = 0.060225
LVL = {'R1': dict(ip=54, ex=0, trl=6), 'R2': dict(ip=55, ex=0, trl=6),
       'R3': dict(ip=65, ex=0, trl=7), 'R4': dict(ip=66, ex=0, trl=8),
       'R5': dict(ip=67, ex=1, trl=8)}
DANGER_W = {'R1': 1, 'R2': 2, 'R3': 3, 'R4': 4, 'R5': 5}

def perf_gate(i, j):
    """问题三性能门槛（不含矩阵 -1 与适配阈值）"""
    return (LOAD[j] >= Q_LOAD[i]) and (DOF[j] >= Q_DOF[i]) and \
           (BATT[j] >= Q_BATT[i]) and (PREC[j] <= Q_PREC[i]) and (GEN[j] >= Q_GEN[i])

def feasible_ij(i, j):
    """问题三完整可行：矩阵可行 + 适配阈值 + 性能门槛"""
    return (A[i, j] >= 0) and (A[i, j] >= Q_ADAPT[i]) and perf_gate(i, j)

FEAS3 = np.array([[feasible_ij(i, j) for j in range(N_P)] for i in range(N_S)])
EFF_CAP = CAP * K_CAP

if __name__ == '__main__':
    print('矩阵层可行率 %.1f%%' % (100 * (~INFEA).mean()))
    print('问题三可行率 %.1f%%' % (100 * FEAS3.mean()))
    empty = [SIDS[i] for i in range(N_S) if FEAS3[i].sum() == 0]
    print('门槛后空集站点:', empty)
    print('单站可行数 min/median/max:', FEAS3.sum(1).min(), np.median(FEAS3.sum(1)), FEAS3.sum(1).max())
    for sc in SCENES:
        idx = [i for i in range(N_S) if SCENE[i] == sc]
        print(f'  {sc}: {len(idx)}站 任务{TASK[idx].sum():.0f} 平均可行{FEAS3[idx].sum(1).mean():.1f}')
