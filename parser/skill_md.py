"""把 SKILL.md 原文解析成结构化字段。"""
import re
from dataclasses import asdict, dataclass, field
from typing import Dict, List

from parser.frontmatter import fallback_name, parse_frontmatter

URL_RE = re.compile(r"https?://[^\s)>]+")
INSTALL_RE = re.compile(r"npx\s+skills\s+add|git\s+clone|pip\s+install|npm\s+i", re.IGNORECASE)
EXAMPLE_RE = re.compile(r"example|usage|示例|用法|案例", re.IGNORECASE)


@dataclass
class SkillDoc:
    path: str
    name: str
    description: str
    frontmatter: Dict
    body: str
    line_count: int
    code_blocks: int
    has_examples: bool
    has_install: bool
    external_urls: List[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


def _first_paragraph(body):
    for block in re.split(r"\n\s*\n", body):
        line = block.strip()
        if line and not line.startswith(("#", "---", "```")):
            return line.replace("\n", " ")[:400]
    return "暂无描述"


def parse_skill_file(text, path):
    metadata, body = parse_frontmatter(text or "")
    name = metadata.get("name") or fallback_name(body, path)
    description = metadata.get("description") or _first_paragraph(body)
    return SkillDoc(
        path=path,
        name=str(name),
        description=str(description),
        frontmatter=metadata,
        body=body,
        line_count=len((text or "").splitlines()),
        code_blocks=(text or "").count("```") // 2,
        has_examples=bool(EXAMPLE_RE.search(text or "")),
        has_install=bool(INSTALL_RE.search(text or "")),
        external_urls=sorted(set(URL_RE.findall(text or "")))[:20],
    )
