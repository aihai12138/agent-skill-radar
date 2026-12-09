"""把 data/fun_tags.json 的「有趣的玩意」标签注入两份 catalog.json。

和中文用途一样：build_catalog() 重建会冲掉，必须在重建后重跑本脚本。
恢复顺序：build_usage_zh.py -> build_usage_new.py -> build_fun_tags.py。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from config.settings import CATALOG_PATH, SKILL_CATALOG_PATH

FUN_PATH = ROOT / "data" / "fun_tags.json"


def main():
    data = json.loads(FUN_PATH.read_text(encoding="utf-8"))
    tags = data.get("tags", {})
    per_file = 0
    for path in (CATALOG_PATH, SKILL_CATALOG_PATH):
        catalog = json.loads(path.read_text(encoding="utf-8"))
        injected = 0
        for skill in catalog.get("skills", []):
            tag = tags.get(str(skill["id"]))
            if tag:
                skill["fun_badge"] = tag["badge"]
                skill["fun_why"] = tag["why"]
                injected += 1
            else:
                skill.pop("fun_badge", None)
                skill.pop("fun_why", None)
        path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
        per_file = injected
    print(f"fun_tags.json: {len(tags)} 条；两份 catalog 各注入 {per_file} 条")


if __name__ == "__main__":
    main()
