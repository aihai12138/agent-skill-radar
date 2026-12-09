"""从每个 skill 自己的 description 提纯用途，讲成人话。

原则：不编造、不硬翻译。description 里有的就抽出来重新排版、加中文路标；
抽不到的部分如实展示原文。分类只当筛选标签，不参与用途生成。

做三件事：
1. 把「它做什么」的第一句提到最前面，做动词开头的用途句；
2. 把 Use when / Use for / When the user 之类的触发句单独抽出来；
3. 把 not for / instead 之类的排除句单独抽出来。
"""
import re

# 常见动作词 -> 中文动作标签（只用于路标，不做全文替换）
ACTION_LABELS = (
    ("review", "审查"), ("audit", "审察"), ("analyze", "分析"), ("analyse", "分析"),
    ("check", "检查"), ("fix", "修复"), ("debug", "排查"), ("test", "测试"),
    ("design", "设计"), ("create", "创建"), ("build", "搭建"), ("generate", "生成"),
    ("write", "撰写"), ("edit", "编辑"), ("extract", "提取"), ("optimize", "优化"),
    ("search", "搜索"), ("find", "查找"), ("research", "调研"), ("plan", "规划"),
    ("manage", "管理"), ("convert", "转换"), ("diagnose", "诊断"),
    ("reverse", "逆向"), ("summarize", "总结"), ("translate", "翻译"),
    ("prepare", "准备"), ("format", "格式化"), ("validate", "校验"),
    ("improve", "改进"), ("remove", "移除"), ("monitor", "监控"),
)

TRIGGER_PATTERNS = (
    r"\buse when\b", r"\buse for\b", r"\bwhen the user (?:wants|asks|needs|says|asks for)\b",
    r"\bwhen user\b", r"\buse this skill\b", r"\buse it\b", r"\bshould be used\b",
)

EXCLUDE_PATTERNS = (
    r"\bnot for\b", r"\bdon't use\b", r"\bdo not use\b", r"\bavoid\b", r"\buse .+ instead\b",
)

_SENT_SPLIT = re.compile(r"(?<=[.;])\s+|\s+-\s+")


def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip(" ;,-—")


def _sentences(text):
    return [s.strip() for s in _SENT_SPLIT.split(text or "") if s.strip()]


def _action_label(text):
    """给用途句配一个中文动作路标，不改变句子本身。"""
    lower = (text or "").lower()
    for en, zh in ACTION_LABELS:
        if re.search(r"\b" + re.escape(en) + r"\b", lower):
            return zh
    return "用途"


def _slice_after(description, patterns):
    """按句式抓片段，返回去掉引导词后的内容。"""
    hits = []
    for pattern in patterns:
        for match in re.finditer(pattern, description, flags=re.IGNORECASE):
            tail = description[match.end():]
            end = len(tail)
            for sep in (".", ";"):
                pos = tail.find(sep)
                if pos != -1:
                    end = min(end, pos)
            fragment = _clean(tail[:end])
            if fragment and len(fragment) > 3:
                hits.append(fragment)
    return hits


def _dedupe(items):
    seen, result = set(), []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def build_usage(name, description):
    """生成一个 skill 专属的用途说明。

    返回 dict: plain_summary / need_if / avoid_if / example_prompt / source
    """
    description = _clean(description)
    if not description:
        return {
            "plain_summary": "作者没有写用途说明，请打开源文件看一眼。",
            "need_if": "暂时无法判断，建议先看源文件。",
            "avoid_if": "暂时无法判断。",
            "example_prompt": f"帮我看看 {name} 这个技能是做什么的",
            "source": "raw",
        }

    sents = _sentences(description)
    triggers = _dedupe(_slice_after(description, TRIGGER_PATTERNS))
    excludes = _dedupe(_slice_after(description, EXCLUDE_PATTERNS))

    # 路径别名（description 只是 ../../xxx.md）没有真实用途，如实标注
    if re.fullmatch(r"[\w./\-]+\.md", description.strip()):
        return {
            "plain_summary": "这个 skill 只有一个指向别处的路径，没有独立用途说明，建议看它指向的文件。",
            "need_if": "你要找的是它指向的那个命令/技能本身。",
            "avoid_if": "别把它当独立功能安装。",
            "example_prompt": f"帮我看看 {name} 指向的那个技能是做什么的",
            "source": "alias",
        }

    # 用途句：取第一句。若第一句是触发句，触发句里的宾语本身就是用途
    lead = sents[0] if sents else description[:120]
    lead = re.sub(
        r"^(when the user (?:wants|asks|needs|says|asks for)|when user|use when|use for)\s+",
        "",
        lead,
        flags=re.IGNORECASE,
    )
    lead = re.sub(r"^to\s+", "", lead, flags=re.IGNORECASE) if lead.startswith("to ") else lead
    lead = lead.strip(" :;,")
    if not lead:
        lead = description[:120]

    label = _action_label(lead)
    plain_summary = f"【{label}】用途：{lead.rstrip('.。')}。"

    if triggers:
        need_if = "适合这些情况：" + "；".join(t.rstrip(".") for t in triggers[:2]) + "。"
    else:
        need_if = "作者没写明触发条件，看上面的用途句判断就好。"

    if excludes:
        avoid_if = "这些情况先别用：" + "；".join(e.rstrip(".") for e in excludes[:2]) + "。"
    else:
        avoid_if = "作者没写明不适用场景，拿不准就先看源文件。"

    example_prompt = f"帮我用 {name}：{lead[:60].rstrip('。.')}"

    return {
        "plain_summary": plain_summary,
        "need_if": need_if,
        "avoid_if": avoid_if,
        "example_prompt": example_prompt,
        "source": "rule",
    }
