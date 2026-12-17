# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
import sys
sys.path.insert(0, '[WORKSPACE]/sandbox')
import numpy as np
from common import *

print('=== 门槛后五场景共用的 6 款机型 ===')
for pid in ['R012','R013','R018','R019','R024','R025','R026','R027','R032','R033','R034','R043','R044','R045']:
    j = PIDX[pid]
    print(f"{pid} {MODEL[j]:<8} {CAT[j]:<6} DOF{DOF[j]:>4.0f} 负载{LOAD[j]:>6.1f} 速{SPEED[j]:>4.2f} "
          f"续航{BATT[j]:>5.1f} 精度{PREC[j]:>5.2f} 泛化{GEN[j]:>4.0f} {IPLV[j]} TRL{TRL[j]:.0f} "
          f"价{PRICE[j]:>6.1f} 运维{OM[j]:>5.1f} 质保{WAR[j]:.0f} 产能{CAP[j]:>5.0f} 防爆{EXPL[j]}")

print('\n=== 各站门槛关键项 vs 6款主力机型 ===')
for i in range(N_S):
    if SCENE[i] in ('酒店商超服务','养老陪护','医疗辅助','政务接待','科普教育'):
        print(f"{SIDS[i]} {SCENE[i]:<6} {DANGER[i]} 任务{TASK[i]:>4.0f} 适配阈值{Q_ADAPT[i]:>4.0f} "
              f"负载{Q_LOAD[i]:>5.1f} DOF{Q_DOF[i]:>3.0f} 续航{Q_BATT[i]:>3.0f} 精度{Q_PREC[i]:>4.1f} 泛化{Q_GEN[i]:>3.0f}")
