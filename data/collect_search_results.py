"""从本轮 GitHub Code Search 落盘结果里提取新增候选。

读取 tool-results 目录下所有 mcp-github-search_code-*.txt（纯 JSON），
提取 (repo, path, fragment)，按 (repo,path) 去重（优先带 frontmatter 的片段），
与现有 catalog 去重，输出 data/batch2_candidates.json。
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TOOL_RESULTS = Path(
    r"C:/Users/34439/.workbuddy/projects/c-Users-34439-WorkBuddy-2026-12-04-09-34-33/"
    r"9b7f9704-b398-4807-9e66-a946b7d527dd/tool-results"
)


def score_fragment(frag):
    if not frag:
        return 0
    s = frag.lstrip()
    return 2 if s.startswith("---") else 1


def main():
    merged = {}

    def add(repo, path, frag):
        if not repo or not path or "/" not in path:
            return
        key = (repo, path)
        if score_fragment(frag) >= score_fragment(merged.get(key, "")):
            merged[key] = (frag or "").strip()

    files = sorted(TOOL_RESULTS.glob("mcp-github-search_code-*.txt"))
    print(f"落盘结果文件: {len(files)}")
    total_items = 0
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"  跳过 {f.name}: {exc}")
            continue
        items = data.get("items", [])
        total_items += len(items)
        for item in items:
            repo = item.get("repository")
            path = item.get("path")
            frags = [
                m.get("fragment", "")
                for tm in (item.get("text_matches") or [])
                for m in [tm]
                if m.get("fragment")
            ]
            add(repo, path, "\n".join(frags))
    print(f"原始结果条目: {total_items}")
    print(f"按 (repo,path) 去重后: {len(merged)}")

    cat = json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))
    existing = {(s["repo"], s["path"]) for s in cat["skills"]}
    print(f"现有 catalog: {len(existing)}")

    new = [
        {"repo": repo, "path": path, "fragment": frag}
        for (repo, path), frag in sorted(merged.items())
        if (repo, path) not in existing
    ]
    out = DATA / "batch2_candidates.json"
    out.write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
    with_fm = sum(1 for x in new if x["fragment"].lstrip().startswith("---"))
    print(f"新增候选: {len(new)}（其中带 frontmatter: {with_fm}）")

    repos = Counter(x["repo"] for x in new)
    print(f"涉及仓库: {len(repos)}")
    print("Top 15 仓库:")
    for r, c in repos.most_common(15):
        print(f"  {r}: {c}")


if __name__ == "__main__":
    main()
