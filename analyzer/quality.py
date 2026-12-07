"""文档完整度与维护状态评分。只做规则判断，输出理由。"""
from datetime import datetime, timezone

WEIGHTS = {
    "frontmatter": 0.15,
    "description": 0.15,
    "examples": 0.15,
    "install": 0.10,
    "substance": 0.15,
    "license": 0.10,
    "fresh": 0.20,
}


def _days_since(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return max(0, (datetime.now(timezone.utc) - dt).days)


def score_quality(doc, repo, readme_text):
    checks = {
        "frontmatter": bool(doc.frontmatter),
        "description": len(doc.description or "") >= 40,
        "examples": doc.has_examples or bool(readme_text and "example" in readme_text.lower()),
        "install": doc.has_install or bool(readme_text and "install" in readme_text.lower()),
        "substance": doc.line_count >= 40 and doc.code_blocks >= 1,
        "license": bool(repo.get("license")),
        "fresh": (_days_since(repo.get("pushed_at")) or 9999) <= 180,
    }
    score = sum(WEIGHTS[key] for key, ok in checks.items() if ok)
    reasons = [key for key, ok in checks.items() if ok]
    missing = [key for key, ok in checks.items() if not ok]
    return round(score, 3), reasons, missing
