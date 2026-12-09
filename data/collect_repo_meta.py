"""从会话记录里提取所有 search_repositories 结果，生成新仓库元数据快照。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TRANSCRIPT = Path(
    r"C:/Users/34439/.workbuddy/projects/c-Users-34439-WorkBuddy-2026-12-04-09-34-33/"
    r"9b7f9704-b398-4807-9e66-a946b7d527dd.jsonl"
)


def extract_obj(text):
    text = (text or "").strip()
    if text.startswith("{"):
        try:
            return json.loads(text)
        except Exception:
            return None
    m = re.search(r"Full output saved to:\s*(.+)", text)
    if m:
        p = Path(m.group(1).strip())
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                return None
    return None


def main():
    lines = TRANSCRIPT.read_text(encoding="utf-8").splitlines()
    repos = {}

    def add(item):
        fn = item.get("full_name")
        if not fn:
            return
        repos[fn] = {
            "full_name": fn,
            "description": item.get("description") or "",
            "stars": item.get("stargazers_count", 0),
            "forks": item.get("forks_count", 0),
            "open_issues": item.get("open_issues_count", 0),
            "language": item.get("language") or "",
            "license": "",
            "topics": item.get("topics") or [],
            "created_at": item.get("created_at") or "",
            "pushed_at": item.get("updated_at") or "",
            "default_branch": item.get("default_branch") or "main",
            "url": item.get("html_url") or f"https://github.com/{fn}",
        }

    for i, line in enumerate(lines):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("type") != "function_call" or d.get("name") != "DeferExecuteTool":
            continue
        args = d.get("arguments") or d.get("args") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                continue
        if args.get("toolName") != "mcp__github__search_repositories":
            continue
        for j in range(i + 1, min(i + 4, len(lines))):
            try:
                r = json.loads(lines[j])
            except Exception:
                continue
            if r.get("type") == "function_call_result":
                out = r.get("output") or r.get("result") or {}
                txt = out.get("text") if isinstance(out, dict) else str(out)
                obj = extract_obj(txt or "")
                if obj and "items" in obj:
                    for item in obj["items"]:
                        add(item)
                break

    out = DATA / "new_repo_meta.json"
    out.write_text(
        json.dumps(list(repos.values()), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("提取仓库元数据:", len(repos))
    top = sorted(repos.values(), key=lambda x: x["stars"], reverse=True)[:10]
    for r in top:
        print(f"  {r['stars']:>7,}  {r['full_name']}")


if __name__ == "__main__":
    main()
