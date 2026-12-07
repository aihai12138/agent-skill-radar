"""用人工标注对照规则结果。样本为空时只输出提示，不伪造结论。"""
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import CATALOG_PATH, RESULTS_DIR

LABELS_PATH = Path(__file__).resolve().parent / "manual_labels.csv"
SUMMARY_PATH = RESULTS_DIR / "validation_summary.json"


def _load_catalog():
    if not CATALOG_PATH.exists():
        return {"skills": []}
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    catalog = _load_catalog()
    by_id = {str(s["id"]): s for s in catalog.get("skills", [])}

    labels = []
    if LABELS_PATH.exists():
        with open(LABELS_PATH, "r", encoding="utf-8-sig") as f:
            labels = [row for row in csv.DictReader(f) if row.get("skill_id")]

    compared = []
    for label in labels:
        skill = by_id.get(str(label["skill_id"]))
        if not skill:
            continue
        predicted_risk = skill.get("risk_level", "low")
        manual_risk = (label.get("label_risk") or "low").lower()
        risk_match = (
            (manual_risk in ("high", "medium") and predicted_risk in ("high", "medium"))
            or (manual_risk not in ("high", "medium") and predicted_risk not in ("high", "medium"))
        )
        compared.append({
            "skill_id": label["skill_id"],
            "category_match": (label.get("label_category") or "") == (skill.get("category") or ""),
            "risk_match": risk_match,
            "label_useful": label.get("label_useful", ""),
        })

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "catalog_count": len(by_id),
        "labeled_count": len(labels),
        "compared_count": len(compared),
        "category_accuracy": None,
        "risk_agreement": None,
        "note": "",
    }
    if compared:
        summary["category_accuracy"] = round(
            sum(1 for item in compared if item["category_match"]) / len(compared), 3
        )
        summary["risk_agreement"] = round(
            sum(1 for item in compared if item["risk_match"]) / len(compared), 3
        )
    else:
        summary["note"] = "还没有人工标注样本。请先在 manual_labels.csv 里标注 30-50 个 skill。"

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
