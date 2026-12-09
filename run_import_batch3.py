"""第三批导入：从 Code Search 片段里提取多种真实描述信号，走标准分析流程。

信号优先级：frontmatter description > 中文 trigger_keywords/scenarios > 正文描述句。
只有能拿到真实描述信号的才导入；纯代码/表格碎片跳过。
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
KEY_RE = re.compile(r"^\s*[A-Za-z_-]+:")


def multiline_value(lines, idx, inline):
    """取 frontmatter 键的多行值（支持 | 块和续行）。"""
    parts = []
    val = (inline or "").strip().strip("'\"")
    if val in ("|", ">"):
        val = ""
    if val:
        parts.append(val)
    for line in lines[idx + 1:]:
        if KEY_RE.match(line):
            break
        if not line.strip():
            if parts:
                break
            continue
        if line.startswith((" ", "\t", "- ")):
            parts.append(line.strip().lstrip("- ").strip("'\""))
        elif not parts:
            break
        else:
            break
    return " ".join(p for p in parts if p).strip()


def extract(frag, path):
    lines = [ln.rstrip() for ln in (frag or "").splitlines()]
    name = None
    desc = None
    signals = []

    for i, line in enumerate(lines):
        m = NAME_RE.match(line)
        if m and not name:
            name = m.group(1)
        m = re.match(r"^\s*description:\s*(.*)$", line)
        if m and not desc:
            v = multiline_value(lines, i, m.group(1))
            if len(v) > 15:
                desc = v

    # 中文触发词/场景词本身就是真实用途信号
    for i, line in enumerate(lines):
        m = re.match(r"^\s*(?:trigger_keywords|scenarios|tags|category):\s*(.*)$", line)
        if m:
            v = multiline_value(lines, i, m.group(1))
            zh = re.findall(r"[\u4e00-\u9fff]{2,12}", v)
            if len(zh) >= 2:
                signals.append("、".join(dict.fromkeys(zh))[:80])

    # 正文开头的描述句（排除表格、代码块、标题）
    for line in lines:
        s = line.strip()
        if not s or s.startswith(("|", "#", "```", "- ", "* ", ">", "$")):
            continue
        if re.match(r"^(A |An |This |The |Use when|When the user|当|用于|提供|覆盖|帮助)", s) and len(s) > 30:
            signals.append(s[:300])
            break

    if not desc and signals:
        desc = signals[0]
    if desc and len(desc) > 400:
        desc = desc[:400]
    if not name:
        parts = [p for p in path.split("/")[:-1] if p and p.lower() not in ("skills", "skill")]
        name = parts[-1] if parts else "unnamed-skill"
    return name, desc


def main():
    candidates = json.loads(
        (settings.DATA_DIR / "batch3_candidates.json").read_text(encoding="utf-8")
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

        if repo_name not in repo_meta:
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
    build_catalog()
    import subprocess
    for script in (
        "data/build_usage_zh.py", "data/build_usage_new.py",
        "data/fix_goutoujunshi_usage.py", "data/build_usage_batch2.py",
        "data/build_fun_tags.py",
    ):
        subprocess.run([sys.executable, str(ROOT / script)], check=False, cwd=str(ROOT))


if __name__ == "__main__":
    main()
