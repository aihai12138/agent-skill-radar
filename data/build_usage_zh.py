"""把人工提炼的中文用途（usage_zh_*.tsv）合并成 usage_zh.json，
并注入两份 catalog，让看板和 skill 包的展示全部变成中文大白话。
"""
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

FILES = ["usage_zh_1.tsv", "usage_zh_2.tsv", "usage_zh_3.tsv", "usage_zh_4.tsv", "usage_zh_fix.tsv"]

usage = {}
for name in FILES:
    with io.open(DATA / name, encoding="utf-8-sig") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 4:
                continue
            sid = int(parts[0])
            plain, need, avoid = (p.strip() for p in parts[1:])
            usage[sid] = {"plain": plain, "need": need, "avoid": avoid}

out = DATA / "usage_zh.json"
out.write_text(json.dumps(usage, ensure_ascii=False, indent=2), encoding="utf-8")
print("usage_zh.json:", len(usage), "条")

# 注入两份 catalog
for rel in ["data/catalog.json", "skill-package/data/catalog.json"]:
    path = ROOT / rel
    cat = json.loads(path.read_text(encoding="utf-8"))
    filled = 0
    for s in cat["skills"]:
        u = usage.get(s["id"])
        if not u:
            continue
        s["plain_summary"] = u["plain"]
        s["need_if"] = u["need"]
        s["skip_if"] = u["avoid"]
        s["example_prompt"] = f"帮我用 {s['name']}：{u['plain'].rstrip('。')}"
        s["usage_source"] = "zh-curated"
        filled += 1
    path.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
    print(rel, "注入", filled, "/", cat["count"])
