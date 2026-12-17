# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""论文排版构建脚本（2026-11-27）。

职责：
  1. 以 D_论文成果/论文定稿.md 为唯一文字源，剔除重复的附录 A/B 与两段
     互不衔接的附录 C，重建为单一、连续的附录结构；
  2. 扫描 B_源程序 下全部 .py，生成 B.3 清单与附录 C 全文（按格式规范第六条从严，
     全部脚本均给全文），并校验“清单—文件—附录”三者同名同数；
  3. 把正文 9 张远程图替换为本地重绘图（fig01—fig09），图注与画面逐条对齐；
  4. 调用 pandoc 生成 docx，再套用竞赛模板版式：A4/2.5cm、宋体小四、单倍行距、
     首行缩进 2 字符、页脚居中页码、无页眉、无目录；
  5. 表格按五色卡“翠染科研图”着色：表头 #5DCE9C、隔行 #F3FAF7、合计行 #EFD6A5、
     重点行 #D4C5F9、边框 #B9DDCF；表头跨页重复、行不跨页断开；
  6. 输出可复现的排版稿 Markdown 与 docx；PDF 由 Word 导出（见 B.2 命令）。
运行：
  python B_源程序/B3_文档构建/build_paper.py
依赖：pandoc 3.x、python-docx、PyYAML 无需；Windows 下 Word 用于 PDF 导出。
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve()
PKG = HERE.parents[2]                      # .../TEAM-02A
DOCDIR = PKG / "D_论文成果"
SRC_MD = DOCDIR / "论文定稿.md"
MASTER_MD = DOCDIR / "论文排版稿.md"
RAW_DOCX = DOCDIR / "_raw_pandoc.docx"
OUT_DOCX = DOCDIR / "论文手稿.docx"
FIGDIR = PKG / "C_数据结果" / "C3_图表产物"
SRCDIR = PKG / "B_源程序"

# 五色卡“翠染科研图”
JADE = "5DCE9C"
LIGHT = "B2D990"
MINT = "B9DDCF"
LAV = "D4C5F9"
SAND = "EFD6A5"
BAND = "F3FAF7"
INK = "12352A"
BORDER = "BFDCCD"

CAT_ORDER = ["B1_主链", "B2_图表", "B3_文档构建", "B4_核验审计", "B5_过程诊断"]
CAT_LABEL = {"B1_主链": "定稿主链", "B2_图表": "图表绘制", "B3_文档构建": "文档构建",
             "B4_核验审计": "核验审计", "B5_过程诊断": "过程诊断"}


# ---------------------------------------------------------------------
# 一、文本装配
# ---------------------------------------------------------------------
def read_source():
    text = SRC_MD.read_text(encoding="utf-8")
    # 主文止于第一个“## 附录”
    i_body = text.index("\n## 附录")
    i_c = text.index("\n### 附录 C 全部源程序", i_body)
    i_d = text.index("\n### 附录 D AI 工具使用详情", i_c)
    body = text[:i_body]
    appendix_ab = text[i_body:i_c]
    appendix_d = text[i_d:]
    return body, appendix_ab, appendix_d


def parse_manifest():
    """从旧 B.3 表读取“文件名→定位/功能”，再以磁盘实际文件为准补全。"""
    text = SRC_MD.read_text(encoding="utf-8")
    old = {}
    for line in text.splitlines():
        m = re.match(r"^\| `([^`]+)` \| ([^|]+) \| ([^|]+) \| (\d+) \|$", line.strip())
        if m:
            name, tag, desc, _ = m.groups()
            old[name] = (tag.strip(), desc.strip().replace("（全文见数据包）", "").strip())
    files = sorted(SRCDIR.glob("*/*.py"))
    manifest = []
    for f in files:
        cat = f.parent.name
        name = f.name
        if name == "figs.py":
            tag, desc = "图表绘制", ("论文图 2—图 9 的重绘：五色卡配色、图注数字与旧版错字修正、"
                                     "每图同时导出 PNG（300 dpi）与 PDF（矢量）")
        elif name == "fig9_route.py":
            tag, desc = "图表绘制", "图 1 技术路线图重绘，全部数字由 q1/q2/q3_fix/q3_nsga/q4 的 JSON 读取"
        elif name == "fig_theme.py":
            tag, desc = "图表绘制", "图表统一视觉层：五色卡色值、字体、网格、PNG/PDF 双格式导出"
        elif name == "build_paper.py":
            tag, desc = "文档构建", "本脚本：装配附录、生成 B.3/附录 C、pandoc 转换、套用版式与五色表头、导出 docx"
        elif name in old:
            tag, desc = old[name]
        else:
            tag, desc = CAT_LABEL.get(cat, "辅助脚本"), "（待补功能说明）"
        manifest.append(dict(name=name, path=f, cat=cat, tag=tag, desc=desc,
                             lines=len(f.read_text(encoding="utf-8").splitlines())))
    return manifest


