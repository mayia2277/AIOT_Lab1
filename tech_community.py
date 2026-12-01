
import requests
import json
import csv
import os

# 设置目标网站
BASE_URL = "https://www.csdn.net/"

# 获取网站自动访问规则
ROBOTS_URL = BASE_URL + "robots.txt"

headers = {
    "User-Agent": "ESP32LabCourseResearch/1.0"
}


try:
    response = requests.get(
        ROBOTS_URL,
        headers=headers,
        timeout=30
    )

    print("状态码：", response.status_code)
    print("访问地址：", response.url)
    print("网站访问规则：")
    print(response.text[:3000])

except requests.exceptions.Timeout:
    print("访问超时：网站暂时没有及时响应。")

except requests.exceptions.RequestException as e:
    print("网络请求失败：", e)


# 测试 GitHub 官方 API

API_URL = "https://api.github.com/repos/espressif/esp-idf/issues"


params = {
    "state": "all",
    "per_page": 30,
    "sort": "created",
    "direction": "desc"
}


GITHUB_HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "ESP32LabCourseResearch/1.0",
    "Authorization": f"Bearer {os.getenv('GITHUB_TOKEN')}"
}

try:
    response = requests.get(
        API_URL,
        params=params,
        headers=GITHUB_HEADERS,
        timeout=20
    )

    print("状态码：", response.status_code)

    if response.status_code == 200:
        data = response.json()

        print("成功获取数据！")
        print("获取记录数：", len(data))

        # 查看第一条数据包含哪些字段
        print("数据字段：")
        print(data[0].keys())

        # 批量提取所有数据
        for index, item in enumerate(data, start=1):

            print("\n========== 第", index, "条数据 ==========")

            print("标题：", item.get("title"))
            print("编号：", item.get("number"))
            print("发布时间：", item.get("created_at"))
            print("评论数量：", item.get("comments"))
            print("网页链接：", item.get("html_url"))
            print("问题正文：", (item.get("body") or "")[:150])

        # 设置CSV表格的字段名称
        fields = [
            "title",
            "number",
            "created_at",
            "comments",
            "html_url",
            "body",
            "pull_request"
        ]

        # 打开 CSV 文件并写入数据
        with open(
            "tech_community_raw.csv",
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as f:

            # 创建 CSV 写入对象
            writer = csv.DictWriter(f, fieldnames=fields)

            # 写入表头
            writer.writeheader()

            # 逐条写入数据
            for item in data:
                writer.writerow({
                    "title": item.get("title", ""),
                    "number": item.get("number", ""),
                    "created_at": item.get("created_at", ""),
                    "comments": item.get("comments", 0),
                    "html_url": item.get("html_url", ""),

                    # 清理正文中的换行符
                    "body": (item.get("body") or "").replace("\r", " ").replace("\n", " "),

                    # 判断是否为 Pull Request
                    "pull_request": bool(item.get("pull_request"))
                })

        print("CSV 文件保存成功！")
        print("获取记录数：", len(data))
   
    else:
        print("请求失败：", response.text[:300])

except requests.exceptions.RequestException as e:
    print("网络请求失败：", repr(e))
