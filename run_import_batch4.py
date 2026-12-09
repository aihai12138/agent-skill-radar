"""第四批导入：按真实技能名/路径推断用途，明确归入「仅索引」档。

这批只有 Code Search 的表格/代码碎片，没有作者写的 description。
不冒充完整正文，只按技能名字给出中文用途路标，并在看板标成「仅索引」。
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from analyzer.categorize import categorize, load_categories
from analyzer.quality import score_quality
from analyzer.rank import popularity_score
from analyzer.risk import load_patterns, scan_risks
from config import settings
from parser.skill_md import parse_skill_file
from report.build_catalog import build_catalog
from storage.database import Database

# 名字里的关键词 -> (中文用途, 什么时候用, 什么时候别用)
HINTS = [
    (("pdf",), "处理 PDF：读文字、合并拆分、填表、转格式。", "要处理 PDF 文件时。", "不是 PDF 任务。"),
    (("xlsx", "excel", "spreadsheet", "csv"), "处理表格：读写 Excel/CSV，做公式和图表。", "要处理表格数据时。", "不是表格任务。"),
    (("docx", "word"), "处理 Word 文档：读写 .docx、排版和批注。", "要处理 Word 文档时。", "不是 Word 任务。"),
    (("pptx", "powerpoint", "presentation", "slide", "deck"), "做幻灯片：生成和修改演示文稿。", "要做 PPT 或汇报幻灯片时。", "不需要做成幻灯片。"),
    (("diagram", "mermaid", "flowchart", "graphviz", "mindmap"), "画图表：用 Mermaid 等标记语言生成流程图、时序图、脑图。", "要把结构或流程画成图时。", "不需要图表。"),
    (("i18n", "translate", "translation", "localiz", "翻译"), "做翻译与本地化：把内容翻成目标语言，统一术语。", "要翻译或适配多语言时。", "不涉及翻译。"),
    (("scraper", "crawler", "crawl", "spider", "采集", "爬虫"), "做网页采集：抓页面、提取数据、应对反爬。", "要批量抓网页数据时。", "不采集网页。"),
    (("security", "audit", "vulnerability", "pentest", "安全"), "做安全审计：排查漏洞、给出修复建议。", "要查安全风险时。", "不涉及安全审计。"),
    (("test", "pytest", "e2e", "qa", "测试"), "做测试：写测试用例、跑端到端验证、排查失败。", "要写或跑测试时。", "不测试代码。"),
    (("deploy", "docker", "kubernetes", "k8s", "devops", "ci-cd", "部署"), "做部署运维：配容器、CI/CD 和云环境。", "要部署或配运维环境时。", "不涉及部署。"),
    (("review", "lint", "refactor", "审查"), "审代码：查问题、给修改建议、做重构。", "要审代码或重构时。", "不审代码。"),
    (("doc", "readme", "changelog", "文档"), "写项目文档：README、更新日志、使用说明。", "要写或维护项目文档时。", "不写文档。"),
    (("summar", "digest", "摘要", "总结"), "做摘要提炼：把长内容压成要点。", "要总结长文或会议时。", "要保留全文，不压缩。"),
    (("git", "commit", "branch", "pr"), "管代码仓库：整理提交、分支和 PR。", "要处理提交、分支或 PR 时。", "不用 Git。"),
    (("frontend", "react", "nextjs", "vue", "tailwind", "css", "ui", "前端"), "做前端开发：写页面组件、调样式和交互。", "要写前端界面时。", "不涉及前端。"),
    (("image", "poster", "design", "figma", "图片", "海报"), "做图片与设计：生成图片、处理设计稿。", "要生成或处理图片时。", "不涉及视觉设计。"),
    (("legal", "contract", "law", "合同", "法律"), "处理法律事务：审合同、查条款风险。", "要审合同或查法律风险时。", "不涉及法律。"),
    (("finance", "accounting", "invoice", "财务", "发票", "报销"), "处理财务：整理发票、对账和报销。", "要处理发票或账目时。", "不涉及财务。"),
    (("research", "paper", "citation", "学术", "论文"), "做研究：查文献、管引用、写论文。", "要查文献或写论文时。", "不是学术场景。"),
    (("resume", "interview", "career", "求职", "简历", "面试"), "做求职：写简历、准备面试、分析岗位。", "要找工作或准备面试时。", "不涉及求职。"),
    (("brainstorm", "plan", "architecture", "规划", "架构", "方案"), "做规划与方案：理清思路、写技术设计。", "要先想清楚再动手时。", "只是简单执行。"),
    (("mcp", "api", "integration", "接入"), "接入外部工具：连 MCP、API 或第三方服务。", "要接第三方工具或接口时。", "不接外部服务。"),
    (("brain", "agent", "orchestr", "skill"), "编排智能体：串流程、管理技能。", "要搭自动化流程时。", "只是单点任务。"),
]


def name_of(path, frag):
    m = re.search(r"^\s*name:\s*['\"]?([A-Za-z0-9_.-]+)", frag or "", re.M)
    if m:
        return m.group(1)
    parts = [p for p in path.split("/")[:-1] if p and p.lower() not in ("skills", "skill", "agents", ".agents")]
    return parts[-1] if parts else "unnamed-skill"


def hint_for(name, path):
    text = f"{name} {path}".lower().replace("_", "-")
    for keys, plain, need, avoid in HINTS:
        if any(k in text for k in keys):
            return plain, need, avoid
    clean = re.sub(r"[-_.]+", " ", name).strip()
    return (
        f"按「{clean}」这个技能的规范处理相关任务。",
        f"要做和「{clean}」相关的事情时。",
        "和这件事无关的任务。",
    )


def main():
    candidates = json.loads(
        (settings.DATA_DIR / "batch3_candidates.json").read_text(encoding="utf-8")
    )
    meta_list = json.loads(
        (settings.DATA_DIR / "new_repo_meta.json").read_text(encoding="utf-8")
    )
    repo_meta = {r["full_name"]: r for r in meta_list}

    db = Database()
    existing = {(r["repo_full_name"], r["path"]) for r in db.all_skills()}
    categories = load_categories()
    patterns = load_patterns()
    hints = {}

    added = 0
    skipped = 0
    for item in candidates:
        repo_name = item.get("repo")
        path = item.get("path")
        frag = item.get("fragment") or ""
        if (repo_name, path) in existing:
            skipped += 1
            continue
        name = name_of(path, frag)
        plain, need, avoid = hint_for(name, path)

        if repo_name not in repo_meta:
            repo_meta[repo_name] = {
                "full_name": repo_name,
                "description": "(仓库元数据未采集，来自 GitHub Code Search 快照)",
                "stars": 0, "forks": 0, "open_issues": 0,
                "language": "", "license": "", "topics": [],
                "created_at": "", "pushed_at": "", "default_branch": "main",
                "url": f"https://github.com/{repo_name}",
            }
        repo = repo_meta[repo_name]
        db.save_repo(repo)

        # 刻意只存短说明：没有作者描述就如实标「仅索引」，不冒充完整正文
        text = f"---\nname: {name}\ndescription: {plain}\n---"
        doc = parse_skill_file(text, path)
        category, _ = categorize(f"{doc.name} {plain}", categories)
        risk_level, findings = scan_risks(text, patterns)
        quality, _r, _m = score_quality(doc, repo, "")
        popularity = popularity_score(repo)
        source_url = (
            f"https://github.com/{repo_name}/blob/{repo.get('default_branch', 'main')}/"
            f"{quote(path, safe='/')}"
        )
        sid = db.save_skill({
            "repo_full_name": repo_name,
            "path": path,
            "name": doc.name,
            "description": plain,
            "category": category,
            "quality_score": quality,
            "risk_level": risk_level,
            "popularity_score": popularity,
            "chinese_friendly": 0,
            "platforms": [],
            "install_commands": [],
            "source_url": source_url,
            "content": text,
            "parsed_json": doc.to_dict(),
        }, findings)
        hints[str(sid)] = {"plain": plain, "need": need, "avoid": avoid}
        added += 1

    total = db.counts()
    db.close()
    (settings.DATA_DIR / "usage_name_hints.json").write_text(
        json.dumps(hints, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"导入完成：新增 {added}，重复跳过 {skipped}")
    print(f"数据库技能总数: {total['skills']}")
    build_catalog()
    import subprocess
    for script in (
        "data/build_usage_zh.py", "data/build_usage_new.py",
        "data/fix_goutoujunshi_usage.py", "data/build_usage_batch2.py",
        "data/build_usage_name_hints.py", "data/build_fun_tags.py",
    ):
        subprocess.run([sys.executable, str(ROOT / script)], check=False, cwd=str(ROOT))


if __name__ == "__main__":
    main()
