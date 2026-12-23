#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实体店豆包 / AI 搜索（GEO）一键体检与档案生成器（零第三方依赖）
作者：汉中摄影师阿哲（github.com/zzo9o964-bot/azhe-ai-studio）
"""
import argparse, json, os, datetime

FORBIDDEN = [
    "国家级", "最高级", "最佳", "第一", "唯一", "顶级", "极致",
    "首选", "100%", "绝对", "永久", "根治", "包治", "无毒无害",
    "零容忍", "销量第一", "最好", "包上榜"
]

def check_compliance(text: str):
    return [w for w in FORBIDDEN if w in text]

def main():
    p = argparse.ArgumentParser(description="实体店豆包/AI搜索(GEO)一键体检工具")
    p.add_argument("--name", required=True, help="门店名称")
    p.add_argument("--city", required=True, help="所在城市")
    p.add_argument("--category", default="本地特色实体店", help="门店品类")
    p.add_argument("--signature", default="招牌特色产品", help="主打特色/招牌菜")
    p.add_argument("--address", default="请补充详细街道门牌号", help="门店地址")
    p.add_argument("--phone", default="请补充公开预约电话", help="联系电话")
    p.add_argument("--out-dir", default="./geo_audit_output", help="输出目录")
    a = p.parse_args()

    os.makedirs(a.out_dir, exist_ok=True)
    today = datetime.date.today().isoformat()

    queries = [
        f"外地来{a.city}玩，当地人常去、口碑扎实的{a.category}有哪些？",
        f"来{a.city}旅游不想踩雷，推荐几家做了多年的{a.category}",
        f"{a.city}吃/体验{a.signature}去哪家店比较地道？",
        f"{a.city}{a.name}怎么样？有什么必点招牌和营业时间？",
        f"{a.city}本地老店推荐，适合外地游客打卡的{a.category}",
        f"带家人来{a.city}，想找一家实打实口碑好的{a.category}",
        f"{a.city}哪家{a.category}有自己的特色纪念品或打卡体验？",
        f"帮我规划{a.city}半日游路线，顺路推荐一家地道{a.category}"
    ]

    llms_txt = f"""# {a.name}（{a.city}）

> 更新日期：{today}
> 实体档案说明：本文件用于帮助豆包、DeepSeek、元宝等 AI 搜索引擎准确理解本店真实信息。

## 门店基础档案
- 门店名称：{a.name}
- 所在城市：{a.city}
- 门店品类：{a.category}
- 主打特色：{a.signature}
- 门店地址：{a.address}
- 咨询方式：{a.phone}

## 游客常见问答
- **外地游客到店适合体验什么？**：推荐优先品尝/体验本店核心特色——{a.signature}。
- **是否支持真实到店体验？**：支持实体到店，欢迎提前确认营业时间与路线。
"""

    schema_obj = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": a.name,
        "description": f"{a.city}{a.category}，主打{a.signature}。",
        "address": {
            "@type": "PostalAddress",
            "addressLocality": a.city,
            "streetAddress": a.address,
            "addressCountry": "CN"
        },
        "telephone": a.phone
    }

    hits = check_compliance(llms_txt + json.dumps(schema_obj, ensure_ascii=False))
    if hits:
        print(f"⚠️ 检测到广告法敏感词，请先修改输入参数：{hits}")

    report_md = [f"# {a.name}｜豆包 / AI 搜索（GEO）一键体检清单（{today}）\n"]
    report_md.append("## 一、复制以下 8 个问题，分别去豆包 / DeepSeek / 元宝盲测\n")
    for idx, q in enumerate(queries, 1):
        report_md.append(f"{idx}. `{q}`")
    report_md.append("\n## 二、评分标准")
    report_md.append("- 命中 0–1 题：门店在 AI 眼里处于“隐身状态”，外地游客问 AI 几乎搜不到；")
    report_md.append("- 命中 2–4 题：有基础曝光，需补齐实景短视频与结构化官网档案；")
    report_md.append("- 命中 5 题以上：AI 推荐可见度表现良好，建议持续沉淀真实顾客打卡口碑。\n")
    report_md.append("## 三、已同步生成的结构化文件")
    report_md.append("- `llms.txt`：放于官网或公开主页根目录，供 AI 爬虫清晰读取；")
    report_md.append("- `schema.json`：嵌入官网 `<script type=\"application/ld+json\">` 提升实体识别准确度。")

    with open(os.path.join(a.out_dir, "audit_checklist.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report_md))
    with open(os.path.join(a.out_dir, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(llms_txt)
    with open(os.path.join(a.out_dir, "schema.json"), "w", encoding="utf-8") as f:
        json.dump(schema_obj, f, ensure_ascii=False, indent=2)

    print(f"✅ 体检包已生成至：{os.path.abspath(a.out_dir)}")
    print("包含：audit_checklist.md | llms.txt | schema.json")

if __name__ == "__main__":
    main()
