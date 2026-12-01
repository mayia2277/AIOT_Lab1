
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# =====================================
# 1. 读取1000轮仿真数据
# =====================================

BASE_DIR = Path(__file__).parent
data = pd.read_csv(BASE_DIR / "scores.csv")

print("数据读取成功！")
print("总记录数：", len(data))

# =====================================
# 2. 计算三套方案五项指标的平均值
# =====================================

indicators = [
    "成本得分",
    "便携性得分",
    "续航得分",
    "功能得分",
    "量产得分"
]

radar_data = data.groupby("方案")[indicators].mean()

print("\n三套方案五维指标平均得分：")
print(radar_data.round(2))

# 保存五维指标统计表
radar_data.to_csv(
    BASE_DIR / "radar_data.csv",
    encoding="utf-8-sig"
)

# =====================================
# 3. 设置中文字体
# =====================================

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei"
]
plt.rcParams["axes.unicode_minus"] = False

# =====================================
# 4. 创建雷达图
# =====================================

labels = [
    "成本",
    "便携性",
    "续航",
    "功能",
    "量产"
]

num_vars = len(labels)

# 计算五个维度的角度
angles = np.linspace(
    0, 2 * np.pi, num_vars,
    endpoint=False
).tolist()

# 闭合雷达图
angles += angles[:1]

fig, ax = plt.subplots(
    figsize=(9, 8),
    subplot_kw=dict(polar=True)
)

# 三套方案的显示顺序
scheme_order = [
    "方案A_入门型",
    "方案B_均衡型",
    "方案C_高端型"
]

for scheme in scheme_order:

    values = radar_data.loc[
        scheme, indicators
    ].tolist()

    values += values[:1]

    ax.plot(
        angles,
        values,
        linewidth=2,
        label=scheme
    )

    ax.fill(
        angles,
        values,
        alpha=0.08
    )

# 设置坐标轴
ax.set_xticks(angles[:-1])
ax.set_xticklabels(labels, fontsize=12)

ax.set_ylim(0, 100)
ax.set_yticks([20, 40, 60, 80, 100])
ax.set_yticklabels(
    ["20", "40", "60", "80", "100"],
    fontsize=9
)

ax.set_title(
    "三套产品方案五维能力对比",
    fontsize=16,
    pad=25
)

ax.legend(
    loc="upper right",
    bbox_to_anchor=(1.3, 1.15),
    fontsize=10
)

plt.tight_layout()

# =====================================
# 5. 保存高清图片
# =====================================

plt.savefig(
    BASE_DIR / "radar_chart.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print("\n雷达图生成成功！")
print("图片位置：ABM_simulation/radar_chart.png")
print("统计表位置：ABM_simulation/radar_data.csv")


# =====================================
# 6. 制作三套方案1000轮仿真得分箱线图
# =====================================

# 按方案提取1000轮平均得分
boxplot_data = [
    data[data["方案"] == "方案A_入门型"]["平均得分"],
    data[data["方案"] == "方案B_均衡型"]["平均得分"],
    data[data["方案"] == "方案C_高端型"]["平均得分"]
]

scheme_labels = [
    "A 入门型",
    "B 均衡型",
    "C 高端型"
]

# 创建画布
fig, ax = plt.subplots(figsize=(9, 6))

# 绘制箱线图
box = ax.boxplot(
    boxplot_data,
    tick_labels=scheme_labels,
    patch_artist=True,
    showmeans=True,
    meanline=True
)

# 设置标题与坐标轴
ax.set_title(
    "三套产品方案1000轮仿真得分分布",
    fontsize=16,
    pad=15
)

ax.set_xlabel("产品方案", fontsize=12)
ax.set_ylabel("综合得分", fontsize=12)

# 设置纵轴范围
ax.set_ylim(0, 100)

# 添加网格线
ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.5
)

# 图例：区分中位数和均值
from matplotlib.lines import Line2D

legend_elements = [
    Line2D([0], [0], color="black",
           linewidth=1.5, label="中位数"),
    Line2D([0], [0], color="black",
           linestyle="--", label="均值")
]

ax.legend(handles=legend_elements, loc="upper right")

plt.tight_layout()

# 保存高清图片
plt.savefig(
    BASE_DIR / "boxplot.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print("\n箱线图生成成功！")
print("图片位置：ABM_simulation/boxplot.png")
