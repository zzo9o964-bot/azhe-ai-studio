#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一张老照片变电影：4K 彩色修复 + 1080P 电影动态提示词 + 40 秒故事剧本生成器（零依赖）
作者：汉中摄影师阿哲（github.com/zzo9o964-bot/azhe-ai-studio）
"""
import argparse

def main():
    p = argparse.ArgumentParser(description="一张老照片变电影三件套提示词生成器")
    p.add_argument("--year", default="1904", help="老照片年份")
    p.add_argument("--city", default="汉中", help="所在城市")
    p.add_argument("--scene", default="老街与钟楼", help="画面核心场景")
    p.add_argument("--character", default="清晨挑担赶早市的年轻人", help="延展剧情人物")
    a = p.parse_args()

    print(f"=== 《一张老照片 · AI 讲{a.city}故事》制作三件套（{a.year} · {a.scene}） ===\n")
    print("【Step 1｜4K 档案级彩色修复提示词（图生图 / 修复模型）】")
    print(
        f"Archival museum-grade restoration and natural historical colorization of this {a.year} {a.city} photograph "
        f"({a.scene}). Strictly preserve original architecture, framing, facial identity, and period clothing. "
        f"Remove scratches, dust, and creases; restore authentic natural morning daylight, weathered brick and timber textures, "
        f"35mm documentary film grain, realistic subdued historical palette, ultra-sharp 4K detail, zero modern objects.\n"
    )
    print("【Step 2｜1080P 电影运镜动态视频提示词（Seedance / 可灵 / 小云雀 图生视频）】")
    print(
        f"电影级 35mm 纪录片质感，基于原图构图平滑推进：{a.year}年的{a.city}{a.scene}，清晨微光洒在青瓦与石板路上，"
        f"{a.character}自然缓步移动、衣角与檐下炊烟随微风轻轻飘动，街边行人神态从容真实。"
        f"摄影机平稳缓慢前推，光线自然流动，人脸、手部与建筑透视全程稳定无畸变，无现代元素。\n"
    )
    print("【Step 3｜40 秒全动态爆款结构建议（零幻灯片！）】")
    print("- 00:00–00:02：仅闪现 1.8 秒黑白原照证明出处（抓住观众“一张照片怎么变活”的好奇心）")
    print("- 00:02–00:12：无缝切入 1080P 真动态全景，带出年份与老地标记忆")
    print(f"- 00:12–00:28：切入 1–2 段真动态人物特写（{a.character}），讲一个具体有温度的小瞬间")
    print(f"- 00:28–00:40：回到全景收束情感，评论区留钩子：『你家里还有哪一年的{a.city}老照片？评论区告诉我！』")
    print("- 合规提示：发抖音/小红书时务必勾选「作者声明：内容由 AI 生成」。")

if __name__ == "__main__":
    main()
