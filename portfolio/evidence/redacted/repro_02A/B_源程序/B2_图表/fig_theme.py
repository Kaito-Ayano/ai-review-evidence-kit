# 本程序及代码是在AI工具辅助下完成的。
# AI工具名称: DeepSeek、豆包
# 版本/型号: DeepSeek-V4（API）；豆包大模型（API）
# 开发机构/公司: 北京深度求索人工智能基础技术研究有限公司；北京抖音信息服务有限公司
# 版本发布日期: 2026-04-24（DeepSeek-V4 发布）；2026-06-23（豆包大模型 API 版本发布）
"""论文图表统一视觉层：五色卡“翠染科研图”配色、字体、网格与导出。

配色卡（本队整理）：
  翠绿 #5DCE9C / 嫩绿 #B2D990 / 薄荷 #B9DDCF / 藕紫 #D4C5F9 / 米金 #EFD6A5
本模块只负责视觉，不生成任何数据；所有数值由调用方从 data/*.json 读取。
导出同时写 PNG（300 dpi，供 Word 预览）与 PDF（矢量，供印刷与归档）。
"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

JADE = "#5DCE9C"      # 翠绿：主数据、主方案、正向
LIGHT = "#B2D990"     # 嫩绿：次级数据
MINT = "#B9DDCF"      # 薄荷：底色、对照、辅助
LAV = "#D4C5F9"       # 藕紫：特种/推荐/强调
SAND = "#EFD6A5"      # 米金：总量、警示、注释底
INK = "#20302A"       # 正文墨色
GRID = "#DCE8E2"      # 网格
JADE_D = "#2F8F68"    # 翠绿深色（描边/箭头）
LAV_D = "#8A6FD1"     # 藕紫深色
SAND_D = "#C39A45"    # 米金深色
GREY = "#6B7A74"

PALETTE = [JADE, LIGHT, MINT, LAV, SAND]

# 聚类层：三档绿色表示价格—性能梯度，藕紫留给“特种专用”
CLUSTER = {
    "旗舰型": JADE,
    "性价比主力": LIGHT,
    "经济机动型": MINT,
    "特种专用": LAV,
}

# 七类场景：五色卡 + 两个同色系深色，保证散点可区分
SCENE = {
    "工业巡检": JADE_D,
    "酒店商超服务": JADE,
    "养老陪护": LIGHT,
    "医疗辅助": MINT,
    "政务接待": SAND,
    "应急救援": LAV_D,
    "科普教育": LAV,
}

# 指标显示名：图内短标签，与正文/表格用词一致
LABEL = {
    "自由度": "自由度(DOF)",
    "负载": "额定负载(kg)",
    "速度": "移动速度(m/s)",
    "续航": "续航(h)",
    "精度": "重复定位精度(mm)",
    "泛化": "智能泛化评分",
    "单价": "单价(万元/台)",
    "年运维": "年运维(万元/台·年)",
    "质保": "质保年限(年)",
    "场景适配分": "场景适配分",
    "任务可达率": "任务可达率",
    "安全合规": "安全合规",
    "TRL成熟度": "TRL 成熟度",
}


def apply_theme():
    """设置全局字体与坐标轴风格；缺字体时回退到系统黑体。"""
    names = {f.name for f in fm.fontManager.ttflist}
    latin = "Times New Roman" if "Times New Roman" in names else "DejaVu Serif"
    cjk = next((n for n in ("SimHei", "Microsoft YaHei", "Noto Sans SC") if n in names), "DejaVu Sans")
    plt.rcParams.update({
        "font.family": [latin, cjk],
        "font.size": 9,
        "axes.unicode_minus": False,
        "axes.edgecolor": GREY,
        "axes.linewidth": 0.8,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "grid.linestyle": ":",
        "legend.frameon": False,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.dpi": 300,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


def style_axes(ax, grid_axis="y"):
    """统一去掉上/右边框，仅保留浅色主网格。"""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid_axis:
        ax.grid(axis=grid_axis, alpha=1.0)
        ax.set_axisbelow(True)


def save(fig, stem, outdir=None):
    """同时导出 PNG 与 PDF，文件名不含扩展名。"""
    outdir = Path(outdir or os.environ.get("FIG_DIR", "figures"))
    outdir.mkdir(parents=True, exist_ok=True)
    png = outdir / f"{stem}.png"
    pdf = outdir / f"{stem}.pdf"
    fig.savefig(png, bbox_inches="tight", pad_inches=0.06)
    fig.savefig(pdf, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print(f"  saved {png.name} / {pdf.name}")
    return png, pdf


def percent(x, digits=2):
    return f"{100 * x:.{digits}f}%"


def wan(x, digits=2):
    return f"{x:,.{digits}f}"


def panel_title(ax, text):
    ax.set_title(text, fontsize=9.5, color=INK, pad=7, loc="left")
