"""汇总所有 GitHub Code Search 结果（落盘文件 + 会话内小结果）为新增候选。"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TOOL_RESULTS = Path(
    r"C:/Users/34439/.workbuddy/projects/c-Users-34439-WorkBuddy-2026-12-04-09-34-33/"
    r"9b7f9704-b398-4807-9e66-a946b7d527dd/tool-results"
)
TRANSCRIPT = Path(
    r"C:/Users/34439/.workbuddy/projects/c-Users-34439-WorkBuddy-2026-12-04-09-34-33/"
    r"9b7f9704-b398-4807-9e66-a946b7d527dd.jsonl"
)

START_RE = re.compile(r'\{\s*"incomplete_results"\s*:')


def texts(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v)


def parse_embedded(text):
    out = []
    for m in START_RE.finditer(text):
        try:
            obj, _ = json.JSONDecoder().raw_decode(text[m.start():])
        except Exception:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("items"), list):
            out.append(obj)
    return out


def frag_score(frag):
    """片段信息量打分：frontmatter 描述 > 中文触发词 > 长正文。"""
    if not frag:
        return 0
    s = 1
    if re.search(r"description\s*:", frag):
        s += 10
    if re.search(r"[\u4e00-\u9fff]{4,}", frag):
        s += 3
    if "Use when" in frag or "when the user" in frag:
        s += 2
    s += min(len(frag) // 200, 5)
    return s


def main():
    merged = {}

    def add(repo, path, frag):
        if not repo or not path or "/" not in path:
            return
        key = (repo, path)
        if frag_score(frag) > frag_score(merged.get(key, "")):
            merged[key] = frag.strip()

    files = sorted(TOOL_RESULTS.glob("mcp-github-search_code-*.txt"))
    sessions = []
    for f in files:
        try:
            sessions.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception:
            pass
    print(f"落盘结果文件: {len(files)}")

    if TRANSCRIPT.exists():
        for line in TRANSCRIPT.open(encoding="utf-8"):
            if "incomplete_results" not in line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            for t in texts(rec.get("output")):
                sessions.extend(parse_embedded(t))
    print(f"结果集总数: {len(sessions)}")

    total_items = 0
    for data in sessions:
        items = data.get("items", [])
        total_items += len(items)
        for item in items:
            repo = item.get("repository")
            path = item.get("path")
            frags = [tm.get("fragment", "") for tm in (item.get("text_matches") or []) if tm.get("fragment")]
            add(repo, path, "\n".join(frags))
    print(f"原始结果条目: {total_items}")
    print(f"按 (repo,path) 去重后: {len(merged)}")

    cat = json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))
    existing = {(s["repo"], s["path"]) for s in cat["skills"]}
    new = [
        {"repo": r, "path": p, "fragment": f}
        for (r, p), f in sorted(merged.items())
        if (r, p) not in existing
    ]
    out = DATA / "batch3_candidates.json"
    out.write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"新增候选: {len(new)}（现有 catalog {len(existing)}）")
    print("涉及仓库:", len({x["repo"] for x in new}))
    print("Top 10 仓库:", Counter(x["repo"] for x in new).most_common(10))


if __name__ == "__main__":
    main()
