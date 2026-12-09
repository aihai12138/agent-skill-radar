"""只用现有数据库的 name+description 重新分类，不重新采集、不联网。

用途：改了分类规则后，把全库 category 回填一遍，再重建 catalog。
保留 skill id 不变，人工标注仍能对上。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from analyzer.categorize import categorize, load_categories
from report.build_catalog import build_catalog
from storage.database import Database


def main():
    db = Database()
    categories = load_categories()
    rows = db.all_skills()

    changed = 0
    for row in rows:
        name = row.get("name") or ""
        description = row.get("description") or ""
        category, _ = categorize(f"{name} {description}", categories)
        if category != row.get("category"):
            db.conn.execute(
                "UPDATE skills SET category = ? WHERE id = ?",
                (category, row["id"]),
            )
            changed += 1

    db.conn.commit()
    total = db.counts()
    db.close()

    build_catalog()

    print("重新分类完成")
    print(f"  技能总数: {total['skills']}")
    print(f"  分类变化: {changed}")
    print(f"  分类未变: {total['skills'] - changed}")


if __name__ == "__main__":
    main()
