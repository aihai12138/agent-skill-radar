"""收录「有趣的玩意」类技能：从 GitHub 真实仓库在线抓取，复用现有分析逻辑。

当前收录：狗头军师（shengjidaguai-china/goutoujunshi）。
走 GitHub API 拿元数据和 SKILL.md 原文；已有 (repo,path) 则跳过，幂等。
"""
import json
import sys
import urllib.request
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

UA = {"User-Agent": "agent-skill-radar/0.3", "Accept": "application/vnd.github+json"}

# (repo, SKILL.md 路径, 中文用途提纯)
FUN_SKILLS = [
    (
        "shengjidaguai-china/goutoujunshi",
        "SKILL.md",
        {
            "plain": "恋爱军师：先接住你的情绪，再拿聊天记录/截图分清事实和脑补，最后给你能直接发的话术和下一步。名字叫狗头，内核很清醒。",
            "need": "心动、暧昧、追求、冲突、冷淡、分手复合时，想有个人帮你冷静拆解关系、写一句得体的回复。",
            "avoid": "只是想听甜言蜜语、或想让它替你操控/读心对方——它明确不做这些，遇到危险会先让你保证安全。",
        },
    ),
]


def api_get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def raw_get(repo, branch, path):
    # 用 GitHub API 的 contents 端点（base64），不用 raw.githubusercontent.com
    url = f"https://api.github.com/repos/{repo}/contents/{quote(path, safe='/')}?ref={branch}"
    data = api_get(url)
    import base64
    return base64.b64decode(data["content"]).decode("utf-8")


def main():
    db = Database()
    existing = {(r["repo_full_name"], r["path"]) for r in db.all_skills()}
    categories = load_categories()
    patterns = load_patterns()
    usage = {}
    added = 0

    for repo_name, path, zh in FUN_SKILLS:
        if (repo_name, path) in existing:
            print(f"跳过（已收录）：{repo_name}/{path}")
            continue
        try:
            meta = api_get(f"https://api.github.com/repos/{repo_name}")
            text = raw_get(repo_name, meta.get("default_branch", "main"), path)
        except Exception as exc:
            print(f"抓取失败 {repo_name}：{exc}")
            continue

        repo = {
            "full_name": meta["full_name"],
            "description": meta.get("description") or "",
            "stars": meta.get("stargazers_count", 0),
            "forks": meta.get("forks_count", 0),
            "open_issues": meta.get("open_issues_count", 0),
            "language": meta.get("language"),
            "license": (meta.get("license") or {}).get("spdx_id"),
            "topics": meta.get("topics") or [],
            "created_at": meta.get("created_at"),
            "pushed_at": meta.get("pushed_at"),
            "default_branch": meta.get("default_branch", "main"),
            "url": meta.get("html_url"),
        }
        db.save_repo(repo)

        doc = parse_skill_file(text, path)
        category, _ = categorize(f"{doc.name} {doc.description}", categories)
        risk_level, findings = scan_risks(text, patterns)
        quality, _r, _m = score_quality(doc, repo, "")
        popularity = popularity_score(repo)
        source_url = (
            f"https://github.com/{repo_name}/blob/{repo['default_branch']}/"
            f"{quote(path, safe='/')}"
        )
        sid = db.save_skill({
            "repo_full_name": repo_name,
            "path": path,
            "name": doc.name or "goutoujunshi",
            "description": doc.description,
            "category": category,
            "quality_score": quality,
            "risk_level": risk_level,
            "popularity_score": popularity,
            "chinese_friendly": 1,
            "platforms": [],
            "install_commands": [],
            "source_url": source_url,
            "content": text,
            "parsed_json": doc.to_dict(),
        }, findings)
        usage[str(sid)] = zh
        added += 1
        print(f"收录：{doc.name} id={sid} stars={repo['stars']} risk={risk_level}")

    db.close()
    # 重建 catalog 会重置中文用途；按固定顺序恢复：usage_zh(667) -> usage_new(843) -> 本轮
    build_catalog()
    for script in ("data/build_usage_zh.py", "data/build_usage_new.py", "data/fix_goutoujunshi_usage.py", "data/build_fun_tags.py"):
        import subprocess
        subprocess.run([sys.executable, str(ROOT / script)], check=False, cwd=str(ROOT))
    if usage:
        inject_usage(usage)
    print(f"完成：新增 {added} 个，中文用途已恢复。")


def inject_usage(usage_map):
    """把新收录技能的中文用途注入两份 catalog.json。"""
    for rel in ("data/catalog.json", "skill-package/data/catalog.json"):
        path = ROOT / rel
        data = json.loads(path.read_text(encoding="utf-8"))
        for skill in data.get("skills", []):
            zh = usage_map.get(str(skill["id"]))
            if not zh:
                continue
            skill["plain_summary"] = zh["plain"]
            skill["need_if"] = zh["need"]
            skill["skip_if"] = zh["avoid"]
            skill["example_ask"] = f"帮我用 {skill['name']}：{zh['plain'].rstrip('。')}"
            skill["example_prompt"] = skill["example_ask"]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
