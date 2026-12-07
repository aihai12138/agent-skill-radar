"""基于关键词的用途分类：简单、可解释、容易审计。"""
from pathlib import Path

import yaml

from config.settings import CATEGORIES_PATH


def load_categories(path=None):
    path = Path(path) if path else CATEGORIES_PATH
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("categories", [])


def categorize(text, categories):
    lower = (text or "").lower()
    scores = []
    for category in categories:
        score = sum(lower.count(str(keyword).lower()) for keyword in category.get("keywords", []))
        scores.append((category.get("name", "其他"), score))
    scores.sort(key=lambda item: item[1], reverse=True)
    if not scores or scores[0][1] == 0:
        return "其他", scores
    return scores[0][0], scores
