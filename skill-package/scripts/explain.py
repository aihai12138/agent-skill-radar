"""输出一个 skill 的人话说明。"""
import argparse
import json
from pathlib import Path

DEFAULT_CATALOG = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


def find_skill(catalog, skill_id=None, name=None):
    for skill in catalog.get("skills", []):
        if skill_id is not None and str(skill.get("id")) == str(skill_id):
            return skill
        if name and name.lower() in str(skill.get("name", "")).lower():
            return skill
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--id")
    parser.add_argument("--name")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    args = parser.parse_args()

    with open(args.catalog, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    skill = find_skill(catalog, args.id, args.name)
    if not skill:
        print("没有找到这个 skill。可以先用 search.py 搜索。")
        return

    print(f"名称：{skill.get('name')}")
    print(f"仓库：{skill.get('repo')}")
    print(f"分类：{skill.get('category')}")
    print(f"热度：{skill.get('popularity_score')}（Star {skill.get('stars', 0)}，Fork {skill.get('forks', 0)}）")
    print(f"质量：{skill.get('quality_score')}")
    print(f"风险：{skill.get('risk_level')}")
    print(f"中文友好：{skill.get('chinese_friendly')}")
    print(f"兼容平台：{', '.join(skill.get('platforms') or []) or '未识别'}")
    print(f"简介：{skill.get('description')}")
    print(f"大白话：{skill.get('plain_summary') or skill.get('description')}")
    print(f"你需要它，如果：{skill.get('need_if') or '暂未整理'}")
    print(f"可以先不装，如果：{skill.get('skip_if') or '暂未整理'}")
    print(f"可以这样问 AI：{skill.get('example_ask') or '帮我用大白话解释这个 skill'}")
    if skill.get("fun_badge"):
        print(f"🎭 有趣的玩意：{skill['fun_badge']}")
        print(f"   为什么会在这：{skill.get('fun_why', '')}")
    print(f"源文件：{skill.get('source_url')}")
    print("安装命令：")
    commands = skill.get("install_commands") or []
    if commands:
        for command in commands:
            print(f"  - {command}")
    else:
        print("  未识别到安装命令，请查看源文件。")
    print("提示：只展示命令，不自动安装；风险提示来自静态规则，不等于安全认证。")


if __name__ == "__main__":
    main()
