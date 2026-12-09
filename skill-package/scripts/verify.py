"""一句话验货：给一个 skill 名或 id，输出可复核的验货报告。

设计目的：AI 回答「这个 skill 安全吗 / 靠谱吗 / 到底干啥」时，先跑本脚本拿事实，
再回答。报告带证据链接、带数据完整度、带快照时间，避免 AI 凭空判断。
"""
import argparse
import json
from pathlib import Path

DEFAULT_CATALOG = Path(__file__).resolve().parent.parent / "data" / "catalog.json"

SEVERITY_ZH = {"info": "信息", "low": "低", "medium": "中", "high": "高"}
GRADE_NOTE = {
    "完整正文": "抓到了 SKILL.md 原文，分析依据较充分。",
    "说明片段": "只有 frontmatter 的名称和描述，判断依据有限。",
    "仅索引": "只有文件路径和仓库元数据，没有正文——不要说得像读过全文一样。",
}


def load_catalog(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_skill(catalog, skill_id=None, name=None):
    skills = catalog.get("skills", [])
    if skill_id is not None:
        for skill in skills:
            if str(skill.get("id")) == str(skill_id):
                return skill
    if name:
        needle = str(name).strip().lower()
        for skill in skills:
            if needle == str(skill.get("name", "")).lower():
                return skill
        for skill in skills:
            if needle in str(skill.get("name", "")).lower():
                return skill
    return None


def print_report(skill, catalog):
    print("=" * 56)
    print(f"验货报告：{skill.get('name')}")
    print("=" * 56)
    print(f"快照生成时间：{catalog.get('generated_at', 'unknown')}（非实时，先说明这一点）")
    print(f"仓库：{skill.get('repo')} · 源文件：{skill.get('source_url')}")
    print(f"数据完整程度：{skill.get('content_grade', '仅索引')}")
    print(f"  说明：{GRADE_NOTE.get(skill.get('content_grade'), GRADE_NOTE['仅索引'])}")
    print("-" * 56)
    print(f"用途（提纯）：{skill.get('plain_summary') or skill.get('description', '')}")
    print(f"什么时候用：{skill.get('need_if') or '暂未整理'}")
    print(f"什么时候别用：{skill.get('skip_if') or '暂未整理'}")
    if skill.get("fun_badge"):
        print(f"🎭 有趣的玩意：{skill['fun_badge']} —— {skill.get('fun_why', '')}")
    print(f"热度：{skill.get('popularity_score', 0)}（Star {skill.get('stars', 0)} / Fork {skill.get('forks', 0)}）—— 热度不等于质量")
    print("-" * 56)

    risk = skill.get("risk_level") or "low"
    findings = skill.get("findings") or []
    print(f"风险等级（静态规则）：{risk}")
    if not findings:
        print("  未命中静态风险规则。注意：这不等于绝对安全。")
    else:
        for finding in findings:
            sev = SEVERITY_ZH.get(finding.get("severity"), finding.get("severity"))
            loc = finding.get("location") or "未标注"
            print(f"  - {finding.get('label')} [{sev}] 命中 {finding.get('count', 0)} 次（位置：{loc}）")
            links = finding.get("evidence_links") or []
            for i, evidence in enumerate(finding.get("evidence") or []):
                text = evidence.get("text") if isinstance(evidence, dict) else str(evidence)
                url = links[i].get("url") if i < len(links) else None
                print(f"      · {text}")
                if url:
                    print(f"        → {url}")
    print("-" * 56)
    print("怎么回答用户：")
    print("  1. 先说数据完整程度和快照时间，别把快照说成实时。")
    print("  2. 风险要带证据链接让用户自己核对，不要下「安全/不安全」的绝对结论。")
    print("  3. 代码块位置才是真会执行的信号；说明文字里的提及已标为信息，别当成危险。")
    print("  4. 静态扫描仍有约 18.7% 误报，可复核、不是安全认证。")
    print("  5. 找不到这个 skill，就如实说「我们没收录」，不要编一个出来。")


def main():
    parser = argparse.ArgumentParser(description="一句话验货：查 skill 的可复核事实")
    parser.add_argument("--id", help="技能 ID")
    parser.add_argument("--name", help="技能名（支持部分匹配）")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    args = parser.parse_args()

    if not args.id and not args.name:
        parser.error("请给 --id 或 --name，例如：python verify.py --name pdf-proof")

    catalog = load_catalog(args.catalog)
    skill = find_skill(catalog, args.id, args.name)
    if not skill:
        print(f"验货结果：目录里没有找到「{args.name or args.id}」。")
        print("可能原因：名字记错、这个 skill 不在我们收录范围内、或快照较旧。")
        print("建议：先跑 search.py 用关键词找，或者让用户给出仓库地址再核对。")
        print("重要：没找到 != 不存在，也不要编一个出来。")
        return

    print_report(skill, catalog)


if __name__ == "__main__":
    main()
