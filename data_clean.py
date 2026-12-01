
import csv
import os

INPUT_FILE = "tech_community_raw.csv"
OUTPUT_FILE = "tech_community_clean.csv"

required_fields = [
    "title",
    "number",
    "created_at",
    "comments",
    "html_url",
    "body",
    "pull_request"
]

if not os.path.exists(INPUT_FILE):
    raise FileNotFoundError(f"找不到文件：{INPUT_FILE}")

cleaned = []
seen = set()

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for item in reader:
        if not item.get("title") or not item.get("number") or not item.get("html_url"):
            continue

        key = (item.get("number"), item.get("pull_request"))

        if key in seen:
            continue

        seen.add(key)

        cleaned.append({
            "title": item.get("title", "").strip(),
            "number": item.get("number", ""),
            "created_at": item.get("created_at", ""),
            "comments": item.get("comments", ""),
            "html_url": item.get("html_url", ""),
            "body": (item.get("body") or "").replace("\r", " ").replace("\n", " ").strip(),
            "pull_request": item.get("pull_request", "")
        })

with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=required_fields)
    writer.writeheader()
    writer.writerows(cleaned)

print(f"原始数据：{len(cleaned)} 条有效记录")
print(f"清洗后数据：{len(cleaned)} 条")
print(f"文件已保存：{OUTPUT_FILE}")
