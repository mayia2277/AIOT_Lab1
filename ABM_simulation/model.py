
# ==========================================
# Lab1：ESP32多模态随身设备 ABM 仿真
# 第一部分：基础环境与产品方案定义
# ==========================================

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# 1. 固定随机种子，保证实验结果可复现
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# 2. 仿真基本参数
SIMULATION_ROUNDS = 1000
CONSUMERS_PER_ROUND = 500

# 3. 定义产品方案
PRODUCTS = {
    "方案A_入门型": {
        "主控": "ESP32-S3",
        "语音输入": 1,
        "音频输出": 0,
        "图像采集": 0,
        "运动感知": 1,
        "显示交互": 1,
        "无线通信": 1,
        "成本": 67.90,
        "便携性": 0.90,
        "续航能力": 0.90,
        "功能完整度": 0.45,
        "量产可行性": 0.90
    },

    "方案B_均衡型": {
        "主控": "ESP32-S3",
        "语音输入": 1,
        "音频输出": 1,
        "图像采集": 1,
        "运动感知": 1,
        "显示交互": 1,
        "无线通信": 1,
        "成本": 112.25,
        "便携性": 0.75,
        "续航能力": 0.75,
        "功能完整度": 0.90,
        "量产可行性": 0.80
    },

    "方案C_高端型": {
        "主控": "ESP32-S3",
        "语音输入": 1,
        "音频输出": 1,
        "图像采集": 1,
        "运动感知": 1,
        "显示交互": 1,
        "无线通信": 1,
        "成本": 169.63,
        "便携性": 0.60,
        "续航能力": 0.55,
        "功能完整度": 1.00,
        "量产可行性": 0.65
    }
}

# 4. 检查方案配置
print("ABM模型基础环境初始化成功！")
print("仿真轮次：", SIMULATION_ROUNDS)
print("每轮消费者数量：", CONSUMERS_PER_ROUND)

print("\n三套产品方案：")

for name, config in PRODUCTS.items():
    print(name)
    print("主控芯片：", config["主控"])
    print("功能完整度：", config["功能完整度"])
    print("-" * 30)


# ==========================================
# 第二部分：消费者智能体 Consumer Agent
# ==========================================

class ConsumerAgent:

    def __init__(self, consumer_id, budget, preferences):
        self.consumer_id = consumer_id
        self.budget = budget
        self.preferences = preferences

    def show_info(self):
        return {
            "消费者编号": self.consumer_id,
            "购买预算": round(self.budget, 2),
            "成本偏好": round(self.preferences[0], 3),
            "便携性偏好": round(self.preferences[1], 3),
            "续航偏好": round(self.preferences[2], 3),
            "功能偏好": round(self.preferences[3], 3),
            "量产偏好": round(self.preferences[4], 3)
        }


# 1. 设置消费者偏好的中心权重
PREFERENCE_CENTER = np.array([
    0.20,  # 成本
    0.25,  # 便携性
    0.25,  # 续航
    0.20,  # 功能
    0.10   # 量产可行性
])

# 2. 设置偏好差异程度
PREFERENCE_CONCENTRATION = 60

# 3. 设置消费者预算参数
BUDGET_MEDIAN = 120
BUDGET_SIGMA = 0.18


# 4. 创建消费者群体
def create_consumers(number):

    # 为每名消费者生成不同的偏好权重
    preferences = np.random.dirichlet(
        PREFERENCE_CENTER * PREFERENCE_CONCENTRATION,
        size=number
    )

    # 为每名消费者生成不同的购买预算
    budgets = np.random.lognormal(
        mean=np.log(BUDGET_MEDIAN),
        sigma=BUDGET_SIGMA,
        size=number
    )

    consumers = []

    for i in range(number):
        consumer = ConsumerAgent(
            consumer_id=i + 1,
            budget=budgets[i],
            preferences=preferences[i]
        )

        consumers.append(consumer)

    return consumers


# 5. 创建500名消费者并检查
consumers = create_consumers(CONSUMERS_PER_ROUND)

print("\n消费者智能体创建成功！")
print("消费者数量：", len(consumers))

print("\n前5名消费者的信息：")

for consumer in consumers[:5]:
    print(consumer.show_info())

# 6. 统计消费者预算
all_budgets = [c.budget for c in consumers]

print("\n消费者预算统计：")
print("平均预算：", round(np.mean(all_budgets), 2), "元")
print("最低预算：", round(np.min(all_budgets), 2), "元")
print("最高预算：", round(np.max(all_budgets), 2), "元")


# ==========================================
# 第三部分：竞品、供应链和技术智能体
# ==========================================

# 1. 竞品智能体
class CompetitorAgent:

    def __init__(self, price_fluctuation=0.10):
        self.price_fluctuation = price_fluctuation

    def simulate(self):
        # 模拟市场竞争导致的价格变化
        return np.random.uniform(
            1 - self.price_fluctuation,
            1 + self.price_fluctuation
        )


# 2. 供应链智能体
class SupplyChainAgent:

    def __init__(self, cost_fluctuation=0.10):
        self.cost_fluctuation = cost_fluctuation

    def simulate(self):
        # 模拟元器件采购成本变化
        return np.random.uniform(
            1 - self.cost_fluctuation,
            1 + self.cost_fluctuation
        )


# 3. 技术智能体
class TechnologyAgent:

    def __init__(self, performance_fluctuation=0.10):
        self.performance_fluctuation = performance_fluctuation

    def simulate(self):
        # 模拟技术性能的随机变化
        return np.random.uniform(
            1 - self.performance_fluctuation,
            1 + self.performance_fluctuation
        )


# 4. 创建三个智能体
competitor = CompetitorAgent()
supply_chain = SupplyChainAgent()
technology = TechnologyAgent()