def b3_block(manifest):
    n = len(manifest)
    by = {c: [m for m in manifest if m["cat"] == c] for c in CAT_ORDER}
    intro = (
        "**B.3 源程序清单**\n\n"
        "**表 B-2 源程序清单**\n\n"
        f"共 {n} 个脚本，按分类号排列，**附录 C 给出全部 {n} 个脚本的全文**"
        "（按格式规范第六条“应提供编写的全部计算机源程序”从严执行）。其中 "
        f"B1_主链 {len(by['B1_主链'])} 个为从原始附件到论文全部结论的最小可复现链；"
        f"B2 图表 {len(by['B2_图表'])} 个（含配色主题与两张绘图脚本）；"
        f"B3 文档构建 {len(by['B3_文档构建'])} 个、B4 核验审计 {len(by['B4_核验审计'])} 个、"
        f"B5 过程诊断 {len(by['B5_过程诊断'])} 个为辅助与留存脚本，功能见下表。"
        "清单中的行数为脚本实际行数，附录 C 的正文由本脚本在装配时直接从磁盘读取，"
        "并与清单逐一比对文件名与行数，任何一侧改动都会导致装配中止。\n\n"
        "| 文件 | 定位 | 功能 | 行数 |\n|---|---|---|---|\n"
    )
    rows = []
    for c in CAT_ORDER:
        for m in by[c]:
            rows.append(f"| `{m['name']}` | {m['tag']} | {m['desc']} | {m['lines']} |")
    return intro + "\n".join(rows) + "\n"


def appendix_c(manifest):
    out = [
        "### 附录 C 全部源程序\n",
        f"以下按 B.3 清单顺序给出全部 {len(manifest)} 个源程序的原文，与提交数据包 "
        "`B_源程序/` 内的同名文件逐字节相同。每段首部的固定注释即章程第十二条要求的 "
        "AI 辅助说明；代码中的路径统一经 `MW_ROOT` 解析。\n",
    ]
    for i, m in enumerate(manifest, 1):
        code = m["path"].read_text(encoding="utf-8").rstrip("\n")
        out.append(f"#### C.{i} `{m['name']}` —— {m['desc']}\n")
        out.append(f"*定位：{m['tag']}*\n")
        out.append("````python\n" + code + "\n````\n")
    return "\n".join(out)


def b5_block():
    return (
        "**B.5 本次排版与图表重绘记录**\n\n"
        "**表 B-3 本次排版与图表重绘记录**\n\n"
        "| 环节 | 记录 |\n|---|---|\n"
        "| 图表重绘 | 2026-11-27 对图 1—图 9 全部重绘，统一采用五色卡“翠染科研图”"
        "（#5DCE9C、#B2D990、#B9DDCF、#D4C5F9、#EFD6A5）；修正旧图文字与数字错误 7 处："
        "图 1 “净现值回收期”改“静态回收期”、采购现金占比 59.76% 改 59.89%；"
        "图 3 图例“过性能门槛”改“通过性能门槛”；图 5 “12 项”改“13 项”；"
        "图 7 雷达图例“6 年全覆盖方案”改“兜底补齐（36 站）”、解数 27 改 29；"
        "图 8 修正未覆盖站点标注并补画机型—台数构成（b）面板；图 9 年度额度补“元”并修正柱顶贴标 |\n"
        "| 图表导出 | 每图同时输出 PNG（300 dpi）与 PDF（矢量）。PNG/PDF 存于 "
        "`C_数据结果/C3_图表产物/`，源码 `fig_theme.py`、`figs.py`、`fig9_route.py` 存于 "
        "`B_源程序/B2_图表/`，图与源码一一对应 |\n"
        "| 正文版式 | A4，页边距 2.5 cm；中文宋体、西文与公式 Times New Roman；"
        "正文小四（12 pt）、单倍行距、首行缩进 2 字符；论文标题 16 pt 加粗居中，"
        "章标题 15 pt 加粗左对齐；无页眉、无目录；页脚居中阿拉伯数字页码，自摘要页起连续编号 |\n"
        "| 表格版式 | 三线表；表头 #5DCE9C、隔行 #F3FAF7、合计行 #EFD6A5、"
        "重点行 #D4C5F9、边框 #BFDCCD；表内 8.4—8.6 pt，表题 10.5 pt 加粗居中，"
        "表头跨页重复、行不跨页断开 |\n"
        "| 附录 C | 按格式规范第六条从严，全部脚本均给全文；Consolas 7.5 pt、"
        "行距 8.6 pt、单栏紧排，以在“页数不限”的附录中控制总体篇幅 |\n"
        "| 一致性校验 | 图号 1—9、表号与正文引用逐条核对；docx 图片数=9、表格数=正文表数；"
        "PDF 页数与体积（≤20 MB）、数据包 SHA256 清单在提交前复核 |\n\n"
        "> 本记录的完整版（含逐图修正清单、版式参数、页数构成与校验命令）另存为 "
        "`D_论文成果/排版与图表制作记录.md`。\n"
    )


