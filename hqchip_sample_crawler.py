# -*- coding: utf-8 -*-
"""
华秋商城（hqchip.com）六类元器件小规模合规样本采集
================================================
合规约束（严格遵循）：
  1. 仅访问公开入口：品牌页 /gongsi/{id}.html（公开商品列表）与商品明细页
     item.hqchip.com/{id}.html（公开）。不调用需登录的关键词搜索接口。
  2. 不登录、不伪造 Cookie/Token、不绕过验证码或访问限制。
  3. 每个网络请求后 sleep >= 3 秒。
  4. 遇 SSL 错误 / 连接重置 / 限流或拦截页 → 立即停止，不重试。
  5. 每类最多采集 2 条；缺失字段留空，不猜测、不编造。

输出：
  - hqchip_sample.csv          实际采集到的商品数据
  - hqchip_sample_raw/         原始页面
  - hqchip_sample_report.md    采集报告
"""
import sys
import os
import re
import csv
import time
import json
import datetime
import requests

sys.stdout.reconfigure(encoding="utf-8")

BASE = r"c:\Users\mayih\Desktop\AIOT_Lab1"
RAW = os.path.join(BASE, "hqchip_sample_raw")
os.makedirs(RAW, exist_ok=True)
CSV_PATH = os.path.join(BASE, "hqchip_sample.csv")
REPORT_PATH = os.path.join(BASE, "hqchip_sample_report.md")
TS = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)

STOP = {"flag": False, "reason": ""}
EVENTS = []   # 访问异常/停止事件
FETCHED = []  # 实际发起的网络请求记录


def log_event(kind, url, detail=""):
    EVENTS.append({"kind": kind, "url": url, "detail": detail})


def fetch(url, save_name, referer=None):
    """单次请求；任何异常/非 200/拦截页 → 置 STOP 并返回 None（不重试）。"""
    if STOP["flag"]:
        return None
    hdr = {"Referer": referer} if referer else {}
    try:
        r = SESSION.get(url, timeout=30, allow_redirects=True, headers=hdr)
    except Exception as e:
        STOP["flag"] = True
        STOP["reason"] = "请求异常：%s（%r）" % (url, e)
        log_event("stop", url, repr(e))
        print("[停止] 请求异常:", url, repr(e))
        return None
    FETCHED.append(url)
    if r.status_code != 200:
        STOP["flag"] = True
        STOP["reason"] = "HTTP %s：%s" % (r.status_code, url)
        log_event("stop", url, "HTTP %s" % r.status_code)
        print("[停止] 非 200:", r.status_code, url)
        return None
    head = r.text[:4000]
    for bad in ("安全验证", "Access Denied", "请求过于频繁", "captcha", "人机"):
        if bad.lower() in head.lower():
            STOP["flag"] = True
            STOP["reason"] = "疑似拦截/限流页：%s" % url
            log_event("stop", url, "block-page:%s" % bad)
            print("[停止] 疑似拦截页:", url)
            return None
    if save_name:
        with open(os.path.join(RAW, save_name), "w", encoding="utf-8") as f:
            f.write(r.text)
    time.sleep(3)  # 请求间隔 >= 3 秒
    return r.text


def get_brand_html(bid, brand):
    """品牌页：优先本地缓存，否则公开抓取。"""
    slug = re.sub(r"[^A-Za-z0-9]", "", brand) or bid
    name = "gongsi_%s_%s.html" % (bid, slug)
    path = os.path.join(RAW, name)
    if os.path.exists(path):
        print("[缓存] 品牌页", brand, bid)
        return open(path, encoding="utf-8").read()
    print("[抓取] 品牌页", brand, "https://www.hqchip.com/gongsi/%s.html" % bid)
    return fetch("https://www.hqchip.com/gongsi/%s.html" % bid, name,
                 referer="https://www.hqchip.com/gongsi.html")


def get_detail_html(pid, referer):
    name = "detail_%s.html" % pid
    path = os.path.join(RAW, name)
    if os.path.exists(path):
        print("[缓存] 明细页", pid)
        return open(path, encoding="utf-8").read()
    print("[抓取] 明细页 https://item.hqchip.com/%s.html" % pid)
    return fetch("https://item.hqchip.com/%s.html" % pid, name, referer=referer)


