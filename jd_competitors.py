
import requests
from bs4 import BeautifulSoup

# 京东商品搜索地址
SEARCH_URL = "https://search.jd.com/Search"

# 设置请求头，标识请求客户端
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
}

# 定义网页请求函数
def fetch_page(keyword="ESP32开发板"):

    # 设置搜索关键词
    params = {
        "keyword": keyword
    }

    # 向京东发送请求
    response = requests.get(
        SEARCH_URL,
        params=params,
        headers=HEADERS,
        timeout=15
    )
    
    # 根据网页HTML声明的编码设置解码方式
    response.encoding = "utf-8"

    # 检查是否遇到京东风险验证页面
    if "京东验证" in response.text:
        print("检测到京东验证页面，本次未获取商品数据。")
        return

    # 输出请求结果
    print("请求地址：", response.url)
    print("状态码：", response.status_code)
    print("网页长度：", len(response.text))

    print("响应编码：", response.encoding)
    print("网页内容预览：")
    print(response.text[:500])

    # 检查请求是否成功
    response.raise_for_status()

    # 使用 BeautifulSoup 解析网页
    soup = BeautifulSoup(response.text, "html.parser")

    # 输出网页标题
    if soup.title:
        print("网页标题：", soup.title.get_text(strip=True))
    else:
        print("没有获取到网页标题")

    return soup


# 程序入口
if __name__ == "__main__":
    fetch_page()