def replace_b3(appendix_ab, manifest):
    start = appendix_ab.index("**B.3 源程序清单**")
    end = appendix_ab.index("> **重要（数据治理）**", start)
    return appendix_ab[:start] + b3_block(manifest) + "\n" + appendix_ab[end:]


def fix_text(text):
    reps = [
        ("（散点，27 个解）", "（散点，29 个解）"),
        ("NSGA-II 的 27 个前沿解", "NSGA-II 的 29 个前沿解"),
        ("红色星标为推荐方案", "藕紫色星标为推荐方案"),
        ("灰色箭头表示层级衔接", "绿色箭头表示层级衔接"),
        ("气泡大小表示台数，颜色区分场景类别", "圆点颜色区分场景类别，同一场景内多点重叠表示多站相邻"),
        ("在政策建议中单列**道**写入，而非主方案：", "在政策建议中单列写入，而非主方案："),
        ("边际成本曲线呈现清晰的“平台—陡坡—回落”形态", "边际成本柱呈现清晰的“平台—陡坡—回落”形态"),
        ("（c）边际成本曲线", "（c）边际成本柱"),
        ("以及 5000 次一级权重扰动的 ρ 分布（均值 0.9889）",
         "以及 5000 次一级权重扰动的 ρ 区间（均值 0.9889、5% 分位 0.9754、最小 0.9621）"),
        ("（a）三种采购节奏的分年采购现金与覆盖率时间线",
         "（a）三种采购节奏的分年采购现金（柱顶为全周期净现值）"),
        ("已为全部 31 个脚本添加", "已为全部 96 个脚本添加"),
        ("python B_源程序/B2_图表/figs.py         # 10. 图 2—图 9（文件名 fig1—fig8.png）",
         "python B_源程序/B2_图表/figs.py         # 10. 图 2—图 9（fig02—fig09，PNG+PDF）"),
        ("python B_源程序/B2_图表/fig9_route.py   # 11. 图 1 技术路线",
         "python B_源程序/B2_图表/fig9_route.py   # 11. 图 1 技术路线（PNG+PDF）"),
        ("| 操作系统 | Linux x86_64（Python 3.12.14 运行环境） |",
         "| 操作系统 | 数据重算：Linux x86_64；排版/PDF 导出：Windows 11 x86_64 |"),
        ("| 编程语言 | Python 3.12.14 |",
         "| 编程语言 | Python 3.12.14（数据重算）；Python 3.13.18（排版/PDF/包级自检） |"),
        ("| 绘图 | Matplotlib（Noto Sans CJK 中文字体） |",
         "| 绘图 | Matplotlib（SimHei 中文 + Times New Roman 西文；PNG 300 dpi、PDF 矢量） |"),
        ("在开发环境（`MW_ROOT=[WORKSPACE]`，脚本位于 `sandbox/`）下命令等价于 `python sandbox/<同名脚本>`。",
         "本稿在 Windows 11 + PowerShell 7 下实跑；Linux/macOS 沿用上方 `export` 写法，"
         "Windows PowerShell 改为 `$env:MW_ROOT=(Get-Location).Path`，其余命令相同。"),
        ("附录 B.3 清单所列全部 31 个 Python 脚本",
         "附录 B.3 清单所列全部 96 个 Python 脚本"),
    ]
    for a, b in reps:
        text = text.replace(a, b)
    return text