def parse_cards(html):
    """解析品牌页商品卡片列表。"""
    cards = []
    for chunk in html.split('<div class="tr">')[1:]:
        m_id = re.search(r'data-goodsid="(\d+)"', chunk)
        if not m_id:
            continue
        m_model = re.search(r'data-goodsname="([^"]*)"', chunk)
        m_cat = re.search(r'class="p_name_type"[^>]*>([^<]*)</a>', chunk)
        m_brand = re.search(r'品牌：</span><a[^>]*>([^<]*)</a>', chunk)
        m_pkg = re.search(r'封装：</span>([^<]*)<', chunk)
        m_price = re.search(r'class="price">￥([\d.]+)', chunk)
        m_stock = re.search(r'现货：</span><span class="c-bc">(\d+)</span>', chunk)
        m_desc = re.search(r'class="desc"[^>]*title="([^"]*)"', chunk)
        cards.append({
            "id": m_id.group(1),
            "model": (m_model.group(1) if m_model else "").strip(),
            "category": (m_cat.group(1) if m_cat else "").strip(),
            "brand": (m_brand.group(1) if m_brand else "").strip(),
            "package": (m_pkg.group(1) if m_pkg else "").strip(),
            "price": (m_price.group(1) if m_price else "").strip(),
            "stock": (m_stock.group(1) if m_stock else "").strip(),
            "desc": (m_desc.group(1) if m_desc else "").strip(),
        })
    return cards


def field_after(html, label):
    """明细页 <li> 字段：<span class=label>label：</span><span class="text cursor">值<div ..."""
    m = re.search(label + r'：</span><span class="text cursor"[^>]*>\s*([^<]*?)\s*<div', html)
    return m.group(1).strip() if m else ""


def parse_detail(html, pid):
    """从公开明细页提取真实字段。"""
    name = ""
    m = re.search(r'<h1 class="dt-tit"[^>]*>.*?<div class="title"[^>]*>\s*([^<]+?)\s*<', html, re.S)
    if m:
        name = m.group(1).strip()
    brand = ""
    m = re.search(r'品\s*牌：</span><span class="text"[^>]*><a[^>]*class="brandName"[^>]*>([^<]*)</a>', html)
    if m:
        brand = m.group(1).strip()
    price = ""
    m = re.search(r'<span class="red"[^>]*>￥([\d.]+)</span>', html)
    if m:
        price = m.group(1).strip()
    stock = ""
    m = re.search(r'self_stock[\s\S]{0,2000}?<span class="red"[^>]*>(\d+)</span>', html)
    if m:
        stock = m.group(1).strip()
    return {
        "name": name,
        "brand": brand,
        "model": field_after(html, r'型\s*号'),
        "code": field_after(html, "商品编号"),
        "package": field_after(html, "封装规格") or field_after(html, "封装"),
        "price": ("￥%s" % price) if price else "",
        "stock": stock,
        "link": "https://item.hqchip.com/%s.html" % pid,
    }


# ---------- 六类目标定义（品牌均为公开品牌页） ----------
CATEGORIES = [
    {
        "name": "主控芯片/模组",
        "keywords": ["ESP32"],
        "targets": ["ESP32-S3", "ESP32"],
        "brands": [("33898", "Espressif")],
    },
    {
        "name": "摄像头/图像传感器",
        "keywords": ["GC0308", "图像传感器", "CMOS", "摄像头", "IMAGE SENSOR", "CAMERA"],
        "targets": ["GC0308"],
        "brands": [("56594", "Galaxycore"), ("33002", "Omnivision"), ("59465", "SMARTSENS"),
                   ("32416", "SONY"), ("30562", "Samsung"), ("57163", "PIXELPLUS"),
                   ("33671", "HIMAX"), ("30925", "SiliconImage"), ("33619", "Hynix")],
    },
    {
        "name": "音频器件",
        "keywords": ["麦克风", "MICROPHONE", " MEMS ", "音频", "AUDIO", "CODEC", "编解码"],
        "targets": [],
        "brands": [("30351", "Knowles"), ("39320", "Goertek"), ("57118", "Vesper"), ("56789", "Wisol")],
    },
    {
        "name": "运动传感器",
        "keywords": ["MPU6050", "MPU", "ICM", "六轴", "陀螺", "加速", "IMU", "MOTION"],
        "targets": ["MPU6050"],
        "brands": [("30480", "TDK"), ("76845", "SkyMEMS")],
    },
    {
        "name": "显示器件",
        "keywords": ["显示模块", "OLED", "LCD", "TFT", "液晶", "显示"],
        "targets": [],
        "brands": [("32185", "TIANMA"), ("32768", "Raystar"), ("56647", "OrientDisplay"),
                   ("30595", "PervasiveDisplays"), ("50313", "AUO"), ("30325", "Displaytech"),
                   ("32574", "SHARP"), ("30471", "TI")],
    },
    {
        "name": "通信模块",
        "keywords": ["LORA", "SX127", "SX126", "SX128", "RF收发", "2.4G无线"],
        "targets": ["SX1276", "SX1262"],
        "brands": [("32594", "SEMTECH")],
    },
]


