"""把按技能名推断的中文用途注入两份 catalog（仅在索引档使用）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
hints = json.loads((DATA / "usage_name_hints.json").read_text(encoding="utf-8"))

for rel in ("data/catalog.json", "skill-package/data/catalog.json"):
    path = ROOT / rel
    cat = json.loads(path.read_text(encoding="utf-8"))
    n = 0
    for s in cat["skills"]:
        u = hints.get(str(s["id"]))
        if not u:
            continue
        s["plain_summary"] = u["plain"]
        s["need_if"] = u["need"]
        s["skip_if"] = u["avoid"]
        s["example_ask"] = f"帮我用 {s['name']}：{u['plain'].rstrip('。')}"
        s["example_prompt"] = s["example_ask"]
        s["usage_source"] = "name-hint"
        n += 1
    path.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{rel}: 注入 {n} 条按名称推断的用途")
