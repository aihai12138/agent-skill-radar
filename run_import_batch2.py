"""第二批大规模导入：从 Code Search fragment 提取有 description 的候选，走标准分析流程。

只导入能从 fragment 提取到真实 name/description 的条目（约 273 条），
纯正文碎片（无 description）跳过——导进去也是噪声。
仓库有真实元数据的用真实值，其余用最小元数据（stars=0，描述注明未采集）。
幂等：已有 (repo,path) 跳过。
"""
import json
import re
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

NAME_RE = re.compile(r"^\s*name:\s*['\"]?([A-Za-z0-9_.-]+)", re.M)
DESC_RE = re.compile(
    r"^\s*description:\s*['\"]?(.+?)(?:\n[A-Za-z_-]+:|\n\n|$)", re.M | re.S
)


def extract(frag, path):
    m = NAME_RE.search(frag)
    name = m.group(1) if m else None
    m = DESC_RE.search(frag)
    desc = m.group(1).strip().rstrip("'\"") if m else None
    if desc and len(desc) > 400:
        desc = desc[:400]
    return name, desc


def main():
    candidates = json.loads(
        (settings.DATA_DIR / "batch2_candidates.json").read_text(encoding="utf-8")
    )
    meta_list = json.loads(
        (settings.DATA_DIR / "new_repo_meta.json").read_text(encoding="utf-8")
    )
    repo_meta = {r["full_name"]: r for r in meta_list}

    db = Database()
    existing = {(r["repo_full_name"], r["path"]) for r in db.all_skills()}
    categories = load_categories()
    patterns = load_patterns()

    added = 0
    skipped_dup = 0
    skipped_no_desc = 0
    for item in candidates:
        repo_name = item.get("repo")
        path = item.get("path")
        frag = item.get("fragment") or ""
        if (repo_name, path) in existing:
            skipped_dup += 1
            continue
        name, desc = extract(frag, path)
        if not desc or len(desc) <= 15:
            skipped_no_desc += 1
            continue
        if not name:
            parts = [p for p in path.split("/")[:-1] if p]
            name = parts[-1] if parts else "unnamed-skill"

        if repo_name not in repo_meta:
            # 最小真实元数据：仓库名来自 GitHub 搜索结果（真实），stars 未采集
            repo_meta[repo_name] = {
                "full_name": repo_name,
                "description": "(仓库元数据未采集，来自 GitHub Code Search 快照)",
                "stars": 0, "forks": 0, "open_issues": 0,
                "language": "", "license": "", "topics": [],
                "created_at": "", "pushed_at": "", "default_branch": "main",
                "url": f"https://github.com/{repo_name}",
            }
        repo = repo_meta[repo_name]
        db.save_repo(repo)

        # 用提取到的 name/description 构造干净 frontmatter，正文放原片段
        text = f"---\nname: {name}\ndescription: {json.dumps(desc, ensure_ascii=False)}\n---\n\n{frag}"
        doc = parse_skill_file(text, path)
        category, _ = categorize(f"{doc.name} {doc.description}", categories)
        risk_level, findings = scan_risks(text, patterns)
        quality, _r, _m = score_quality(doc, repo, "")
        popularity = popularity_score(repo)
        source_url = (
            f"https://github.com/{repo_name}/blob/{repo.get('default_branch', 'main')}/"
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
            "chinese_friendly": 0,
            "platforms": [],
            "install_commands": [],
            "source_url": source_url,
            "content": text,
            "parsed_json": doc.to_dict(),
        }, findings)
        added += 1

    total = db.counts()
    db.close()
    print(f"导入完成：新增 {added}，重复跳过 {skipped_dup}，无描述跳过 {skipped_no_desc}")
    print(f"数据库技能总数: {total['skills']}")
    # 重建 catalog + 按顺序恢复中文用途/趣味标签
    build_catalog()
    import subprocess
    for script in ("data/build_usage_zh.py", "data/build_usage_new.py", "data/fix_goutoujunshi_usage.py", "data/build_usage_batch2.py", "data/build_fun_tags.py"):
        subprocess.run([sys.executable, str(ROOT / script)], check=False, cwd=str(ROOT))


if __name__ == "__main__":
    main()