def match(card, keywords):
    blob = " ".join([card["model"], card["category"], card["desc"]]).upper()
    for kw in keywords:
        if kw.upper().strip() and kw.upper().strip() in blob:
            return True
    return False


def rank(card, targets):
    for t in targets:
        if t and t.upper() in card["model"].upper():
            return 0
    return 1


def main():
    rows = []
    per_cat = []   # (类别, 采集条数, 候选品牌探明情况)

    for cat in CATEGORIES:
        print("\n===== 类别：%s =====" % cat["name"])
        if STOP["flag"]:
            per_cat.append((cat["name"], 0, "已因访问异常提前停止"))
            continue
        candidates = []
        brand_notes = []
        for bid, bname in cat["brands"]:
            html = get_brand_html(bid, bname)
            if html is None:
                brand_notes.append("%s(%s): 抓取失败/停止" % (bname, bid))
                break
            cards = parse_cards(html)
            hit = [c for c in cards if match(c, cat["keywords"])]
            brand_notes.append("%s(%s): 共%d件, 命中%d件" % (bname, bid, len(cards), len(hit)))
            candidates.extend([(c, bid, bname) for c in hit])
            if len(candidates) >= 6:
                break
        print("  品牌探明：", "; ".join(brand_notes))

        # 目标型号优先排序，去重后取前 2
        candidates.sort(key=lambda x: rank(x[0], cat["targets"]))
        picked, seen = [], set()
        for c, bid, bname in candidates:
            if c["id"] in seen:
                continue
            seen.add(c["id"])
            picked.append((c, bid, bname))
            if len(picked) >= 2:
                break

        got = 0
        for c, bid, bname in picked:
            if STOP["flag"]:
                break
            dhtml = get_detail_html(c["id"], referer="https://www.hqchip.com/gongsi/%s.html" % bid)
            if dhtml is None:
                break
            info = parse_detail(dhtml, c["id"])
            # 缺失字段留空，不回填猜测值
            rows.append({
                "商品名称": info["name"],
                "品牌": info["brand"] or c["brand"],
                "型号": info["model"] or c["model"],
                "商品编号": info["code"],
                "封装": info["package"] or c["package"],
                "价格": info["price"],
                "库存": info["stock"] or c["stock"],
                "商品链接": info["link"],
                "采集时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "来源": "华秋商城 品牌页 https://www.hqchip.com/gongsi/%s.html → 商品明细页" % bid,
            })
            got += 1
            print("    + 采到 [%s] %s" % (info["model"] or c["model"], info["name"]))
        per_cat.append((cat["name"], got, "; ".join(brand_notes)))

    # ---------- 写出 CSV ----------
    fields = ["商品名称", "品牌", "型号", "商品编号", "封装", "价格", "库存",
              "商品链接", "采集时间", "来源"]
    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # ---------- 写出报告 ----------
    write_report(rows, per_cat)

    print("\n===== 完成 =====")
    for name, n, _ in per_cat:
        print("  %s: %d 条" % (name, n))
    print("总条数:", len(rows))
    print("CSV:", CSV_PATH)
    if STOP["flag"]:
        print("注意：采集过程中触发停止条件 ->", STOP["reason"])


