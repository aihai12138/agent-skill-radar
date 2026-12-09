"""基于关键词的用途分类：词边界匹配、可解释、容易审计。"""
import re
from pathlib import Path

import yaml

from config.settings import CATEGORIES_PATH

_CJK = re.compile(r"[\u4e00-\u9fff]")


def load_categories(path=None):
    path = Path(path) if path else CATEGORIES_PATH
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("categories", [])


def count_hits(text, keyword):
    """统计一个关键词的命中次数。

    中文关键词用子串匹配（中文没有天然词边界）；英文关键词用词边界匹配，
    避免 ci 命中 pricing、ui 命中 building、react 命中 reactions 这类误伤。
    """
    keyword = str(keyword).strip().lower()
    if not keyword:
        return 0
    if _CJK.search(keyword):
        return text.count(keyword)
    pattern = r"(?<![a-z0-9])" + re.escape(keyword) + r"(?![a-z0-9])"
    return len(re.findall(pattern, text))


def categorize(text, categories):
    lower = (text or "").lower()
    scores = []
    for category in categories:
        score = sum(count_hits(lower, kw) for kw in category.get("keywords", []))
        scores.append((category.get("name", "其他"), score))
    scores.sort(key=lambda item: item[1], reverse=True)
    if not scores or scores[0][1] == 0:
        return "其他", scores
    return scores[0][0], scores
