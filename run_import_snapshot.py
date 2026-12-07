"""把 MCP 搜索得到的仓库与文件快照导入本地数据库。"""
import argparse
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from analyzer.categorize import categorize, load_categories
from analyzer.quality import score_quality
from analyzer.rank import popularity_score
from analyzer.risk import load_patterns, scan_risks
from collector.readme import extract_install_commands, extract_platforms, is_chinese_friendly
from collector.snapshot import RawContentClient
from config import settings
from parser.skill_md import parse_skill_file
from report.build_catalog import build_catalog
from storage.database import Database


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-skills", type=int, default=None)
    parser.add_argument("--no-catalog", action="store_true")
    args = parser.parse_args()

    repos = load_json(settings.DATA_DIR / "github_repos_mcp.json")
    skill_files = load_json(settings.DATA_DIR / "skill_files_mcp.json")
    if args.max_skills:
        skill_files = skill_files[:args.max_skills]

    repo_map = {r["full_name"]: r for r in repos}
    db = Database()
    for repo in repos:
        db.save_repo(repo)

    categories = load_categories()
    patterns = load_patterns()
    client = RawContentClient()
    readme_cache = {}
    processed = 0
    failed = 0

    print(f"开始导入：{len(skill_files)} 个技能文件")
    for index, item in enumerate(skill_files, 1):
        repo_name = item.get("repo")
        repo = repo_map.get(repo_name)
        if not repo:
            failed += 1
            continue

        text = client.get(repo_name, repo["default_branch"], item["path"])
        if text is None:
            text = item.get("snippet") or ""
        if not text.strip():
            failed += 1
            continue

        if repo_name not in readme_cache:
            readme_cache[repo_name] = (
                client.get(repo_name, repo["default_branch"], "README.md")
                or client.get(repo_name, repo["default_branch"], "readme.md")
                or ""
            )
        readme_text = readme_cache[repo_name]

        doc = parse_skill_file(text, item["path"])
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
            f"https://github.com/{repo_name}/blob/{repo['default_branch']}/"
            f"{quote(item['path'], safe='/')}"
        )

        db.save_skill({
            "repo_full_name": repo_name,
            "path": item["path"],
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
        processed += 1
        if index % 50 == 0:
            print(f"  已处理 {index}/{len(skill_files)}")
        time.sleep(0.02)

    db.close()
    if not args.no_catalog:
        build_catalog()

    print("导入完成")
    print(f"  成功：{processed}")
    print(f"  失败/跳过：{failed}")


if __name__ == "__main__":
    main()
