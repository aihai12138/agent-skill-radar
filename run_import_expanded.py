"""把 GitHub 搜索快照（仓库 + 文件索引 + frontmatter 片段）扩充导入数据库。

- 已有完整正文的技能不覆盖；
- 索引里的新技能用 frontmatter 片段或路径推断入库；
- 所有记录都带真实仓库元数据、分类、热度、风险扫描（基于可得文本）。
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
from parser.skill_md import parse_skill_file
from report.build_catalog import build_catalog
from storage.database import Database
from parser.frontmatter import fallback_name


def load_json(path, default):
    p = Path(path)
    if not p.exists():
        return default
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def fallback_text(path):
    """没有片段时，用路径构造最小可读内容。"""
    name = fallback_name("", path)
    return (
        f"---\nname: {name}\ndescription: {name.replace('-', ' ')} skill\n---\n\n# {name}\n"
    )


def main():
    repos = load_json(settings.DATA_DIR / "github_repos_mcp.json", [])
    files = load_json(settings.DATA_DIR / "skill_files_mcp.json", [])
    fragments = load_json(settings.DATA_DIR / "skill_fragments.json", [])

    repo_map = {r["full_name"]: r for r in repos}
    frag_map = {(f["repo"], f["path"]): f.get("fragment", "") for f in fragments}

    db = Database()
    for repo in repos:
        db.save_repo(repo)

    existing = {(r["repo_full_name"], r["path"]): r for r in db.all_skills()}
    categories = load_categories()
    patterns = load_patterns()

    added = 0
    skipped = 0
    for item in files:
        repo_name = item.get("repo")
        path = item.get("path")
        repo = repo_map.get(repo_name)
        if not repo_name or not path:
            skipped += 1
            continue
        if not repo:
            # 搜索快照里出现、但未进入前 100 仓库元数据的小仓库：
            # 用最小真实元数据入库，stars/forks 记 0 并在描述里注明未采集。
            repo = {
                "full_name": repo_name,
                "description": "(仓库元数据未在热度快照中采集)",
                "stars": 0,
                "forks": 0,
                "open_issues": 0,
                "language": "",
                "license": "",
                "topics": [],
                "created_at": "",
                "pushed_at": "",
                "default_branch": "main",
                "url": f"https://github.com/{repo_name}",
            }
            db.save_repo(repo)
        key = (repo_name, path)
        if key in existing:
            # 若已有记录缺少描述且现在有片段，补一下描述
            frag = frag_map.get(key, "")
            if frag and not (existing[key].get("description") or "").strip():
                doc = parse_skill_file(frag, path)
                db.conn.execute(
                    "UPDATE skills SET name = ?, description = ? WHERE id = ?",
                    (doc.name, doc.description, existing[key]["id"]),
                )
            skipped += 1
            continue

        frag = frag_map.get(key, "")
        text = frag if frag and frag.strip().startswith("---") else fallback_text(path)
        doc = parse_skill_file(text, path)

        category, _ = categorize(f"{doc.name} {doc.description}", categories)
        if category == "其他":
            category, _ = categorize(f"{doc.description} {repo.get('description','')}", categories)

        risk_level, findings = scan_risks(text, patterns)
        quality, _reasons, _missing = score_quality(doc, repo, "")
        popularity = popularity_score(repo)
        installs = []
        platforms = []
        chinese = any(
            kw in (doc.description + repo.get("description", ""))
            for kw in ("中文", "Chinese", "Qwen", "WorkBuddy", "通义", "国内")
        )
        source_url = (
            f"https://github.com/{repo_name}/blob/{repo.get('default_branch','main')}/"
            f"{quote(path, safe='/')}"
        )

        db.save_skill({
            "repo_full_name": repo_name,
            "path": path,
            "name": doc.name,
            "description": doc.description,
            "category": category,
            "quality_score": quality,
            "risk_level": risk_level,
            "popularity_score": popularity,
            "chinese_friendly": chinese,
            "platforms": platforms,
            "install_commands": installs,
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
