# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import sys, json
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *
from scipy import stats

q2 = json.load(open('[WORKSPACE]/data/q2.json'))
NAMES = list(q2['w_comb'].keys())
w = np.array([q2['w_comb'][k] for k in NAMES])
Z = np.load('[WORKSPACE]/data/Z.npy')
PIDS_A = np.array(PIDS)

def topsis(W, Zm):
    V = Zm * W
    dp = np.sqrt(((V - V.max(0)) ** 2).sum(1))
    dn = np.sqrt(((V - V.min(0)) ** 2).sum(1))
    return dn / (dp + dn)

C = topsis(w, Z)
base15 = list(PIDS_A[np.argsort(-C)[:15]])
print('基准 TOP15:', base15)

for k in ['任务可达率', '质保', '场景适配分', '精度']:
    idx = [i for i in range(len(NAMES)) if NAMES[i] != k]
    wz = w[idx] / w[idx].sum()
    Cz = topsis(wz, Z[:, idx])
    t15 = list(PIDS_A[np.argsort(-Cz)[:15]])
    print(f'\n剔除 {k}: 交集{len(set(t15)&set(base15))}/15')
    print('  新进:', set(t15) - set(base15), ' 出局:', set(base15) - set(t15))
    print('  ρ=%.6f' % stats.spearmanr(base15 and stats.rankdata(-C), stats.rankdata(-Cz))[0])
    print('  前16:', [(p, round(float(Cz[PIDS.index(p)]),3)) for p in t15[:4]], 
          '| 第15-17:', [(p, round(float(Cz[PIDS.index(p)]),3)) for p in list(PIDS_A[np.argsort(-Cz)[13:17]])])