# 5. 测试三个智能体
print("\n三类环境智能体创建成功！")

print("竞品价格变化系数：",
      round(competitor.simulate(), 3))

print("供应链成本变化系数：",
      round(supply_chain.simulate(), 3))

print("技术性能变化系数：",
      round(technology.simulate(), 3))


# ==========================================
# 第四部分：消费者对产品进行综合评分
# ==========================================

# 市场竞品参考价格（暂定模型假设，单位：元）
MARKET_REFERENCE_PRICE = 120.0


# 1. 限制得分在0到1之间
def normalize_score(value):
    return max(0.0, min(1.0, value))


# 2. 计算单个消费者对单个产品的评分
def evaluate_product(consumer, product,
                     competitor_factor,
                     supply_factor,
                     technology_factor):

    # 获取产品实际成本（考虑供应链波动）
    effective_cost = product["成本"] * supply_factor

    # 计算成本得分：同时考虑个人预算和市场竞争价格
    budget_score = min(
        1.0,
        consumer.budget / effective_cost
    )

    market_price = MARKET_REFERENCE_PRICE * competitor_factor

    market_score = min(
        1.0,
        market_price / effective_cost
    )

    cost_score = (
        0.5 * budget_score +
        0.5 * market_score
    )

    # 计算便携性得分
    portability_score = product["便携性"]

    # 计算续航得分
    battery_score = product["续航能力"]

    # 计算功能得分（考虑技术环境变化）
    function_score = normalize_score(
        product["功能完整度"] * technology_factor
    )

    # 计算量产可行性得分（考虑供应链稳定性）
    production_score = normalize_score(
        product["量产可行性"] *
        (1 - abs(supply_factor - 1))
    )

    # 汇总五项指标
    indicators = np.array([
        cost_score,
        portability_score,
        battery_score,
        function_score,
        production_score
    ])

    # 根据消费者个人偏好进行加权评分
    final_score = np.dot(
        consumer.preferences,
        indicators
    ) * 100

    return {
        "成本得分": round(cost_score * 100, 2),
        "便携性得分": round(portability_score * 100, 2),
        "续航得分": round(battery_score * 100, 2),
        "功能得分": round(function_score * 100, 2),
        "量产得分": round(production_score * 100, 2),
        "综合得分": round(final_score, 2)
    }


# 3. 使用同一组环境参数测试三套方案
test_competitor_factor = competitor.simulate()
test_supply_factor = supply_chain.simulate()
test_technology_factor = technology.simulate()


# 4. 让第一名消费者评价三套产品
print("\n消费者产品评价测试")
print("消费者编号：", consumers[0].consumer_id)
print("消费者预算：", round(consumers[0].budget, 2), "元")

for product_name, product_info in PRODUCTS.items():

    result = evaluate_product(
        consumers[0],
        product_info,
        test_competitor_factor,
        test_supply_factor,
        test_technology_factor
    )

    print("\n", product_name)
    print(result)


# ==========================================
# 第五部分：1000轮ABM仿真
# ==========================================

print("\n开始进行1000轮ABM仿真...")

# 保存每一轮的仿真结果
simulation_records = []

# 开始1000轮循环
for round_id in range(1, SIMULATION_ROUNDS + 1):

    # 每轮重新生成外部环境状态
    competitor_factor = competitor.simulate()
    supply_factor = supply_chain.simulate()
    technology_factor = technology.simulate()

    # 分别计算三套产品的消费者评价
    for product_name, product_info in PRODUCTS.items():

        consumer_scores = []

        # 500名消费者分别评价当前产品
        for consumer in consumers:

            result = evaluate_product(
                consumer,
                product_info,
                competitor_factor,
                supply_factor,
                technology_factor
            )

            consumer_scores.append(result)

        # 计算本轮500名消费者的平均得分
        avg_score = np.mean([
            item["综合得分"] for item in consumer_scores
        ])

        # 计算本轮得分标准差
        std_score = np.std([
            item["综合得分"] for item in consumer_scores
        ])

        # 记录本轮结果
        simulation_records.append({
            "轮次": round_id,
            "方案": product_name,
            "平均得分": avg_score,
            "标准差": std_score,
            "成本得分": np.mean([
                item["成本得分"] for item in consumer_scores
            ]),
            "便携性得分": np.mean([
                item["便携性得分"] for item in consumer_scores
            ]),
            "续航得分": np.mean([
                item["续航得分"] for item in consumer_scores
            ]),
            "功能得分": np.mean([
                item["功能得分"] for item in consumer_scores
            ]),
            "量产得分": np.mean([
                item["量产得分"] for item in consumer_scores
            ])
        })


# 转换为DataFrame
scores_df = pd.DataFrame(simulation_records)

# 保存原始仿真结果
scores_df.to_csv(
    "ABM_simulation/scores.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n1000轮仿真完成！")
print("总仿真记录数：", len(scores_df))


# ==========================================
# 第六部分：统计三套方案的仿真表现
# ==========================================

metrics_df = scores_df.groupby("方案")["平均得分"].agg(
    平均得分="mean",
    标准差="std",
    最低得分="min",
    最高得分="max"
).reset_index()

metrics_df["2.5%分位数"] = scores_df.groupby(
    "方案"
)["平均得分"].quantile(0.025).values

metrics_df["97.5%分位数"] = scores_df.groupby(
    "方案"
)["平均得分"].quantile(0.975).values

# 保存统计结果
metrics_df.to_csv(
    "ABM_simulation/metrics.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n三套方案仿真统计结果：")
print(metrics_df.round(2).to_string(index=False))

print("\n文件已保存：")
print("1. ABM_simulation/scores.csv")
print("2. ABM_simulation/metrics.csv")
