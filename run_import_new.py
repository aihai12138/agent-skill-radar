"""把第二轮搜索到的新增候选（data/new_candidates.json）导入数据库。

复用现有分类/质检/热度/风险逻辑；已有 (repo,path) 不覆盖；
仓库元数据缺失时用最小真实元数据，并在描述里注明。
"""
import json
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from analyzer.categorize import categorize, load_categories
from analyzer.quality import score_quality
from analyzer.rank import popularity_score
from analyzer.risk import load_patterns, scan_risks
from config import settings
from parser.frontmatter import fallback_name, parse_frontmatter
from parser.skill_md import parse_skill_file
from report.build_catalog import build_catalog
from storage.database import Database


def fallback_text(path):
    name = fallback_name("", path)
    return (
        f"---\nname: {name}\ndescription: {name.replace('-', ' ')} skill\n---\n\n# {name}\n"
    )


def main():
    candidates = json.loads(
        (settings.DATA_DIR / "new_candidates.json").read_text(encoding="utf-8")
    )
    db = Database()
    existing = {(r["repo_full_name"], r["path"]): r for r in db.all_skills()}
    # 本轮新查到的真实仓库元数据
    meta_list = json.loads(
        (settings.DATA_DIR / "new_repo_meta.json").read_text(encoding="utf-8")
    )
    repo_meta = {r["full_name"]: r for r in meta_list}
    # 已有仓库名（避免用最小元数据覆盖已有真实 stars）
    known_repos = set()
    for row in db.all_skills():
        known_repos.add(row["repo_full_name"])
    categories = load_categories()
    patterns = load_patterns()

    added = 0
    skipped = 0
    for item in candidates:
        repo_name = item.get("repo")
        path = item.get("path")
        frag = item.get("fragment") or ""
        key = (repo_name, path)
        if key in existing:
            skipped += 1
            continue

        if repo_name in repo_meta:
            repo = repo_meta[repo_name]
            db.save_repo(repo)
        elif repo_name in known_repos:
            # 已有仓库，用最小占位仅为热度计算，不写回数据库
            repo = {
                "full_name": repo_name, "description": "", "stars": 0, "forks": 0,
                "open_issues": 0, "language": "", "license": "", "topics": [],
                "created_at": "", "pushed_at": "", "default_branch": "main",
                "url": f"https://github.com/{repo_name}",
            }
        else:
            repo = {
                "full_name": repo_name,
                "description": "(仓库元数据未采集，来自 GitHub 搜索快照)",
                "stars": 0, "forks": 0, "open_issues": 0, "language": "",
                "license": "", "topics": [], "created_at": "", "pushed_at": "",
                "default_branch": "main", "url": f"https://github.com/{repo_name}",
            }
            db.save_repo(repo)

        text = frag if frag.strip().startswith("---") else fallback_text(path)
        doc = parse_skill_file(text, path)
        category, _ = categorize(f"{doc.name} {doc.description}", categories)
        risk_level, findings = scan_risks(text, patterns)
        quality, _r, _m = score_quality(doc, repo, "")
        popularity = popularity_score(repo)
        chinese = any(
            kw in (doc.description + repo.get("description", ""))
            for kw in ("中文", "Chinese", "Qwen", "WorkBuddy", "通义", "国内")
        )
        source_url = (
            f"https://github.com/{repo_name}/blob/{repo.get('default_branch', 'main')}/"
            f"{quote(path, safe='/')}"
        )
        sid = db.save_skill({
            "repo_full_name": repo_name,
            "path": path,
            "name": doc.name,
            "description": doc.description,
            "category": category,
            "quality_score": quality,
            "risk_level": risk_level,
            "popularity_score": popularity,
            "chinese_friendly": chinese,
            "platforms": [],
            "install_commands": [],
            "source_url": source_url,
            "content": text,
            "parsed_json": doc.to_dict(),
        }, findings)
        added += 1

    db.conn.commit()
    total = db.counts()
    db.close()
    build_catalog()
    print("导入完成")
    print(f"  新增: {added}")
    print(f"  已存在跳过: {skipped}")
    print(f"  数据库技能总数: {total['skills']}")
    print(f"  仓库总数: {total['repos']}")


if __name__ == "__main__":
    main()