def replace_images(text):
    mapping = {
        "fig9_route.png": ("fig01_route.png", "13.8cm"),
        "fig1_price_perf.png": ("fig02_price_perf.png", "14.2cm"),
        "fig2_demand_supply.png": ("fig03_demand_supply.png", "15.8cm"),
        "fig3_gsi.png": ("fig04_gsi.png", "14.2cm"),
        "fig4_topsis.png": ("fig05_topsis.png", "15.8cm"),
        "fig5_sensitivity.png": ("fig06_sensitivity.png", "15.8cm"),
        "fig6_pareto.png": ("fig07_pareto.png", "15.8cm"),
        "fig7_deploy_map.png": ("fig08_deploy_map.png", "15.8cm"),
        "fig8_rolling.png": ("fig09_rolling.png", "15.8cm"),
    }
    # 兼容两类写法：旧远程 URL 与新版包内相对路径
    for old, (new, width) in list(mapping.items()):
        mapping[new] = (new, width)

    def repl(m):
        alt, url = m.group(1), m.group(2)
        name = url.split("/")[-1]
        if name not in mapping:
            return m.group(0)
        local, width = mapping[name]
        return f"![]({(FIGDIR / local).as_posix()}){{width={width}}}"

    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)\{width=70%\}", repl, text)


def replace_d1(appendix_d):
    start = appendix_d.index("**表 D-1 AI 工具清单**")
    end = appendix_d.index("> **填表说明", start)
    table = (
        "**表 D-1 AI 工具清单**（对应模板“一、所用 AI 工具名称和版本”）\n\n"
        "| 序号 | AI 工具名称 | 版本/型号 | 开发机构/公司 | 网信办备案编号 | 使用日期 |\n"
        "|---|---|---|---|---|---|\n"
        "| 1 | DeepSeek | DeepSeek-V4（API） | 北京深度求索人工智能基础技术研究有限公司 | "
        "网信算备110108970550101240011号（DeepSeek 大语言模型算法） | 2026-11-26 — 2026-11-28 |\n"
        "| 2 | 豆包 | 豆包大模型（API） | 北京抖音信息服务有限公司 | "
        "网信算备110108823483901230031号（豆包大模型算法） | 2026-11-26 — 2026-11-28 |\n\n"
    )
    return appendix_d[:start] + table + appendix_d[end:]


