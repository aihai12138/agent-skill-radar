"""从 SQLite 导出 catalog.json 和 CATALOG.md。"""
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

from analyzer.usage import build_usage
from config.settings import CATALOG_MD_PATH, CATALOG_PATH, ROOT, SKILL_CATALOG_PATH
from storage.database import Database

PLAIN_PATH = ROOT / "skill-package" / "references" / "plain_language.json"


def _loads(value, default):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default
    return value or default


def _evidence_with_url(evidence_list, source_url):
    """把 'L135: xxx' 证据升级成带 GitHub 跳转链接的对象。"""
    out = []
    for ev in _loads(evidence_list, []):
        item = {"text": ev}
        m = re.match(r"L(\d+):", str(ev))
        if m and source_url:
            # blob 链接加 #L135 可跳到原文对应行；blob 没有行号时用 #L
            item["url"] = f"{source_url}#L{m.group(1)}"
        out.append(item)
    return out


def _load_plain():
    with open(PLAIN_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _cell(value):
    return str(value or "").replace("|", "\\|").replace("\n", " ")


def build_catalog(db=None):
    own_db = db is None
    db = db or Database()
    rows = db.all_skills()
    plain_map = _load_plain()

    def _grade(text):
        length = len((text or "").strip())
        if length > 500:
            return "完整正文"
        if length > 100:
            return "说明片段"
        return "仅索引"

    skills = []
    for row in rows:
        detail = db.get_skill(row["id"]) or {}
        usage = build_usage(row.get("name") or "", row.get("description") or "")
        skills.append({
            "id": row["id"],
            "name": row["name"],
            "repo": row["repo_full_name"],
            "path": row["path"],
            "category": row["category"],
            "description": row["description"],
            "content_grade": _grade(row.get("content")),
            "plain_summary": usage["plain_summary"],
            "need_if": usage["need_if"],
            "skip_if": usage["avoid_if"],
            "example_ask": usage["example_prompt"],
            "usage_source": usage["source"],
            "stars": row.get("stars") or 0,
            "forks": row.get("forks") or 0,
            "pushed_at": row.get("pushed_at") or "",
            "popularity_score": row.get("popularity_score") or 0,
            "quality_score": row.get("quality_score") or 0,
            "risk_level": row.get("risk_level") or "low",
            "chinese_friendly": bool(row.get("chinese_friendly")),
            "platforms": _loads(row.get("platforms"), []),
            "install_commands": _loads(row.get("install_commands"), []),
            "source_url": row.get("source_url") or "",
            "findings": [
                {
                    "rule_id": f.get("rule_id"),
                    "label": f.get("label"),
                    "severity": f.get("severity"),
                    "count": f.get("count", 0),
                    "location": f.get("location") or "未标注",
                    "evidence": _loads(f.get("evidence"), []),
                    "evidence_links": _evidence_with_url(
                        f.get("evidence"), row.get("source_url") or ""
                    ),
                }
                for f in detail.get("findings", [])
            ],
            "collected_at": row.get("collected_at") or "",
        })

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(skills),
        "ranking": "popularity_with_freshness",
        "skills": skills,
    }

    for path in (CATALOG_PATH, SKILL_CATALOG_PATH):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    grouped = defaultdict(list)
    for skill in skills:
        grouped[skill["category"] or "其他"].append(skill)

    grade_counts = Counter(s["content_grade"] for s in skills)
    lines = [
        "# Agent Skill 目录",
        "",
        "这是从公开 GitHub 仓库里整理的真实 AI 技能清单，按用途分类、默认热度优先排序。",
        "每个技能都标了：分类、热度、数据完整程度、中文友好、风险提示。热度不等于质量，风险提示不等于安全认证。",
        "",
        "想更直观地看着用？打开 Streamlit 看板：`streamlit run web/app.py`；",
        "想让 AI 帮你挑？复制这句发给它：",
        "`请帮我把 https://github.com/aihai12138/agent-skill-radar 仓库里的 skill-package 安装成 agent-skill-radar 技能。`",
        "",
        f"生成时间：{payload['generated_at']}",
        "",
        f"共收录 {len(skills)} 个技能，来自 {len({s['repo'] for s in skills})} 个仓库。",
        "数据完整程度：" + "、".join(
            f"{g} {grade_counts.get(g, 0)} 个" for g in ("完整正文", "说明片段", "仅索引")
        ) + "。",
        "默认排序：热度优先（Star / Fork + 近期更新加权）。风险标签只提示，不代表安全认证。",
        "",
    ]

    for category in sorted(grouped):
        items = sorted(
            grouped[category],
            key=lambda s: (s["popularity_score"], s["name"]),
            reverse=True,
        )[:5]
        lines.extend([
            f"## {category}",
            "",
            "| 排名 | 技能 | 仓库 | Star | 热度 | 数据 | 中文友好 | 风险 |",
            "|---|---|---|---:|---:|---|---|---|",
        ])
        for index, skill in enumerate(items, 1):
            lines.append(
                "| {rank} | [{name}]({url}) | {repo} | {stars:,} | {score:.1f} | {grade} | {zh} | {risk} |".format(
                    rank=index,
                    name=_cell(skill["name"]),
                    url=skill["source_url"],
                    repo=_cell(skill["repo"]),
                    stars=skill["stars"],
                    score=skill["popularity_score"],
                    grade=_cell(skill.get("content_grade", "仅索引")),
                    zh="是" if skill["chinese_friendly"] else "否",
                    risk=_cell(skill["risk_level"]),
                )
            )
        lines.append("")

    with open(CATALOG_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    if own_db:
        db.close()

    return payload