def write_report(rows, per_cat):
    fields = ["商品名称", "品牌", "型号", "商品编号", "封装", "价格", "库存",
              "商品链接", "采集时间", "来源"]
    lines = []
    lines.append("# 华秋商城元器件样本采集报告")
    lines.append("")
    lines.append("- 项目：`C:\\Users\\mayih\\Desktop\\AIOT_Lab1`（AIOT Lab1 第四类数据采集）")
    lines.append("- 数据源：华秋商城（hqchip.com）")
    lines.append("- 采集时间：%s" % TS)
    lines.append("- 采集方式：仅访问**公开入口**（品牌页 `/gongsi/{id}.html` 用于发现商品；商品明细页 `item.hqchip.com/{id}.html` 用于提取字段）；**不登录、不伪造 Cookie/Token、不绕过验证码**；每次请求间隔 ≥ 3 秒；遇异常立即停止不重试。")
    lines.append("")

    lines.append("## 一、各类别实际采集数量")
    lines.append("")
    lines.append("| 目标类别 | 实际采集条数 | 说明 |")
    lines.append("|---|---|---|")
    total = 0
    for name, n, note in per_cat:
        total += n
        lines.append("| %s | %d | %s |" % (name, n, note.replace("|", "/")))
    lines.append("| **合计** | **%d** | 每类上限 2 条 |" % total)
    lines.append("")

    lines.append("## 二、字段完整度")
    lines.append("")
    n = len(rows)
    titles = ["商品名称", "品牌", "型号", "商品编号", "封装", "价格", "库存", "商品链接", "采集时间", "来源"]
    lines.append("| 字段 | 非空数 / 总数 | 完整度 |")
    lines.append("|---|---|---|")
    for f in titles:
        ok = sum(1 for r in rows if (r.get(f) or "").strip())
        pct = ("%.0f%%" % (100.0 * ok / n)) if n else "-"
        lines.append("| %s | %d / %d | %s |" % (f, ok, n, pct))
    lines.append("")

    lines.append("## 三、采集到的商品明细（含类别对应）")
    lines.append("")
    idx_by_cat = {}
    # 依据来源/明细重新归类的说明：逐条列出产品名与所属类别
    for name, _, _ in per_cat:
        idx_by_cat[name] = []
    # 通过“来源”无法直接映射类别，这里按采集顺序与 per_cat 数量还原
    pos = 0
    for name, cn, _ in per_cat:
        chunk = rows[pos:pos + cn]
        pos += cn
        if not chunk:
            continue
        for r in chunk:
            lines.append("- **%s** | 名称：%s | 型号：%s | 品牌：%s | 价格：%s | 库存：%s | 链接：%s"
                         % (name, r["商品名称"], r["型号"], r["品牌"], r["价格"], r["库存"], r["商品链接"]))
    lines.append("")

    lines.append("## 四、访问异常与限制")
    lines.append("")
    if STOP["flag"]:
        lines.append("**采集过程中触发停止条件：** %s" % STOP["reason"])
    else:
        lines.append("本次采集**未触发** SSL 错误 / 连接重置 / 限流停止条件。")
    lines.append("")
    lines.append("已记录的访问事件：")
    if EVENTS:
        for e in EVENTS:
            lines.append("- [%s] %s %s" % (e["kind"], e["url"], e["detail"]))
    else:
        lines.append("- 无")
    lines.append("")
    lines.append("**已知限制：**")
    lines.append("")
    lines.append("1. 华秋商城**关键词搜索页** `/search/{关键词}.html` 对未登录用户强制跳转登录（`forceLogin=1`），故本次**未使用搜索接口**，改由公开的**品牌页**发现商品。")
    lines.append("2. 公开品牌页的商品列表为服务端渲染，`requests` 可直接获取，但**仅覆盖该品牌在售的部分商品**（非全量目录），因此本次采集为**小样本**。")
    lines.append("3. 华秋对自动化访问存在**限流**（历史观测到 `SSL: UNEXPECTED_EOF_WHILE_READING`、连接重置）；本次已按 3 秒间隔控制频率，一旦出现异常即停止。")
    lines.append("4. 若某类别在所选品牌页中未命中目标商品，则**如实记为 0 条**，未做任何跨类别挪用或补造。")
    lines.append("")

    lines.append("## 五、原始页面")
    lines.append("")
    lines.append("原始页面/文件保存在 `hqchip_sample_raw/`：")
    lines.append("")
    for fn in sorted(os.listdir(RAW)):
        try:
            sz = os.path.getsize(os.path.join(RAW, fn))
        except OSError:
            sz = 0
        lines.append("- `%s`（%d 字节）" % (fn, sz))
    lines.append("")
    lines.append("本次实际发起的网络请求数：%d" % len(FETCHED))
    lines.append("")

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
