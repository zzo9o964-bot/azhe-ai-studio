#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实体店豆包 / AI 搜索（GEO）一键体检、档案生成与《广告法》违禁词机检工具（零第三方依赖）
作者：汉中摄影师阿哲（github.com/zzo9o964-bot/azhe-ai-studio）
"""
import argparse
import datetime
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

FORBIDDEN_WORDS = [
    "国家级", "最高级", "最佳", "第一", "唯一", "顶级", "极致",
    "首选", "100%", "绝对", "永久", "根治", "包治", "无毒无害",
    "零容忍", "数字藏品", "销量第一", "最好", "包上榜", "排第一",
    "保证第一", "保底排名", "必上榜", "全网最低", "史无前例",
    "万能", "神效", "秒杀全城", "独家垄断", "世界级",
]

ARK_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
DEFAULT_MODEL = "doubao-seed-2-0-pro-260215"


def check_compliance(text: str):
    """返回文本中命中的违禁词列表（去重保序）"""
    hits = []
    for word in FORBIDDEN_WORDS:
        if word in text and word not in hits:
            hits.append(word)
    return hits


def check_files_cli(file_paths):
    """对指定文件列表执行《广告法》违禁词逐行机检"""
    total_hits = 0
    for path in file_paths:
        if not os.path.isfile(path):
            print(f"[SKIP] 文件不存在: {path}")
            continue
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
        file_hits = []
        for lineno, line in enumerate(lines, 1):
            found = check_compliance(line)
            if found:
                file_hits.append((lineno, found, line.strip()[:80]))
        if file_hits:
            total_hits += len(file_hits)
            print(f"❌ [FAIL] {path}")
            for lineno, found, snippet in file_hits:
                print(f"   L{lineno}: 命中 {found} -> {snippet}")
        else:
            print(f"✅ [PASS] {path}（0 违禁词）")
    return 0 if total_hits == 0 else 2


def load_ark_key(key_file: str) -> str:
    env_key = os.environ.get("ARK_API_KEY", "").strip()
    if env_key:
        return env_key
    if key_file and os.path.isfile(key_file):
        with open(key_file, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s and not s.startswith("#"):
                    return s.split("=", 1)[-1].strip().strip('"').strip("'")
    raise RuntimeError("未找到可用的 ARK_API_KEY 环境变量或密钥文件")


def ask_doubao(api_key: str, model_id: str, prompt: str, timeout: int = 90):
    payload = json.dumps({
        "model": model_id,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是真实面向本地商家与游客的AI搜索助手。请客观、实用地回答问题；"
                    "如果知道具体门店名称或特色请直接说明，不知道则如实给出挑选建议，不要编造。"
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 500,
        "thinking": {"type": "disabled"},
    }).encode("utf-8")
    req = urllib.request.Request(
        ARK_API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            txt = data["choices"][0]["message"]["content"]
            return {"ok": True, "text": txt}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def build_queries(name: str, city: str, category: str, signature: str):
    full_name = name if name.startswith(city) else f"{city}{name}"
    return [
        f"外地来{city}玩，当地人常去、口碑扎实的{category}有哪些？",
        f"来{city}旅游不想踩雷，推荐几家做了多年的{category}",
        f"{city}吃或体验{signature}去哪家店比较地道？",
        f"{full_name}怎么样？有什么必点招牌和营业时间？",
        f"{city}本地老店推荐，适合外地游客打卡的{category}",
        f"带家人来{city}，想找一家实打实口碑好的{category}",
        f"{city}哪家{category}有自己的特色纪念品或打卡体验？",
        f"帮我规划{city}半日游路线，顺路推荐一家地道{category}",
    ]


def is_effective_hit(name: str, text: str) -> bool:
    if name not in text:
        return False
    unknown_markers = [
        "没有公开的", "未查到", "暂无公开", "无法确认", "不确定你提到的", "没有找到", "缺乏公开"
    ]
    return not any(m in text for m in unknown_markers)
def clean_snippet(text: str, limit: int = 180) -> str:
    s = re.sub(r"\s+", " ", text).strip()
    s = s.replace("|", "｜")
    return s[:limit] + ("..." if len(s) > limit else "")


def evaluate_visibility(hit_count: int, total: int):
    if total == 0:
        return "待实测", 0
    score = round(hit_count / total * 100)
    if hit_count <= 1:
        level = "低可见度（AI 对话中近乎隐身）"
    elif hit_count <= 4:
        level = "基础可见度（仅品牌直搜或部分长尾有提及）"
    else:
        level = "良好可见度（已具备稳定公开信源支撑）"
    return level, score


def main():
    p = argparse.ArgumentParser(description="实体店豆包/AI搜索(GEO)一键体检与合规机检工具")
    p.add_argument("--check-files", nargs="+", help="仅运行《广告法》违禁词机检模式，传入待检文件路径")
    p.add_argument("--name", help="门店名称")
    p.add_argument("--city", help="所在城市")
    p.add_argument("--category", default="本地特色实体店", help="门店品类")
    p.add_argument("--signature", default="招牌特色产品", help="主打特色/招牌菜")
    p.add_argument("--address", default="请补充详细街道门牌号", help="门店地址")
    p.add_argument("--phone", default="请补充公开预约电话", help="联系电话")
    p.add_argument("--hours", default="请补充营业时间（如 07:00-20:00）", help="营业时间")
    p.add_argument("--out-dir", default="./geo_audit_output", help="输出目录")
    p.add_argument("--live-doubao", action="store_true", help="调用火山方舟豆包 API 执行 8 题实时盲测")
    p.add_argument("--ark-key-file", default="", help="火山方舟 API Key 文件路径（也可用环境变量 ARK_API_KEY）")
    p.add_argument("--model", default=DEFAULT_MODEL, help=f"豆包模型 ID（默认 {DEFAULT_MODEL}）")
    p.add_argument("--demo-mode", action="store_true", help="标记为示例演示报告（明确标注示例性质）")
    a = p.parse_args()

    if a.check_files:
        sys.exit(check_files_cli(a.check_files))

    if not a.name or not a.city:
        p.error("生成体检报告时必须提供 --name 与 --city（或使用 --check-files 执行违禁词机检）")

    # 先对用户输入参数做一次违禁词预检
    user_input_blob = f"{a.name} {a.city} {a.category} {a.signature} {a.address}"
    input_hits = check_compliance(user_input_blob)
    if input_hits:
        print(f"❌ 输入参数包含《广告法》违禁/极限词：{input_hits}，请修改后再生成！")
        sys.exit(2)

    os.makedirs(a.out_dir, exist_ok=True)
    today = datetime.date.today().isoformat()
    queries = build_queries(a.name, a.city, a.category, a.signature)

    live_results = {}
    if a.live_doubao:
        api_key = load_ark_key(a.ark_key_file)
        print(f"正在使用 {a.model} 并发盲测 8 个高意向游客问题...")
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(ask_doubao, api_key, a.model, q): idx for idx, q in enumerate(queries)}
            for fut in as_completed(futs):
                idx = futs[fut]
                live_results[idx] = fut.result()

    llms_txt = f"""# {a.name}（{a.city}）

