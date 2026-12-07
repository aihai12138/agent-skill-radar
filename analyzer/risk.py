"""静态风险信号扫描。命中只代表需要人工看一眼，不做安全保证。"""
import re
from pathlib import Path

import yaml

from config.settings import RISK_PATTERNS_PATH

SEVERITY_ORDER = {"info": 0, "low": 1, "medium": 2, "high": 3}


def load_patterns(path=None):
    path = Path(path) if path else RISK_PATTERNS_PATH
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("patterns", [])


def scan_risks(text, patterns):
    content = text or ""
    lines = content.splitlines()
    findings = []
    for pattern in patterns:
        try:
            regex = re.compile(pattern.get("regex", ""))
        except re.error:
            continue
        matches = list(regex.finditer(content))
        if not matches:
            continue
        evidence = []
        for match in matches[:3]:
            line_no = content[:match.start()].count("\n") + 1
            line = lines[line_no - 1].strip() if line_no <= len(lines) else ""
            evidence.append(f"L{line_no}: {line[:160]}")
        findings.append({
            "rule_id": pattern.get("id", "unknown"),
            "label": pattern.get("label", pattern.get("id", "unknown")),
            "severity": pattern.get("severity", "info"),
            "count": len(matches),
            "evidence": evidence,
        })

    level = "low"
    for finding in findings:
        if SEVERITY_ORDER.get(finding["severity"], 0) >= 3:
            level = "high"
            break
        if SEVERITY_ORDER.get(finding["severity"], 0) >= 2:
            level = "medium"
    return level, findings
