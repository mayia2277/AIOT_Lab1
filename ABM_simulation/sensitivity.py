
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from copy import deepcopy
import contextlib
import io

# 导入已有模型，避免重复编写智能体
with contextlib.redirect_stdout(io.StringIO()):
    from model import (
        PRODUCTS,
        consumers,
        evaluate_product,
        competitor,
        supply_chain,
        technology
    )

BASE_DIR = Path(__file__).parent

# =====================================
# 1. 建立四组实验配置
# =====================================

experiments = {
    "基准组": deepcopy(PRODUCTS),
    "B方案降本10%": deepcopy(PRODUCTS),
    "A方案功能提升": deepcopy(PRODUCTS),
    "C方案降本15%": deepcopy(PRODUCTS)
}

experiments["B方案降本10%"][
    "方案B_均衡型"
]["成本"] *= 0.90

experiments["A方案功能提升"][
    "方案A_入门型"
]["功能完整度"] = 0.65

experiments["C方案降本15%"][
    "方案C_高端型"
]["成本"] *= 0.85

# =====================================
# 2. 运行敏感性分析
# =====================================

records = []

for experiment_name, products in experiments.items():

    # 每组使用相同的随机环境序列
    np.random.seed(42)

    print("正在运行：", experiment_name)

    round_scores = {
        name: [] for name in products
    }

    for round_id in range(1000):

        cf = competitor.simulate()
        sf = supply_chain.simulate()
        tf = technology.simulate()

        for name, product in products.items():

            scores = [
                evaluate_product(
                    consumer, product, cf, sf, tf
                )["综合得分"]
                for consumer in consumers
            ]

            round_scores[name].append(
                np.mean(scores)
            )

    for name, scores in round_scores.items():

        records.append({
            "实验": experiment_name,
            "方案": name,
            "平均得分": np.mean(scores),
            "标准差": np.std(scores, ddof=1)
        })

# =====================================
# 3. 整理实验结果
# =====================================

result = pd.DataFrame(records)

comparison = result.pivot(
    index="实验",
    columns="方案",
    values="平均得分"
)

comparison = comparison.reindex(
    list(experiments.keys())
)

print("\n敏感性分析结果：")
print(comparison.round(2).to_string())

result.to_csv(
    BASE_DIR / "sensitivity_results.csv",
    index=False,
    encoding="utf-8-sig"
)

# =====================================
# 4. 绘制敏感性分析对比图
# =====================================

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei"
]
plt.rcParams["axes.unicode_minus"] = False

ax = comparison.plot(
    kind="bar",
    figsize=(11, 6),
    width=0.75
)

ax.set_title("不同设计参数下的方案得分对比")
ax.set_xlabel("实验条件")
ax.set_ylabel("平均综合得分")
ax.set_ylim(0, 100)

ax.legend([
    "A 入门型",
    "B 均衡型",
    "C 高端型"
])

plt.xticks(rotation=0)
ax.grid(axis="y", linestyle="--", alpha=0.3)

for bars in ax.containers:
    ax.bar_label(bars, fmt="%.2f", fontsize=8)

plt.tight_layout()

plt.savefig(
    BASE_DIR / "sensitivity_chart.png",
    dpi=300,
    bbox_inches="tight"
)

print("\n敏感性分析完成！")
plt.show()
