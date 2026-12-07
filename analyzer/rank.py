"""热度更新加权排序。原始 Star/Fork/时间仍完整展示，不隐藏。"""
import math
from datetime import datetime, timezone

STAR_SCALE = math.log1p(300_000)
FORK_SCALE = math.log1p(50_000)


def _days_since(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return max(0, (datetime.now(timezone.utc) - dt).days)


def popularity_score(repo):
    stars = int(repo.get("stars") or 0)
    forks = int(repo.get("forks") or 0)
    star_component = min(1.0, math.log1p(stars) / STAR_SCALE)
    fork_component = min(1.0, math.log1p(forks) / FORK_SCALE)
    days = _days_since(repo.get("pushed_at"))
    freshness = 0.0 if days is None else max(0.0, 1.0 - days / 365.0)
    score = 100.0 * (0.60 * star_component + 0.25 * fork_component + 0.15 * freshness)
    return round(score, 1)


def rank_skills(rows):
    return sorted(
        rows,
        key=lambda row: (row.get("popularity_score") or 0, row.get("name") or ""),
        reverse=True,
    )
