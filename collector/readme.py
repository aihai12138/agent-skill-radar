"""从 README 中抽取安装命令、兼容平台和中文线索。"""
import re

INSTALL_RE = re.compile(
    r"npx\s+skills\s+add|git\s+clone|npm\s+(?:i|install)|pip\s+install|cp\s+-r|ln\s+-s",
    re.IGNORECASE,
)

PLATFORM_KEYWORDS = {
    "Claude Code": ["claude code", "claude-code"],
    "Codex": ["codex", "openai codex"],
    "Cursor": ["cursor"],
    "OpenCode": ["opencode"],
    "Gemini": ["gemini"],
    "WorkBuddy": ["workbuddy"],
    "Qwen": ["qwen", "通义"],
    "Hermes": ["hermes"],
    "Antigravity": ["antigravity"],
}

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
CN_ECOSYSTEM_RE = re.compile(r"workbuddy|qwen|通义|deepseek|智谱|glm|国内|中文", re.IGNORECASE)


def extract_install_commands(text):
    commands = []
    for line in (text or "").splitlines():
        stripped = line.strip("- `* ")
        if INSTALL_RE.search(stripped) and len(stripped) < 240:
            commands.append(stripped)
    return list(dict.fromkeys(commands))[:10]


def extract_platforms(text):
    lower = (text or "").lower()
    return [name for name, keywords in PLATFORM_KEYWORDS.items()
            if any(keyword in lower for keyword in keywords)]


def is_chinese_friendly(text):
    content = text or ""
    return bool(CJK_RE.search(content) or CN_ECOSYSTEM_RE.search(content))
