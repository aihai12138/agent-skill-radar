"""输出某个 skill 的风险证据。"""
import argparse
import json
from pathlib import Path

DEFAULT_CATALOG = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--id")
    parser.add_argument("--name")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    args = parser.parse_args()

    with open(args.catalog, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    skill = None
    for item in catalog.get("skills", []):
        if args.id and str(item.get("id")) == str(args.id):
            skill = item
            break
        if args.name and args.name.lower() in str(item.get("name", "")).lower():
            skill = item
            break

    if not skill:
        print("没有找到这个 skill。")
        return

    print(f"技能：{skill.get('name')}")
    print(f"风险等级：{skill.get('risk_level')}")
    findings = skill.get("findings") or []
    if not findings:
        print("未命中静态风险规则。注意：这不等于绝对安全。")
        return

    for finding in findings:
        loc = finding.get("location") or ""
        print(
            f"- {finding.get('label')} [{finding.get('severity')}] "
            f"命中 {finding.get('count', 0)} 次" + (f"（{loc}）" if loc else "")
        )
        links = finding.get("evidence_links") or []
        for i, evidence in enumerate(finding.get("evidence") or []):
            url = links[i].get("url") if i < len(links) else None
            print(f"    {evidence}" + (f"\n      → {url}" if url else ""))
    print("说明：这些是静态文本信号，只提示需要人工查看，不构成安全结论。")


if __name__ == "__main__":
    main()
