"""解析 SKILL.md 顶部的 YAML frontmatter。"""
from pathlib import Path

import yaml


def parse_frontmatter(text):
    """返回 (metadata, body)。解析失败时返回 ({}, 原文)，不抛异常。"""
    content = text or ""
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    try:
        metadata = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return {}, content
    if not isinstance(metadata, dict):
        metadata = {}
    return metadata, parts[2].lstrip("\n")


def fallback_name(text, path):
    heading = next(
        (line[2:].strip() for line in text.splitlines() if line.startswith("# ")),
        None,
    )
    if heading:
        return heading
    parts = [part for part in Path(path).parts[:-1] if part and not part.startswith(".")]
    return parts[-1] if parts else "unnamed-skill"