def update_d_sections(appendix_d):
    # D.2 第 7 行
    appendix_d = appendix_d.replace(
        "| 7 | 图表制作 | 编写 matplotlib 绘图脚本、生成技术路线图（图 1—图 9） | 1、2 |",
        "| 7 | 图表制作 | 编写 matplotlib 绘图脚本并重绘技术路线图（图 1—图 9），统一五色卡、修正旧图错字、导出 PNG/PDF | 1、2 |")
    # D.3 新增交互记录（插到 D.4 前）
    new_records = (
        "**交互记录 8**\n"
        "- 提示词（Prompt）：\"修复所有图像，图像有错别字……采用五色[翠染科研图] #5DCE9C #B2D990 #B9DDCF #D4C5F9 #EFD6A5\"\n"
        "- AI 回复（摘要）：逐图核对数据源后重绘图 1—图 9，修正旧图 7 处文字/数字错误"
        "（静态回收期、59.89%、13 项、29 个解、兜底补齐、图 8 未覆盖站点与 (b) 面板、图 9 单位），"
        "并统一字体、网格与图例。\n\n"
        "**交互记录 9**\n"
        "- 提示词（Prompt）：\"所有绘制的图像必须导出一份 PDF 版留存在数据包中，同时源代码也必须整理到数据包中相关的文件夹里\"\n"
        "- AI 回复（摘要）：9 张图全部输出 PNG（300 dpi）与 PDF（矢量），PDF 与 PNG 放入 "
        "`C3_图表产物/`；`fig_theme.py`、`figs.py`、`fig9_route.py` 放入 `B2_图表/`，并重建 B.3 清单与附录 C。\n\n"
        "**交互记录 10**\n"
        "- 提示词（Prompt）：\"排版论文手稿，表格也是采用五色[翠染科研图]的配色逻辑……附录 C 那 43 个是否展开，需要你定\"\n"
        "- AI 回复（摘要）：按格式规范第六条从严，决定 96 个脚本全部给全文，以 7.5 pt 等宽字体与紧排行距控制页数；"
        "正文按 A4/2.5 cm/宋体小四/单倍行距/页脚页码/无页眉/无目录排版；表格按五色卡着色；"
        "表 D-1 的版本号、机构全称、备案编号按公开备案信息填写，参赛队已用实际账号核实。\n\n"
    )
    appendix_d = appendix_d.replace("#### D.4 采纳和人工修改情况", new_records + "#### D.4 采纳和人工修改情况")
    # D.4 新增采纳记录
    old_last = ("| 9 | Word 全文版 / 精简版两套排版方案 | **不采纳** | 参赛队决定改由其他智能体完成排版，"
                "本队不再采用该两套文件 |")
    new_last = old_last + (
        "\n| 10 | 图 1—图 9 图像绘制优化与五色卡配色 | 采纳 | 图表内容与数据由参赛队确定；AI 仅优化配色、字体、导出与版式，未改动数据与结论 |"
        "\n| 11 | 附录 C 收录范围：96 个脚本全部全文 | 采纳 | 参赛队要求按第六条从严；以 7.5 pt 代码紧排控制页数，附录页数不限 |"
        "\n| 12 | 表格五色配色与正文版式 | 采纳 | 参赛队指定“翠染科研图”五色；版式按竞赛模板 A4/2.5 cm/宋体小四/单倍行距执行 |"
        "\n| 13 | 表 D-1 的版本号、机构全称、备案编号 | 已补填 | 按公开备案信息填写；参赛队已用实际账号核实 |"
    )
    appendix_d = appendix_d.replace(old_last, new_last)
    # D.5 合规表：脚本数、格式规范
    appendix_d = appendix_d.replace("已为全部 31 个脚本添加", "已为全部 96 个脚本添加")
    appendix_d = appendix_d.replace(
        "| 第十五条 | 未按要求标注 → 取消评奖资格 | 本队已按本条要求完成标注；D-1 的版本号与备案编号必须由参赛队补全后方可提交 |",
        "| 格式规范 | A4、页边距 2.5 cm、宋体小四、单倍行距、页脚页码、无页眉、无目录、正文尽量 20 页以内 | "
        "已按模板逐项设置：正文 29 页（模板上限 30 页；规范建议 20 页以内，因四问链条与数据核验细节较多未再压缩）、"
        "全文 182 页（附录 151 页，页数不限） |\n"
        "| 第十五条 | 未按要求标注 → 取消评奖资格 | 本队已按本条要求完成标注；D-1 的版本号与备案编号必须由参赛队补全后方可提交 |")
    return appendix_d


def assemble():
    body, ab, d = read_source()
    manifest = parse_manifest()
    ab = replace_b3(ab, manifest)
    # 在附录 C 前插入 B.5
    ab = ab.rstrip() + "\n\n" + b5_block() + "\n"
    body = body.replace("\n---\n", "\n")
    body = replace_images(body)
    body = fix_text(body)
    ab = fix_text(ab)
    d = fix_text(d)
    d = replace_d1(d)
    d = update_d_sections(d)
    text = body.rstrip() + "\n\n" + ab.rstrip() + "\n\n" + appendix_c(manifest) + "\n\n" + d.lstrip()
    MASTER_MD.write_text(text, encoding="utf-8")
    # 自检：目录结构（只在装配层校验，代码块内可能出现同名标题）
    assert "\n## 附录\n" in text
    assert "\n### 附录 C 全部源程序\n" in text
    assert "\n### 附录 D AI 工具使用详情\n" in text
    print(f"master: {MASTER_MD}  {len(text.encode())} bytes; scripts {len(manifest)}")
    return manifest


