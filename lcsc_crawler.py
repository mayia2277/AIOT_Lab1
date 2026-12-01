"""
AIOT Lab1 —— 第四类数据采集：立创商城元器件数据

阶段一：小规模探测（关键词 ESP32-S3）

设计原则：
1. 使用当前虚拟环境已有的 requests + BeautifulSoup，不安装任何新依赖。
2. 只对公开搜索页面做小规模探测，不对站点进行高频 / 批量请求。
3. 如实输出探测指标：HTTP 状态码、页面标题、HTML 长度、
   是否包含商品名称与型号、是否存在验证码或访问限制。
4. 若能从静态 HTML 中解析到商品信息，则提取前 5 条并写入 CSV。
5. 若无法获取有效商品数据，则如实停止：不编造数据、不绕过访问限制。
6. 保存原始 HTML 与探测结果，便于后续人工分析。
7. 采集结果 CSV 统一使用 utf-8-sig 编码。

注意：本脚本只测试 ESP32-S3 一个关键词，不批量采集其他类别。
"""

import os
import csv
from datetime import datetime

import requests
from bs4 import BeautifulSoup

# ---------------- 基础配置 ----------------

# 本次只测试这一个关键词
KEYWORD = "ESP32-S3"

# 本脚本所在目录，所有产出文件都放在这里，避免污染其他路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 请求头：声明为普通浏览器访问
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}

# 立创商城公开搜索入口候选（国内站优先，国际站作为对照）
CANDIDATES = [
    {
        "name": "szlcsc_so",
        "label": "立创商城搜索(国内站 so.szlcsc.com)",
        "url": "https://so.szlcsc.com/global.html",
        "params": {"k": KEYWORD},
    },
    {
        "name": "szlcsc_search",
        "label": "立创商城搜索接口(www.szlcsc.com/search)",
        "url": "https://www.szlcsc.com/search",
        "params": {"q": KEYWORD},
    },
    {
        "name": "lcsc_search",
        "label": "立创商城国际站(www.lcsc.com/search)",
        "url": "https://www.lcsc.com/search",
        "params": {"q": KEYWORD},
    },
]

# 判定“验证码 / 访问限制”的关键词
BLOCK_KEYWORDS = [
    "验证码", "安全验证", "滑动验证", "人机验证", "访问受限", "访问被拒绝",
    "captcha", "verify", "verification", "slider", "robot", "blocked", "forbidden",
]

# 判定“疑似包含商品信息”的关键词
PRODUCT_HINT_KEYWORDS = ["商品", "型号", "库存", "价格", "封装", "品牌", "¥", "￥"]

# 输出文件
RAW_HTML_FILE = os.path.join(BASE_DIR, "lcsc_esp32_s3_raw.html")
PROBE_REPORT_FILE = os.path.join(BASE_DIR, "lcsc_probe_report.txt")
RESULT_CSV_FILE = os.path.join(BASE_DIR, "lcsc_esp32_s3.csv")

# CSV 字段
CSV_FIELDS = ["关键词", "商品名称", "型号", "品牌", "封装", "价格", "库存", "商品链接", "来源"]


# ---------------- 探测相关函数 ----------------

def fetch(name, url, params, timeout=20):
    """请求单个候选搜索页面，返回 (response, error)。"""
    try:
        resp = requests.get(
            url,
            params=params,
            headers=HEADERS,
            timeout=timeout,
            allow_redirects=True,
        )
        return resp, None
    except requests.exceptions.RequestException as e:
        return None, e


def analyze(resp):
    """对响应做静态分析，返回探测指标字典。"""
    # 依据页面声明/探测编码解码，避免中文乱码
    if resp.encoding is None or "ISO-8859-1" in (resp.encoding or ""):
        resp.encoding = resp.apparent_encoding or "utf-8"
    html = resp.text
    low = html.lower()

    title = ""
    soup = None
    content_type = (resp.headers.get("Content-Type") or "").lower()

    # 仅当返回 HTML 时才用 BeautifulSoup 解析标题
    if "html" in content_type or html.lstrip().startswith("<"):
        soup = BeautifulSoup(html, "html.parser")
        if soup.title and soup.title.string:
            title = soup.title.string.strip()

    has_product_name = KEYWORD.lower() in low
    has_model = "esp32" in low and ("型号" in html or "model" in low or "s3" in low)
    block_hits = [kw for kw in BLOCK_KEYWORDS if kw.lower() in low]

    return {
        "final_url": resp.url,
        "status_code": resp.status_code,
        "content_type": resp.headers.get("Content-Type", ""),
        "encoding": resp.encoding,
        "title": title,
        "html_length": len(html),
        "is_html": soup is not None,
        "has_product_name": has_product_name,
        "has_model": has_model,
        "block_hits": block_hits,
        "product_hints": [kw for kw in PRODUCT_HINT_KEYWORDS if kw in html],
        "soup": soup,
    }


