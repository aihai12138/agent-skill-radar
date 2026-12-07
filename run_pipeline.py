"""采集 -> 解析 -> 分析 -> 存储 -> 导出目录。"""
import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from analyzer.categorize import categorize, load_categories
from analyzer.quality import score_quality
from analyzer.rank import popularity_score
from analyzer.risk import load_patterns, scan_risks
from collector.github_api import GitHubClient
from collector.readme import extract_install_commands, extract_platforms, is_chinese_friendly
from collector.skill_tree import find_readme_path, find_skill_paths
from config import settings
from parser.skill_md import parse_skill_file
from report.build_catalog import build_catalog
from storage.database import Database


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def main():
    parser = argparse.ArgumentParser(description="Build the agent-skill-radar dataset.")
    parser.add_argument("--limit", type=int, default=None, help="只处理前 N 个种子仓库")
    parser.add_argument(
        "--max-skills-per-repo", type=int, default=settings.MAX_SKILLS_PER_REPO,
        help="每个仓库最多解析多少个 SKILL.md",
    )
    parser.add_argument("--no-catalog", action="store_true", help="只写数据库，不导出目录")
    args = parser.parse_args()

    discovery = load_yaml(settings.DISCOVERY_PATH)
    seed_repos = discovery.get("seed_repos", [])
    if args.limit:
        seed_repos = seed_repos[:args.limit]

    categories = load_categories()
    patterns = load_patterns()
    client = GitHubClient()
    db = Database()

    print(f"开始采集：{len(seed_repos)} 个仓库")
    total_skills = 0

    for full_name in seed_repos:
        print(f"\n[repo] {full_name}")
        repo = client.get_repo(full_name)
        if not repo:
            print("  跳过：仓库不存在或不可访问")
            continue
        db.save_repo(repo)

        tree = client.get_tree(full_name, repo["default_branch"])
        if not tree:
            print("  跳过：文件树读取失败")
            continue

        skill_paths = find_skill_paths(tree)[:args.max_skills_per_repo]
        readme_path = find_readme_path(tree)
        readme_text = ""
        if readme_path:
            readme_text = client.get_file_text(full_name, readme_path) or ""

        if not skill_paths:
            print("  没有发现 SKILL.md")
            continue

        print(f"  发现 {len(skill_paths)} 个 SKILL.md")
        for path in skill_paths:
            text = client.get_file_text(full_name, path)
            if not text:
                continue
            doc = parse_skill_file(text, path)
            combined = "\n".join([doc.body, readme_text or ""])
            category, _ = categorize(f"{doc.name} {doc.description}", categories)
            if category == "其他":
                category, _ = categorize(combined, categories)
            risk_level, findings = scan_risks(text, patterns)
            quality, reasons, missing = score_quality(doc, repo, readme_text)
            popularity = popularity_score(repo)
            installs = extract_install_commands(readme_text) or extract_install_commands(doc.body)
            platforms = extract_platforms(combined)
            chinese_friendly = is_chinese_friendly(combined)
            source_url = (
                f"https://github.com/{full_name}/blob/{repo['default_branch']}/"
                f"{quote(path, safe='/')}"
            )

            db.save_skill({
                "repo_full_name": full_name,
                "path": path,
                "name": doc.name,
                "description": doc.description,
                "category": category,
                "quality_score": quality,
                "risk_level": risk_level,
                "popularity_score": popularity,
                "chinese_friendly": chinese_friendly,
                "platforms": platforms,
                "install_commands": installs,
                "source_url": source_url,
                "content": text,
                "parsed_json": doc.to_dict(),
            }, findings)
            total_skills += 1
            time.sleep(0.1)

    counts = db.counts()
    db.close()

    if not args.no_catalog:
        build_catalog()

    print("\n完成")
    print(f"  仓库：{counts['repos']}")
    print(f"  技能：{counts['skills']}")
    print(f"  本次新增/更新：{total_skills}")
    print(f"  生成时间：{datetime.now(timezone.utc).isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()