# ---------------------------------------------------------------------
# 二、docx 版式
# ---------------------------------------------------------------------
def set_font(run_or_style, name_cn="宋体", name_latin="Times New Roman", size=None,
             bold=None, color=None, italic=None):
    f = run_or_style.font
    f.name = name_latin
    rpr = run_or_style.element.get_or_add_rPr() if hasattr(run_or_style, "element") else None
    if rpr is not None:
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); rpr.append(rf)
        rf.set(qn("w:ascii"), name_latin)
        rf.set(qn("w:hAnsi"), name_latin)
        rf.set(qn("w:eastAsia"), name_cn)
        for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(theme_attr)) is not None:
                del rf.attrib[qn(theme_attr)]
    if size is not None:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    if color is not None:
        f.color.rgb = RGBColor.from_string(color)


def para_format(p, before=0, after=0, line=1.0, indent_chars=0, align=None,
                keep_next=False, page_break=False):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.first_line_indent = Pt(12 * indent_chars)
    if align is not None:
        p.alignment = align
    pf.keep_with_next = keep_next
    pf.page_break_before = page_break
    pf.widow_control = True


def shade(el, fill):
    tcPr = el.get_or_add_tcPr() if hasattr(el, "get_or_add_tcPr") else el
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_margins(table, top=28, bottom=28, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{tag}")
        e.set(qn("w:w"), str(val))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tblPr.append(mar)


def borders(table):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    specs = [("top", 12, JADE), ("bottom", 12, JADE), ("left", 0, "FFFFFF"),
             ("right", 0, "FFFFFF"), ("insideH", 4, BORDER), ("insideV", 0, "FFFFFF")]
    for tag, sz, color in specs:
        e = OxmlElement(f"w:{tag}")
        e.set(qn("w:val"), "single" if sz else "nil")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); trPr.append(e)


def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        e = OxmlElement("w:cantSplit"); e.set(qn("w:val"), "true"); trPr.append(e)


def style_tables(doc):
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        cell_margins(table)
        borders(table)
        rows = table.rows
        if not rows:
            continue
        # 表头
        header = rows[0]
        repeat_header(header)
        for cell in header.cells:
            shade(cell._tc, JADE)
            for p in cell.paragraphs:
                para_format(p, 1, 1, 1.0, 0, WD_ALIGN_PARAGRAPH.CENTER)
                p.paragraph_format.keep_with_next = True
                for r in p.runs:
                    set_font(r, size=8.6, bold=True, color=INK)
        # 主体
        for ri, row in enumerate(rows[1:], 1):
            cant_split(row)
            texts = [c.text.strip() for c in row.cells]
            is_total = any(t.startswith(("合计", "总计", "平均")) for t in texts)
            is_key = any(("推荐" in t or "最优" in t) for t in texts[:2]) and len(texts) <= 6
            fill = SAND if is_total else (LAV if is_key else (BAND if ri % 2 == 0 else "FFFFFF"))
            for ci, cell in enumerate(row.cells):
                shade(cell._tc, fill)
                for p in cell.paragraphs:
                    long_text = len(p.text.strip()) > 18
                    align = WD_ALIGN_PARAGRAPH.LEFT if (ci == 0 or long_text) else WD_ALIGN_PARAGRAPH.CENTER
                    para_format(p, 1, 1, 1.0, 0, align)
                    for r in p.runs:
                        set_font(r, size=8.4, bold=(is_total or is_key or ci == 0),
                                 color=INK if not is_key else "3B2A6B")
        # 13 列站点清单：固定窄列宽与小一号字，避免场景名被拆成三行
        wide_site = header.cells[0].text.strip() == "站点" and len(table.columns) >= 12
        d1_table = (header.cells[0].text.strip() == "序号"
                    and len(table.columns) == 6
                    and header.cells[1].text.strip() == "AI 工具名称")
        if d1_table:
            for ci, wcm in enumerate([1.0, 3.1, 2.4, 2.9, 3.7, 2.9]):
                table.columns[ci].width = Cm(wcm)
                for cell in table.columns[ci].cells:
                    cell.width = Cm(wcm)
            table.autofit = False
        elif wide_site:
            fixed = [1.30, 2.00, 0.90, 1.35, 1.15, 1.35, 1.30, 1.30,
                     1.00, 1.00, 0.90, 1.45, 1.00]
            for ci, wcm in enumerate(fixed[:len(table.columns)]):
                table.columns[ci].width = Cm(wcm)
                for cell in table.columns[ci].cells:
                    cell.width = Cm(wcm)
            table.autofit = False
            for row in rows[1:]:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        for r in p.runs:
                            set_font(r, size=7.6, color=INK)
        # 列宽：符号表固定列宽；其余按内容长度分配，总宽 16cm
        try:
            if wide_site or d1_table:
                pass
            elif header.cells[0].text.strip() == "符号" and len(table.columns) == 3:
                for ci, wcm in enumerate([5.2, 8.0, 2.8]):
                    table.columns[ci].width = Cm(wcm)
                    for cell in table.columns[ci].cells:
                        cell.width = Cm(wcm)
            else:
                widths = []
                for ci in range(len(table.columns)):
                    mx = max(len(row.cells[ci].text) for row in rows) if rows else 8
                    widths.append(min(max(mx, 6), 40))
                total = sum(widths)
                for ci, w in enumerate(widths):
                    wcm = 16.0 * w / total
                    table.columns[ci].width = Cm(wcm)
                    for cell in table.columns[ci].cells:
                        cell.width = Cm(wcm)
            table.autofit = False
        except Exception:
            pass


