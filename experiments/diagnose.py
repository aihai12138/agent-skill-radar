"""对照人工标注列出分类错例，供规则迭代用。不修改任何数据。"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analyzer.categorize import categorize, load_categories
from config.settings import CATALOG_PATH

LABELS_PATH = Path(__file__).resolve().parent / "manual_labels.csv"


def main():
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    by_id = {str(s["id"]): s for s in catalog.get("skills", [])}
    categories = load_categories()

    with open(LABELS_PATH, "r", encoding="utf-8-sig") as f:
        labels = [r for r in csv.DictReader(f) if r.get("skill_id")]

    rows = []
    for label in labels:
        skill = by_id.get(str(label["skill_id"]))
        if not skill:
            continue
        text = f"{skill.get('name', '')} {skill.get('description', '')}"
        _, scores = categorize(text, categories)
        hits = ", ".join(f"{name}:{score}" for name, score in scores if score > 0)
        predicted = skill.get("category", "")
        rows.append({
            "id": label["skill_id"],
            "label": label.get("label_category", ""),
            "pred": predicted,
            "match": label.get("label_category", "") == predicted,
            "name": skill.get("name", ""),
            "desc": (skill.get("description") or "")[:80],
            "hits": hits,
            "notes": label.get("notes", ""),
        })

    matched = sum(1 for r in rows if r["match"])
    print(f"对照 {len(rows)} 条，一致 {matched} 条，一致率 {matched / len(rows):.1%}")
    print("=" * 70)
    for r in rows:
        mark = "OK" if r["match"] else "XX"
        print(f"[{mark}] id={r['id']}  标注={r['label']}  预测={r['pred']}")
        print(f"      name: {r['name']}")
        print(f"      desc: {r['desc']}")
        print(f"      hits: {r['hits'] or '(无命中)'}")
        print(f"      note: {r['notes']}")


if __name__ == "__main__":
    main()