def extract_products(soup, keyword):
    """
    尝试从静态 HTML 中提取商品条目。

    立创商城不同版本页面的类名不一致，这里逐个尝试常见商品条目选择器；
    若都匹配不到，则返回空列表（不做任何臆造）。
    """
    if soup is None:
        return []

    item_selectors = [
        "div.product-list-item",
        "li.product-list-item",
        "div.product-item",
        "li.product-item",
        "div.search-product-item",
        "div.product-box",
        "div[class*='product-list'] > div",
        "ul[class*='product'] > li",
    ]

    items = []
    used_selector = ""
    for sel in item_selectors:
        found = soup.select(sel)
        if found:
            items = found
            used_selector = sel
            break

    products = []
    for it in items[:5]:
        text = it.get_text(" ", strip=True)

        # 商品名称：优先取带链接的文本，否则取条目内首段文本
        name = ""
        a = it.find("a", href=True)
        if a:
            name = a.get_text(" ", strip=True)

        # 商品链接
        link = ""
        if a and a.get("href"):
            href = a["href"]
            link = href if href.startswith("http") else "https://www.szlcsc.com" + href

        if not name:
            continue

        products.append(
            {
                "关键词": keyword,
                "商品名称": name,
                "型号": "",
                "品牌": "",
                "封装": "",
                "价格": "",
                "库存": "",
                "商品链接": link,
                "来源": used_selector,
            }
        )

    return products


# ---------------- 主流程 ----------------

def main():
    print("=" * 72)
    print("AIOT Lab1 - 立创商城元器件数据采集（阶段一：小规模探测）")
    print("关键词：", KEYWORD)
    print("运行时间：", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 72)

    report_lines = []
    report_lines.append("立创商城探测报告")
    report_lines.append("关键词：%s" % KEYWORD)
    report_lines.append("时间：%s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    report_lines.append("=" * 60)

    saved_html = False
    products = []

    for cand in CANDIDATES:
        print("\n---- 探测：%s ----" % cand["label"])
        print("请求地址：", cand["url"], cand["params"])

        resp, err = fetch(cand["name"], cand["url"], cand["params"])

        if err is not None:
            print("请求失败：", type(err).__name__, err)
            report_lines.append("")
            report_lines.append("[%s] %s" % (cand["label"], cand["url"]))
            report_lines.append("  结果：请求失败 - %s: %s" % (type(err).__name__, err))
            continue

        info = analyze(resp)

        print("最终地址：", info["final_url"])
        print("状态码：", info["status_code"])
        print("内容类型：", info["content_type"])
        print("页面标题：", info["title"] or "(无标题)")
        print("HTML 长度：", info["html_length"])
        print("是否含商品名称(关键词命中)：", info["has_product_name"])
        print("是否含型号信息：", info["has_model"])
        print("商品字段线索命中：", info["product_hints"] or "无")
        print("验证码/访问限制命中：", info["block_hits"] or "无")

        report_lines.append("")
        report_lines.append("[%s] %s" % (cand["label"], cand["url"]))
        report_lines.append("  最终地址：%s" % info["final_url"])
        report_lines.append("  状态码：%s" % info["status_code"])
        report_lines.append("  内容类型：%s" % info["content_type"])
        report_lines.append("  页面标题：%s" % (info["title"] or "(无标题)"))
        report_lines.append("  HTML 长度：%s" % info["html_length"])
        report_lines.append("  是否含商品名称：%s" % info["has_product_name"])
        report_lines.append("  是否含型号信息：%s" % info["has_model"])
        report_lines.append("  验证码/访问限制命中：%s" % (info["block_hits"] or "无"))

        # 保存原始 HTML（只保存第一个成功返回 HTML 的候选，便于分析）
        if info["is_html"] and not saved_html:
            with open(RAW_HTML_FILE, "w", encoding="utf-8") as f:
                f.write(resp.text)
            saved_html = True
            print("原始 HTML 已保存：", RAW_HTML_FILE)

        # 尝试提取商品
        found = extract_products(info["soup"], KEYWORD)
        if found:
            products = found
            print("成功提取商品数量：", len(products))
            report_lines.append("  提取到的商品数量：%s" % len(products))
            break
        else:
            report_lines.append("  提取到的商品数量：0（静态 HTML 中未解析到商品条目）")

    # 写出探测报告
    with open(PROBE_REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    print("\n探测报告已保存：", PROBE_REPORT_FILE)

    # 写出 CSV（无论是否成功，都保证文件存在且为 utf-8-sig）
    with open(RESULT_CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in products:
            writer.writerow(row)
    print("采集结果 CSV 已保存：", RESULT_CSV_FILE)

    # 汇总
    print("\n" + "=" * 72)
    if products:
        print("结果：成功提取 %d 条商品数据。" % len(products))
        for i, p in enumerate(products, start=1):
            print("  %d) %s | 链接：%s" % (i, p["商品名称"], p["商品链接"]))
    else:
        print("结果：未能从搜索页面获取有效商品数据。")
        print("按既定方案，此处如实停止：不编造数据，也不尝试绕过访问限制。")
        print("建议：如课程允许，可改用 Playwright 渲染动态页面，或使用立创商城官方开放接口。")
    print("=" * 72)


if __name__ == "__main__":
    main()
