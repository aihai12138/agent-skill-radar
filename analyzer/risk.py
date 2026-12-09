"""静态风险信号扫描。命中只代表需要人工看一眼，不做安全保证。

位置感知（v2）：
- 代码块（``` 围栏）里的 curl / rm -rf / os.environ 等 = 可执行信号，按原级别算。
- 说明文字里提到同样的词 = 文档在教人用，降为 info（标签加"文档提及"）。

这样 claude-api 这类"教人用 API"的参考文档不会被判成高风险技能。
"""
import re
from pathlib import Path

import yaml

from config.settings import RISK_PATTERNS_PATH

SEVERITY_ORDER = {"info": 0, "low": 1, "medium": 2, "high": 3}

# 这些规则只有在代码块里命中才算真信号；出现在说明文字里只是文档提及
CODE_SENSITIVE = {"shell_exec", "network_fetch", "secret_access", "destructive_command"}


def load_patterns(path=None):
    path = Path(path) if path else RISK_PATTERNS_PATH
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("patterns", [])


def _fence_lines(lines):
    """代码块围栏内的行号（1-based）。"""
    inside = False
    result = set()
    for i, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            inside = not inside
            continue
        if inside:
            result.add(i)
    return result


def _frontmatter_lines(lines):
    """frontmatter 区域行号（1-based）。"""
    if not lines or not lines[0].strip().lstrip("\ufeff").startswith("---"):
        return set()
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    return set(range(1, end + 1)) if end else set()


# 行首出现命令动词，且后面跟的是该动词的合法实参，才算“正在执行”。
# 按动词分别约束后续内容，避免 "Bash and text editor tools..." 被误判。
_COMMAND_START = re.compile(
    r"^\s*(?:```\w*\s+)?(?:sudo\s+)?(?:"
    r"curl(?=\s+(?:-\w|https?://))|"
    r"wget(?=\s+(?:-\w|https?://))|"
    r"rm(?=\s+(?:-[rf]|/|\$))|"
    r"(?:bash|sh|zsh)(?=\s+(?:-[cexu]|\S*\.sh|/|\$))|"
    r"python3?(?=\s+(?:-[cm]|\S*\.py))|"
    r"pip3?(?=\s+(?:install|i)\b)|"
    r"npm(?=\s+(?:install|i|run|ci|add|exec)\b)|"
    r"npx(?=\s+\S)|"
    r"git(?=\s+(?:clone|pull|push|fetch|checkout|add|commit|status)\b)|"
    r"powershell(?=\s+-(?:\w+)|(?:\s+(?:Get|Set|Remove|New|Invoke|Test|Write|Read)-))|"
    r"cmd\.exe(?=\s+/c\b)|"
    r"(?:del|format)(?=\s+[/\w])"
    r")",
    re.IGNORECASE,
)


def _is_command_line(line):
    """去掉 markdown 列表/引用符号后，看是否以‘命令动词 + 合法实参’开头。
    注释行（# 开头，含 shebang）不算执行命令。"""
    cleaned = re.sub(r"^\s*(?:[-*+]\s+|\d+\.\s+|>\s*)+", "", line)
    cleaned = cleaned.replace("**", "").strip()
    if cleaned.startswith("#"):
        return False
    return bool(_COMMAND_START.match(cleaned))


def _locate(content, matches):
    """把命中按 可执行 / 说明文字 分组，返回 (lines, in_code, in_text)。"""
    lines = content.splitlines()
    code = _fence_lines(lines)
    fm = _frontmatter_lines(lines)
    in_code, in_text = [], []
    for m in matches:
        lineno = content[:m.start()].count("\n") + 1
        line = lines[lineno - 1]
        is_comment = line.strip().startswith("#")
        in_block = lineno in code
        # 代码块里的注释/说明行不算执行命令；正文里的命令行才算
        if in_block:
            is_exec = not is_comment
        else:
            is_exec = lineno not in fm and _is_command_line(line)
        target = in_code if is_exec else in_text
        target.append((lineno, m))
    return lines, in_code, in_text


def _finding(pattern, matches, lines, severity, location):
    evidence = []
    for lineno, _ in matches[:3]:
        line = lines[lineno - 1].strip() if lineno <= len(lines) else ""
        evidence.append(f"L{lineno}: {line[:160]}")
    return {
        "rule_id": pattern.get("id", "unknown"),
        "label": pattern.get("label", pattern.get("id", "unknown")),
        "severity": severity,
        "count": len(matches),
        "location": location,
        "lines": [ln for ln, _ in matches[:3]],
        "evidence": evidence,
    }


def scan_risks(text, patterns, source_url=""):
    content = text or ""
    findings = []
    for pattern in patterns:
        try:
            regex = re.compile(pattern.get("regex", ""))
        except re.error:
            continue
        matches = list(regex.finditer(content))
        if not matches:
            continue

        lines, in_code, in_text = _locate(content, matches)
        rule_id = pattern.get("id", "unknown")
        base_sev = pattern.get("severity", "info")

        if in_code:
            findings.append(_finding(pattern, in_code, lines, base_sev, "代码块"))
        if in_text:
            if rule_id in CODE_SENSITIVE and base_sev in ("medium", "high"):
                downgraded = dict(pattern)
                downgraded["label"] = "文档提及" + pattern.get("label", "")
                findings.append(_finding(downgraded, in_text, lines, "info", "说明文字"))
            else:
                findings.append(_finding(pattern, in_text, lines, base_sev, "说明文字"))

    level = "low"
    for finding in findings:
        if SEVERITY_ORDER.get(finding["severity"], 0) >= 3:
            level = "high"
            break
        if SEVERITY_ORDER.get(finding["severity"], 0) >= 2:
            level = "medium"
    return level, findings
