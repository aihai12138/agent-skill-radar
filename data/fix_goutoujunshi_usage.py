"""把狗头军师(id=859)的人工提纯用途固化进 usage_zh.json，防止被后续重建覆盖。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
USAGE_PATH = DATA / "usage_zh.json"

GOUTOU = {
    "plain": "恋爱军师：先接住你的情绪，再拿聊天记录/截图分清事实和脑补，最后给你能直接发的话术和下一步。名字叫狗头，内核很清醒。",
    "need": "心动、暧昧、追求、冲突、冷淡、分手复合时，想有个人帮你冷静拆解关系、写一句得体的回复。",
    "avoid": "只是想听甜言蜜语、或想让它替你操控/读心对方——它明确不做这些，遇到危险会先让你保证安全。",
}


def main():
    usage = json.loads(USAGE_PATH.read_text(encoding="utf-8"))
    usage["859"] = GOUTOU
    USAGE_PATH.write_text(json.dumps(usage, ensure_ascii=False, indent=2), encoding="utf-8")
    print("狗头军师用途已固化进 usage_zh.json")
    for path in (DATA / "catalog.json", ROOT / "skill-package" / "data" / "catalog.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        for skill in data["skills"]:
            if skill["id"] == 859:
                skill["plain_summary"] = GOUTOU["plain"]
                skill["need_if"] = GOUTOU["need"]
                skill["skip_if"] = GOUTOU["avoid"]
                skill["example_ask"] = f"帮我用 {skill['name']}：{GOUTOU['plain'].rstrip('。')}"
                skill["example_prompt"] = skill["example_ask"]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  {path.name}: 已恢复")


if __name__ == "__main__":
    main()
