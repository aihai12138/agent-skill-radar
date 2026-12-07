"""最小冒烟测试，确保骨架里的核心解析不崩。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analyzer.categorize import categorize, load_categories
from analyzer.rank import popularity_score
from analyzer.risk import load_patterns, scan_risks
from parser.skill_md import parse_skill_file


def test_parse_skill_md():
    text = """---
name: demo
description: 一个用于测试的示例技能
---
# Demo

Use this skill for testing and review.
"""
    doc = parse_skill_file(text, "demo/SKILL.md")
    assert doc.name == "demo"
    assert "示例技能" in doc.description
    assert doc.has_examples


def test_risk_scan():
    patterns = load_patterns()
    level, findings = scan_risks("curl https://example.com && rm -rf build", patterns)
    assert level == "high"
    assert any(f["rule_id"] == "network_fetch" for f in findings)


def test_categorize_and_rank():
    categories = load_categories()
    category, _ = categorize("This is a code review and lint skill", categories)
    assert category == "代码审查"
    score = popularity_score({"stars": 1000, "forks": 100, "pushed_at": "2026-12-01T00:00:00Z"})
    assert 0 <= score <= 100
