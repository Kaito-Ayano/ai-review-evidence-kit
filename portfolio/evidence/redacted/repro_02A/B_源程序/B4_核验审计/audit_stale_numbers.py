# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""只读：列出正文区所有疑似旧值/新值的行号与上下文，并打印 JSON 权威值。不改文件。"""
import json
import os
import re

ROOT = '[WORKSPACE]'
PAPER = os.path.join(ROOT, 'papers', '具身智能机器人示范应用产品的评价与优化.md')
lines = open(PAPER, encoding='utf-8').read().split('\n')

# 正文区终点：真正的附录标题（行首 ## 附录）
end = len(lines)
for i, ln in enumerate(lines):
    if ln.strip() == '## 附录':
        end = i
        break
print(f'正文区 0..{end-1}（附录自第 {end+1} 行起）')

# ---------- JSON 权威值 ----------
print('\n' + '=' * 72)
print('JSON 权威值（当前 data/，已在更正版数据上重跑）')
q3 = json.load(open(f'{ROOT}/data/q3_fix.json', encoding='utf-8'))
print('  q3 keys:', list(q3.keys()))
rec = q3.get('recommend') or {}
print('  推荐方案:', {k: rec.get(k) for k in
                 ['经济成本', '覆盖率', '台数', '覆盖站数', '替代人力', '节省人工成本',
                  '适配质量', '采购现金', '首年运维']})
if 'front' in q3:
    print('  前沿点数:', len(q3['front']))
    for f in q3['front']:
        print('   ', f.get('覆盖率'), f.get('经济成本'), f.get('台数'), f.get('覆盖站数'))
elif 'pareto' in q3:
    print('  前沿点数:', len(q3['pareto']))
q4 = json.load(open(f'{ROOT}/data/q4.json', encoding='utf-8'))
pl = q4.get('plans', {})
for k, v in pl.items():
    print(f'  {k}: 净现值={v.get("净现值")}')
print('  plan_delta:', q4.get('plan_delta'))
print('  budget:', q4.get('budget'))
q1 = json.load(open(f'{ROOT}/data/q1.json', encoding='utf-8'))
print('  各场景 GSI:')
for d in q1.get('demand', []):
    print('   ', d.get('场景'), d.get('GSI'), '收缩', d.get('收缩率'))
qn = json.load(open(f'{ROOT}/data/q3_nsga.json', encoding='utf-8'))
print('  nsga 顶层键:', list(qn.keys()))
if 'gap' in qn:
    for g in qn['gap']:
        print('   gap:', g)

# ---------- 正文扫描 ----------
TOKENS = ['3370.96', '3372.49', '3269.53', '3271.06', '3274.06', '3275.59',
          '3467.86', '3469.39', '3564.76', '3566.29', '13159.99', '13157.86',
          '12342.90', '12340.77', '817.09', '10021.04', '10019.51',
          '59.76', '59.89', '28.09', '28.10', '90.15', '90.17',
          '2031.85', '2036.33', '144.11', '144.21', '3547', '96.03',
          '0.4032', '0.3881', '0.6226', '0.6208', '0.4013', '0.3996',
          '0.3707', '0.3636', '0.2351', '0.2308', '2.45', '1.13', '0.99', '4.27', '4.13',
          '1.51', '1.52', '0.6924', '0.0653', '3600.7', '3602.2', '229.7', '229.73',
          '3463.33', '3465', '92.37', '2.72']
print('\n' + '=' * 72)
print('正文区出现位置（旧值必须清零，新值应一致）')
for t in TOKENS:
    hits = [i for i in range(end) if t in lines[i]]
    if not hits:
        print(f'  {t:10s} —— 正文区 0 次')
        continue
    print(f'  {t:10s} {len(hits)} 次  行号={[h+1 for h in hits]}')

print('\n' + '=' * 72)
print('旧值残留上下文（逐条）')
STALE = ['3370.96', '3269.53', '3274.06', '3467.86', '3564.76', '13159.99',
         '90.15', '2031.85', '3547', '0.4032', '0.6226', '0.4013', '0.3707',
         '0.2351', '3600.7', '1.13', '4.27']
for t in STALE:
    hits = [i for i in range(end) if t in lines[i]]
    for h in hits:
        print(f'  L{h+1:5d} [{t}] {lines[h].strip()[:150]}')