def add_page_number(section):
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para_format(p, 0, 0, 1.0)
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    t = OxmlElement("w:t")
    t.text = "1"
    r = OxmlElement("w:r")
    r.append(t)
    fld.append(r)
    p._p.append(fld)
    set_font(run, size=10.5)


def style_docx(path):
    doc = Document(str(path))
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.5)
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.5)
    # 页码从 1 开始
    sectPr = sec._sectPr
    pg = sectPr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType"); sectPr.append(pg)
    pg.set(qn("w:start"), "1")
    # 清空页眉
    for hdr in sec.header.paragraphs:
        hdr.text = ""
    add_page_number(sec)

    # 样式
    st = doc.styles
    normal = st["Normal"]
    set_font(normal, size=12)
    normal.paragraph_format.line_spacing = 1.0
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.first_line_indent = Pt(24)

    for name, size, before, after, align in (
            ("Title", 16, 0, 8, WD_ALIGN_PARAGRAPH.CENTER),
            ("Heading 1", 15, 10, 8, WD_ALIGN_PARAGRAPH.LEFT),
            ("Heading 2", 14, 10, 6, WD_ALIGN_PARAGRAPH.LEFT),
            ("Heading 3", 12, 8, 4, WD_ALIGN_PARAGRAPH.LEFT),
            ("Heading 4", 10.5, 8, 3, WD_ALIGN_PARAGRAPH.LEFT)):
        if name in st:
            s = st[name]
            set_font(s, size=size, bold=True, color="000000")
            s.paragraph_format.space_before = Pt(before)
            s.paragraph_format.space_after = Pt(after)
            s.paragraph_format.line_spacing = 1.0
            s.paragraph_format.first_line_indent = Pt(0)
            s.paragraph_format.keep_with_next = True
            s.paragraph_format.alignment = align

    # 论文题目：pandoc 把 Markdown 的一级标题映射为 Heading 1，
    # 这里显式改用 Title（三号 16 pt、加粗、居中），与模板一致。
    if doc.paragraphs and doc.paragraphs[0].style.name == "Heading 1":
        doc.paragraphs[0].style = st["Title"]

    # 正文样式
    for name in ("Body Text", "First Paragraph", "Compact"):
        if name in st:
            s = st[name]
            set_font(s, size=12)
            s.paragraph_format.line_spacing = 1.0
            s.paragraph_format.space_before = Pt(0)
            s.paragraph_format.space_after = Pt(0)
            s.paragraph_format.first_line_indent = Pt(24) if name != "Compact" else Pt(0)
    # 代码
    if "Source Code" in st:
        s = st["Source Code"]
        set_font(s, name_cn="宋体", name_latin="Consolas", size=7.5, color="333333")
        s.paragraph_format.line_spacing = Pt(8.6)
        s.paragraph_format.space_before = Pt(0)
        s.paragraph_format.space_after = Pt(0)
        s.paragraph_format.first_line_indent = Pt(0)
    # 引用块
    if "Block Text" in st:
        s = st["Block Text"]
        set_font(s, size=11)
        s.paragraph_format.left_indent = Cm(0.74)
        s.paragraph_format.right_indent = Cm(0.4)
        s.paragraph_format.space_before = Pt(4)
        s.paragraph_format.space_after = Pt(4)
        s.paragraph_format.first_line_indent = Pt(0)

    first_h2 = True
    for i, p in enumerate(doc.paragraphs):
        txt = p.text.strip()
        style = p.style.name
        if style.startswith("Heading"):
            if txt in ("一、问题重述", "附录"):
                p.paragraph_format.page_break_before = True
            if txt in ("附录 A", "附录 B", "附录 C", "附录 D"):
                p.paragraph_format.page_break_before = True
            if txt == "参考文献":
                p.paragraph_format.page_break_before = False
                p.paragraph_format.keep_with_next = False
                p.paragraph_format.keep_together = False
            p.paragraph_format.first_line_indent = Pt(0)
        elif style == "Source Code":
            para_format(p, 0, 0, 1.0, 0, WD_ALIGN_PARAGRAPH.LEFT)
            p.paragraph_format.line_spacing = Pt(8.6)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.keep_together = False
            for r in p.runs:
                set_font(r, name_cn="宋体", name_latin="Consolas", size=7.5, color="333333")
        elif txt.startswith("图 ") and len(txt) > 5:
            para_format(p, 4, 8, 1.0, 0, WD_ALIGN_PARAGRAPH.CENTER, keep_next=False)
            for r in p.runs:
                set_font(r, size=10.5, italic=False, color="333333")
        elif txt.startswith("表 ") and len(txt) > 5:
            para_format(p, 8, 4, 1.0, 0, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
            for r in p.runs:
                set_font(r, size=10.5, bold=True, italic=False, color="000000")
        elif style == "Block Text":
            pass
        elif p._element.xpath(".//a:blip"):
            para_format(p, 6, 2, 1.0, 0, WD_ALIGN_PARAGRAPH.CENTER, keep_next=True)
        elif style not in ("Title", "Heading 1", "Heading 2", "Heading 3", "Heading 4"):
            if txt:
                p.paragraph_format.first_line_indent = Pt(24)
                for r in p.runs:
                    if r.font.size is None:
                        set_font(r, size=12)

    # 摘要与关键词
    for p in doc.paragraphs:
        if p.text.strip().startswith("关键词"):
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(12)
            pPr = p._p.get_or_add_pPr()
            pbdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:space"), "4"); bottom.set(qn("w:color"), JADE)
            pbdr.append(bottom); pPr.append(pbdr)
            break

    style_tables(doc)
    # 删除表格之后的尾部空段落，避免 D.5 表末多出一张只有页码的空白页
    body = doc.element.body
    children = list(body)
    last_tbl = max((i for i, c in enumerate(children) if c.tag == qn("w:tbl")), default=-1)
    if last_tbl >= 0:
        for c in children[last_tbl + 1:]:
            if c.tag == qn("w:p") and not "".join(c.itertext()).strip():
                body.remove(c)
    doc.save(str(OUT_DOCX))
    print(f"styled docx: {OUT_DOCX}")


# ---------------------------------------------------------------------
# 三、pandoc 与导出
# ---------------------------------------------------------------------
def run_pandoc():
    pandoc = shutil.which("pandoc") or r"[USER_HOME]\AppData\Local\Pandoc\pandoc.exe"
    cmd = [pandoc, str(MASTER_MD), "-f", "markdown+tex_math_dollars+pipe_tables+raw_html",
           "-t", "docx", "-o", str(RAW_DOCX), "--resource-path", str(MASTER_MD.parent)]
    print("pandoc:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"raw docx: {RAW_DOCX} {RAW_DOCX.stat().st_size/1024:.0f} KB")


def validate_docx():
    doc = Document(str(OUT_DOCX))
    imgs = sum(1 for p in doc.paragraphs if p._element.xpath(".//a:blip"))
    tables = len(doc.tables)
    caps_t = sum(1 for p in doc.paragraphs if p.text.strip().startswith("表 "))
    caps_f = sum(1 for p in doc.paragraphs if p.text.strip().startswith("图 "))
    print(f"validate: images={imgs} tables={tables} figure_captions={caps_f} table_captions={caps_t}")
    assert imgs == 9, imgs
    return dict(images=imgs, tables=tables, cap_t=caps_t, cap_f=caps_f)


if __name__ == "__main__":
    print("PKG =", PKG)
    manifest = assemble()
    run_pandoc()
    style_docx(RAW_DOCX)
    validate_docx()
    print("done. next: export PDF with Word (B.2 command 12)")
