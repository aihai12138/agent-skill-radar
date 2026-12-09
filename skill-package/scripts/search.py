"""搜索内置 skill 目录。"""
import argparse
import json
from pathlib import Path

DEFAULT_CATALOG = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


def load_catalog(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", default="")
    parser.add_argument("--category", default="")
    parser.add_argument("--chinese-only", action="store_true")
    parser.add_argument("--risk", default="")
    parser.add_argument("--fun-only", action="store_true", help="只看「有趣的玩意」标签")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    args = parser.parse_args()

    catalog = load_catalog(args.catalog)
    terms = [term for term in args.query.strip().lower().split() if term]
    results = []
    for skill in catalog.get("skills", []):
        haystack = " ".join([
            str(skill.get("name", "")),
            str(skill.get("description", "")),
            str(skill.get("repo", "")),
        ]).lower()
        if terms and not all(term in haystack for term in terms):
            continue
        if args.category and skill.get("category") != args.category:
            continue
        if args.chinese_only and not skill.get("chinese_friendly"):
            continue
        if args.risk and skill.get("risk_level") != args.risk:
            continue
        if args.fun_only and not skill.get("fun_badge"):
            continue
        results.append(skill)

    results.sort(
        key=lambda s: (s.get("popularity_score", 0), s.get("name", "")),
        reverse=True,
    )

    print(f"catalog generated_at: {catalog.get('generated_at', 'unknown')}")
    print(f"matched: {len(results)}")
    for rank, skill in enumerate(results[:args.limit], 1):
        print(
            f"{rank}. {skill.get('name')} | id={skill.get('id')} | "
            f"repo={skill.get('repo')} | category={skill.get('category')} | "
            f"stars={skill.get('stars', 0)} | popularity={skill.get('popularity_score', 0)} | "
            f"risk={skill.get('risk_level')} | chinese={skill.get('chinese_friendly')}"
        )
        print(f"   大白话：{skill.get('plain_summary') or skill.get('description', '')[:180]}")
        print(f"   你需要它，如果：{skill.get('need_if', '暂未整理')}")
        print(f"   数据完整程度：{skill.get('content_grade', '仅索引')}")
        if skill.get("fun_badge"):
            print(f"   🎭 有趣的玩意：{skill['fun_badge']} —— {skill.get('fun_why', '')}")
        print(f"   source: {skill.get('source_url', '')}")


if __name__ == "__main__":
    main()