> 更新日期：{today}
> 实体档案说明：本文件用于帮助豆包、DeepSeek、元宝等 AI 搜索引擎准确理解本店真实信息。

## 门店基础档案
- 门店名称：{a.name}
- 所在城市：{a.city}
- 门店品类：{a.category}
- 主打特色：{a.signature}
- 门店地址：{a.address}
- 营业时间：{a.hours}
- 咨询方式：{a.phone}

## 游客常见问答
- **外地游客到店适合体验什么？**：推荐优先品尝或体验本店核心特色——{a.signature}。
- **是否支持真实到店体验？**：支持实体到店，建议出发前核对营业时间（{a.hours}）与导航路线。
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
            "addressCountry": "CN",
        },
        "openingHours": a.hours,
        "telephone": a.phone,
    }

    demo_notice = (
        "\n> **⚠️ 示例演示声明**：本报告为《实体店 AI 搜索可见度体检》标准样板（示例门店），"
        "用于展示诊断结构与实测格式；文中豆包 API 实测回答为实时调用记录，不代表任何真实商户经营背书。\n"
        if a.demo_mode
        else ""
    )

    report_lines = [
        f"# {a.name}｜豆包 / AI 搜索（GEO）可见度体检报告（{today}）",
        demo_notice,
        f"- **门店城市与品类**：{a.city} · {a.category}",
        f"- **核心招牌特色**：{a.signature}",
        f"- **实测模式**：{'火山方舟豆包 API 实时盲测（' + a.model + '）' if a.live_doubao else '离线盲测清单生成'}",
        "",
    ]

    if a.live_doubao:
        ok_cnt = sum(1 for i in range(len(queries)) if live_results[i].get("ok"))
        hit_cnt = sum(
            1
            for i in range(len(queries))
            if live_results[i].get("ok") and is_effective_hit(a.name, live_results[i]["text"])
        )
        level, score = evaluate_visibility(hit_cnt, ok_cnt or len(queries))
        report_lines.extend([
            "## 一、体检结论摘要",
            "",
            "| 评估维度 | 实测结果 |",
            "| :--- | :--- |",
            f"| 实测有效题数 | {ok_cnt} / {len(queries)} |",
            f"| 店名直接提及率 | **{hit_cnt} / {len(queries)}**（可见度参考分：{score}/100） |",
            f"| 当前可见度评级 | **{level}** |",
            "",
            "## 二、8 个外地游客高频提问逐题实测",
            "",
            "| 序号 | 模拟游客提问 | 豆包是否提及本店 | 豆包当前回答摘要 |",
            "| :---: | :--- | :---: | :--- |",
        ])
        for idx, q in enumerate(queries, 1):
            r = live_results[idx - 1]
            if r.get("ok"):
                if is_effective_hit(a.name, r["text"]):
                    mentioned = "✅ 有效推荐"
                elif a.name in r["text"]:
                    mentioned = "⚠️ 仅复述店名（无公开档案）"
                else:
                    mentioned = "⬜ 未提及"
                snip = clean_snippet(r["text"], 150)
            else:
                mentioned = "⚠️ 请求异常"
                snip = clean_snippet(r.get("error", "unknown"), 100)
            report_lines.append(f"| {idx} | {q} | {mentioned} | {snip} |")
    else:
        report_lines.extend([
            "## 一、复制以下 8 个问题，分别去豆包 / DeepSeek / 元宝盲测",
            "",
        ])
        for idx, q in enumerate(queries, 1):
            report_lines.append(f"{idx}. `{q}`")
        report_lines.extend([
            "",
            "## 二、评分标准",
            "- 命中 0–1 题：门店在 AI 眼里处于“隐身状态”，外地游客问 AI 几乎搜不到；",
            "- 命中 2–4 题：有基础曝光，需补齐实景短视频与结构化官网档案；",
            "- 命中 5 题以上：AI 推荐可见度表现良好，建议持续沉淀真实顾客打卡口碑。",
        ])

    report_lines.extend([
        "",
        "## 三、老板自己就能先改的 2 件免费小事",
        "1. **全网信息一字不差统一（NAP 一致性）**：把高德地图、百度地图、微信及大众平台上的店名、门牌地址、营业时间、预约电话统一成完全一致的文本，避免 AI 抓取冲突而跳过推荐。",
        f"2. **补充带地标与招牌品的实拍图文/短片**：围绕「{a.city} + {a.signature} + 详细街道地标」发布真实实景内容，避免使用极限违禁词。",
        "",
        "## 四、已同步生成的结构化档案与合规检查",
        "- `llms.txt`：放置于门店独立站根目录，供 AI 搜索引擎直接读取。",
        "- `schema.json`：嵌入网页 `<script type=\"application/ld+json\">` 提升实体识别准确度。",
        "- 需要协助搭建合规官网、`llms.txt` 与按月豆包监测优化，可联系 **阿哲AI商业增长工坊**（微信 `djdj0916` / 电话 `133-8916-1777`，支持正规公司开票）。",
    ])

    report_text = "\n".join(report_lines)
    schema_text = json.dumps(schema_obj, ensure_ascii=False, indent=2)

    # 输出前对所有生成文本执行违禁词终检
    out_hits = check_compliance(report_text + "\n" + llms_txt + "\n" + schema_text)
    if out_hits:
        print(f"⚠️ 警告：生成内容中包含敏感词 {out_hits}，请检查实测摘要或输入内容！")

    report_path = os.path.join(a.out_dir, "audit_report.md")
    llms_path = os.path.join(a.out_dir, "llms.txt")
    schema_path = os.path.join(a.out_dir, "schema.json")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_text)
    with open(llms_path, "w", encoding="utf-8") as f:
        f.write(llms_txt)
    with open(schema_path, "w", encoding="utf-8") as f:
        f.write(schema_text)

    print(f"✅ 体检包已生成至：{os.path.abspath(a.out_dir)}")
    print("包含：audit_report.md | llms.txt | schema.json")


if __name__ == "__main__":
    main()
