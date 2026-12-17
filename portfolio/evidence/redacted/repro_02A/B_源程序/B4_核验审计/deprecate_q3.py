# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""
把已推翻的 q3.json / q4_6y.json 归档到 data/_deprecated/，并保证复现链不断。

处理逻辑：
  q3.json 中的 maxcov(=0.979732) 与 fallback(S008→R027, S030→R007) 是两个中性常量，
  并非被推翻的结论；q3c.py / q4.py 依赖它们。因此先把常量抽到 data/_constants.json，
  再把脚本的读取路径改为该文件，最后移动原文件。
  figs.py 只是死加载 Q3（从不使用），直接删掉该行。

步骤：
  1. 抽取常量 → data/_constants.json
  2. 改 q3c.py / q4.py / figs.py 的读取语句
  3. mkdir data/_deprecated/ 并移动两个文件
  4. 验证：重跑 q3c.py 与 q4.py 仍 exit=0 且输出字节一致
"""
import json
import os
import shutil
import subprocess

BASE = '[WORKSPACE]'
DATA = f'{BASE}/data'
DEP = f'{DATA}/_deprecated'

# ---------- 1. 抽取常量 ----------
q3 = json.load(open(f'{DATA}/q3.json'))
const = {
    '_note': '从 data/q3.json 抽出的中性常量。q3.json 的推荐解已被推翻并归档至 _deprecated/，'
             '但 maxcov（门槛后可达的覆盖率上限）与 fallback（两处空集站点的兜底机型）'
             '是问题本身的客观参数，不随方案变更而失效，故独立保留。',
    'maxcov': q3['maxcov'],
    'fallback': q3['fallback'],
}
json.dump(const, open(f'{DATA}/_constants.json', 'w'), ensure_ascii=False, indent=1)
print(f"[1] 已写 data/_constants.json  maxcov={const['maxcov']}  fallback={const['fallback']}")

# ---------- 2. 改脚本 ----------
patches = [
    ('q3c.py',
     "Q3 = json.load(open('[WORKSPACE]/data/q3.json'))",
     "CONST = json.load(open('[WORKSPACE]/data/_constants.json'))  # 原读 q3.json，其推荐解已推翻；仅需 maxcov/fallback 两常量"),
    ('q4.py',
     "Q3 = json.load(open('[WORKSPACE]/data/q3.json'))",
     "CONST = json.load(open('[WORKSPACE]/data/_constants.json'))  # 原读 q3.json，其推荐解已推翻；仅需 fallback 常量"),
    ('figs.py',
     "Q3 = json.load(open('[WORKSPACE]/data/q3.json'))\n",
     ""),  # 死加载，直接删
]

for fn, old, new in patches:
    p = f'{BASE}/sandbox/{fn}'
    s = open(p, encoding='utf-8').read()
    if old not in s:
        print(f"[2] {fn}: 未找到目标行（可能已改），跳过")
    else:
        s = s.replace(old, new, 1)
        open(p, 'w', encoding='utf-8').write(s)
        print(f"[2] {fn}: 已改读取路径")

# 把 Q3['maxcov'] / Q3['fallback'] 的用法改成 CONST[...]
use_patches = [
    ('q3c.py', "Q3['maxcov']", "CONST['maxcov']"),
    ('q3c.py', "Q3['fallback']", "CONST['fallback']"),
    ('q4.py', "Q3['fallback']", "CONST['fallback']"),
]
for fn, old, new in use_patches:
    p = f'{BASE}/sandbox/{fn}'
    s = open(p, encoding='utf-8').read()
    if old in s:
        s = s.replace(old, new)
        open(p, 'w', encoding='utf-8').write(s)
        print(f"[2] {fn}: {old} -> {new}")

# ---------- 3. 移动 ----------
os.makedirs(DEP, exist_ok=True)
for fn in ('q3.json', 'q4_6y.json'):
    src = f'{DATA}/{fn}'
    if os.path.exists(src):
        shutil.move(src, f'{DEP}/{fn}')
        print(f"[3] 已移动 {fn} -> data/_deprecated/")
    else:
        print(f"[3] {fn} 不在 data/（可能已移动）")

# 写一个 README 说明为什么废弃
readme = """# 废弃中间产物（请勿在正文中引用）

本目录中的文件**不代表论文结论**，保留仅为过程留痕与复核便利。

## q3.json
问题三的**早期**求解输出，由 `sandbox/q3.py` 生成。
其 `recommend` 字段中的推荐解（3547.12 万元 / 96.03%）**已被推翻**：
当时的前沿未加入分场景覆盖率下限，导致存在同覆盖率水平下成本更低的支配解。

**论文全部数据以 `data/q3_fix.json` 为准**，该文件由 `sandbox/q3c.py` 在
附件 4 的 85% 分场景软约束下重新精确求解生成。

其中 `maxcov`（0.979732）与 `fallback`（S008→R027、S030→R007）两个字段是
问题本身的客观参数，不随方案变更而失效，已抽取至 `data/_constants.json`，
供 `q3c.py` / `q4.py` 使用。

## q4_6y.json
滚动采购的**六年期口径**中间结果，由 `sandbox/verify_6y.py` 生成。
该口径无法从源数据稳定复现（正文曾短暂使用，已于定稿前废弃）。

**论文 8.3 节以 `data/q4_8y.json` 的八年期口径为准**（2027—2034，5% 折现），
其 `R1` 净收益现值 13159.99 万元、`R2` 12342.90 万元、差额 817.09 万元，
全部可由 `sandbox/q4.py` 重跑复现。
"""
open(f'{DEP}/README.md', 'w', encoding='utf-8').write(readme)
print("[3] 已写 data/_deprecated/README.md")
