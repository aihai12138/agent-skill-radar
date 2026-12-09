"""从会话记录里提取所有 GitHub code search 结果，合并去重，生成新增候选。

- 解析 jsonl 中 DeferExecuteTool -> mcp__github__search_code 的调用与结果
- 提取 (repo, path, fragment)，按 (repo, path) 去重，优先保留带 frontmatter 的片段
- 与现有 catalog 去重，输出新增候选 data/new_candidates.json
"""
import io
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
    """function_call_result 的 output.text 可能是 JSON 或 persisted-output。"""
    text = text.strip()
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
    merged = {}  # (repo, path) -> best fragment

    def add_item(repo, path, frag):
        if not repo or not path:
            return
        key = (repo, path)
        old = merged.get(key, "")
        # 优先保留带 frontmatter 的片段
        new_score = 2 if (frag or "").lstrip().startswith("---") else (1 if frag else 0)
        old_score = 2 if old.lstrip().startswith("---") else (1 if old else 0)
        if new_score >= old_score and frag:
            merged[key] = frag.strip()
        elif key not in merged:
            merged[key] = ""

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
        if args.get("toolName") != "mcp__github__search_code":
            continue
        # 找紧随其后的结果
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
                        repo = item.get("repository")
                        path = item.get("path")
                        frag = ""
                        tm = item.get("text_matches") or []
                        if tm:
                            # 拼接所有片段，取信息最全的
                            frags = [x.get("fragment", "") for x in tm if x.get("fragment")]
                            frag = "\n".join(frags)
                        add_item(repo, path, frag)
                break

    print("搜索结果去重后总数:", len(merged))

    # 现有 catalog 去重
    cat = json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))
    existing = {(s["repo"], s["path"]) for s in cat["skills"]}
    print("现有 catalog:", len(existing))

    new = []
    for (repo, path), frag in sorted(merged.items()):
        if (repo, path) not in existing:
            new.append({"repo": repo, "path": path, "fragment": frag})

    out = DATA / "new_candidates.json"
    out.write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
    print("新增候选:", len(new))
    with_fm = sum(1 for x in new if x["fragment"].lstrip().startswith("---"))
    print("  其中带 frontmatter:", with_fm)
    # 仓库分布
    from collections import Counter
    repos = Counter(x["repo"] for x in new)
    print("  涉及仓库:", len(repos))
    for r, c in repos.most_common(15):
        print(f"    {r}: {c}")


if __name__ == "__main__":
    main()
