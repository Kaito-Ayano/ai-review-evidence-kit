# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
# -*- coding: utf-8 -*-
"""彻底比对 V1 与 V3 附件2 全部单元格（按位置），确定到底改了什么"""
import openpyxl, hashlib
V1='[WORKSPACE]/backup_V1_before_update/附件_V1原版.xlsx'
V3='[WORKSPACE]/附件.xlsx'
def grid(f,sh):
    wb=openpyxl.load_workbook(f,data_only=True)
    return [[c.value for c in r] for r in wb[sh].iter_rows()]

for sh in ['01-附件1产品库','02-附件2站点需求','03-附件3适配矩阵','05-附件4政策参数']:
    a=grid(V1,sh); b=grid(V3,sh)
    nd=0; ex=[]
    for i in range(max(len(a),len(b))):
        ra=a[i] if i<len(a) else []
        rb=b[i] if i<len(b) else []
        for j in range(max(len(ra),len(rb))):
            va=ra[j] if j<len(ra) else None
            vb=rb[j] if j<len(rb) else None
            if va!=vb:
                nd+=1
                if len(ex)<60: ex.append((i+1,j+1,va,vb))
    print('=== %s  差异格数=%d ===' % (sh,nd))
    for e in ex: print('   R%-3d C%-2d  V1=%-28s  V3=%s' % (e[0],e[1],str(e[2])[:28],str(e[3])[:28]))
    print()
