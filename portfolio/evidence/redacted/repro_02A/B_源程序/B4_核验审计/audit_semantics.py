# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""判定更正版附件2 的真实列语义（按位置 vs 按表头），并量化 5 格数值变更的影响。"""
import openpyxl
import numpy as np

OLD = '[WORKSPACE]/附件.xlsx'
NEW = '[WORKSPACE]/_更正版_具身智能机器人示范应用_附件1-4数据.xlsx'
S2 = '02-附件2站点需求'
S3 = '03-附件3适配矩阵'

wo = openpyxl.load_workbook(OLD, data_only=True)
wn = openpyxl.load_workbook(NEW, data_only=True)


def letter(i):
    s = ''
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


a, b = wn[S2], wo[S2]

POS = ['站点编号', '场景类别', '站点名称', '所在区域', '经度', '纬度', '站点面积',
       '日均任务量', '可替代人力', '危险等级', '现有人工成本', '服务时段', '最低续航',
       '最低负载', '最低自由度', '单站台数上限', '最高定位精度', '最低泛化分',
       '适配分阈值', '可接受机型']

print('=== 更正版：表头文字 vs 按位置的真实语义 ===')
EXPECT = {
    '危险等级': lambda v: isinstance(v, str) and v.startswith('R'),
    '服务时段': lambda v: isinstance(v, str) and ('小时' in v or ':' in v),
    '可接受机型': lambda v: isinstance(v, str) and ('人形' in v or '轮式' in v or '四足' in v or '履带' in v),
    '最高定位精度': lambda v: isinstance(v, (int, float)) and 0.1 <= v <= 3,
    '最低泛化分': lambda v: isinstance(v, (int, float)) and 55 <= v <= 95,
    '适配分阈值': lambda v: isinstance(v, (int, float)) and 55 <= v <= 80,
    '单站台数上限': lambda v: isinstance(v, (int, float)) and float(v) == int(v) and 4 <= v <= 12,
    '现有人工成本': lambda v: isinstance(v, (int, float)) and 20 <= v <= 200,
}
n_bad = 0
for c in range(1, a.max_column + 1):
    hdr = str(a.cell(2, c).value).replace('\n', '')
    vals = [a.cell(r, c).value for r in range(3, a.max_row + 1)]
    posname = POS[c - 1]
    ok = (hdr == posname)
    if not ok:
        n_bad += 1
    chk = EXPECT.get(posname)
    fr = (sum(1 for v in vals if chk(v)) / len(vals)) if chk else None
    print('  %-2s 表头=%-12s 真语义=%-12s %-8s 数据吻合率=%s' % (
        letter(c), hdr, posname, 'OK' if ok else '**错位**',
        ('%.0f%%' % (100 * fr)) if fr is not None else '—'))
print('  表头错位列数: %d / 20' % n_bad)


def parse(ws):
    rows = []
    for r in range(3, ws.max_row + 1):
        if ws.cell(r, 1).value is None:
            continue
        rows.append([ws.cell(r, c).value for c in range(1, 21)])
    return {name: [row[i] for row in rows] for i, name in enumerate(POS)}


SN, SO = parse(a), parse(b)

print()
print('=== 数值差异格（按真语义归位）===')
diffs = []
for name in POS:
    for i in range(len(SN[name])):
        if str(SN[name][i]) != str(SO[name][i]):
            diffs.append((i, name, SO[name][i], SN[name][i]))
for i, name, vo, vn in diffs:
    print('  %s  「%s」 原=%r -> 新=%r' % (SN['站点编号'][i], name, vo, vn))

# ---- 产品与矩阵 ----
wp = wn['01-附件1产品库']
prow = list(wp.iter_rows(values_only=True))
phdr = [str(h).replace('\n', '') for h in prow[0]]
P = {h: [] for h in phdr}
for r in prow[1:]:
    if r[0] is None:
        continue
    for j, h in enumerate(phdr):
        P[h].append(r[j])

wm = wn[S3]
mrows = list(wm.iter_rows(values_only=True))
PIDS = [str(x) for x in mrows[1][2:]]
MAT = {}
for r in mrows[2:]:
    if r[0] is None:
        continue
    MAT[str(r[0])] = {PIDS[j]: r[2 + j] for j in range(len(PIDS))}

MODEL = P['产品型号']
DOF = np.array([float(x) for x in P['自由度(DOF)']])
LOAD = np.array([float(x) for x in P['额定负载(kg)']])
BATT = np.array([float(x) for x in P['续航(h)']])
PREC = np.array([float(x) for x in P['重复定位精度(mm)']])
GEN = np.array([float(x) for x in P['智能泛化评分(0-100)']])
CAT = P['机型类别']

sids = SN['站点编号']
print()
print('=== 5 格变更的实际影响：门槛层可行机型数 ===')


def feas_counts(S, q_adapt_override=None):
    out = {}
    for i, sid in enumerate(sids):
        ql, qd, qb = float(S['最低负载'][i]), float(S['最低自由度'][i]), float(S['最低续航'][i])
        qp, qg = float(S['最高定位精度'][i]), float(S['最低泛化分'][i])
        qa = float(S['适配分阈值'][i]) if q_adapt_override is None else q_adapt_override[i]
        acc = set(str(S['可接受机型'][i]).split(';'))
        cnt = 0
        for j, pid in enumerate(PIDS):
            m = MAT[sid][pid]
            if m is None or m < 0:
                continue
            if CAT[j] not in acc:
                continue
            if m < qa:
                continue
            if not (LOAD[j] >= ql and DOF[j] >= qd and BATT[j] >= qb
                    and PREC[j] <= qp and GEN[j] >= qg):
                continue
            cnt += 1
        out[sid] = cnt
    return out


f_new = feas_counts(SN)
f_old = feas_counts(SO)
affected = sorted(set(SN['站点编号'][i] for i, *_ in diffs))
print('  受影响站点:', affected)
for sid in affected:
    print('     %s  原可行 %d 款 -> 新可行 %d 款' % (sid, f_old[sid], f_new[sid]))
print()
print('  全站合计可行(站×款):  原 %d -> 新 %d' % (sum(f_old.values()), sum(f_new.values())))
print('  门槛后空集站点  原:', [s for s in sids if f_old[s] == 0])
print('                  新:', [s for s in sids if f_new[s] == 0])
print()
print('  各站可行机型数（新）:')
for sc in ['工业巡检', '酒店商超服务', '养老陪护', '医疗辅助', '政务接待', '应急救援', '科普教育']:
    idx = [i for i, x in enumerate(SN['场景类别']) if x == sc]
    v = [f_new[sids[i]] for i in idx]
    vo = [f_old[sids[i]] for i in idx]
    print('     %-8s %d站  可行数 新=%s  原=%s' % (sc, len(idx), v, vo))

print()
print('=== 适配分阈值列取值分布对比 ===')
qa_new = [float(x) for x in SN['适配分阈值']]
qa_old = [float(x) for x in SO['适配分阈值']]
print('  新: min=%.2f max=%.2f  mean=%.3f' % (min(qa_new), max(qa_new), sum(qa_new) / len(qa_new)))
print('  原: min=%.2f max=%.2f  mean=%.3f' % (min(qa_old), max(qa_old), sum(qa_old) / len(qa_old)))
print('  取值集合 新:', sorted(set(qa_new)))
print('  取值集合 原:', sorted(set(qa_old)))
