"""只用现有数据库的正文重扫风险，不重新采集、不联网。

改了 risk_patterns.yaml / analyzer/risk.py 后，把全库 risk_level 和 findings
回填一遍，再重建 catalog。保留 skill id 不变。
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from analyzer.risk import load_patterns, scan_risks
from report.build_catalog import build_catalog
from storage.database import Database

DUMP = lambda obj: json.dumps(obj, ensure_ascii=False)


def main():
    db = Database()
    patterns = load_patterns()
    rows = db.all_skills()

    before = collections.Counter(r.get("risk_level") or "low" for r in rows)
    after = collections.Counter()
    changed = 0

    for row in rows:
        content = row.get("content") or ""
        level, findings = scan_risks(content, patterns)
        after[level] += 1
        if level != (row.get("risk_level") or "low"):
            changed += 1

        db.conn.execute(
            "UPDATE skills SET risk_level = ? WHERE id = ?",
            (level, row["id"]),
        )
        db.conn.execute("DELETE FROM findings WHERE skill_id = ?", (row["id"],))
        for f in findings:
            db.conn.execute(
                """INSERT INTO findings
                   (skill_id, rule_id, label, severity, count, location, evidence, collected_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
                (
                    row["id"],
                    f.get("rule_id"),
                    f.get("label"),
                    f.get("severity"),
                    f.get("count", 0),
                    f.get("location"),
                    DUMP(f.get("evidence") or []),
                ),
            )

    db.conn.commit()
    db.close()
    build_catalog()

    print("风险重扫完成（不联网）")
    print("  改前:", dict(before))
    print("  改后:", dict(after))
    print(f"  等级变化: {changed} / {len(rows)}")


if __name__ == "__main__":
    main()
