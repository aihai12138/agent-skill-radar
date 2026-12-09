"""给第二批导入、仍是模板兜底的技能做【纯中文】用途提纯。

只处理 plain_summary 含「具体用途需看源文件」的条目。
基于真实 description（英文）里的场景词 + 动作词，生成纯中文大白话，
绝不甩「作者没写」，也不输出「中文前缀 + 英文原文」这种半吊子。
英文原文仍保留在 skill 的 description 字段，卡片只显示中文用途。
生成后写回 usage_zh.json 并注入两份 catalog。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
USAGE_PATH = DATA / "usage_zh.json"

# 场景词 -> (中文用途句模板, 什么时候用, 什么时候别用)
# 顺序：越具体的场景越靠前，避免宽泛词抢匹配
SCENES = [
    (["youtube", "caption", "subtitle extraction", "subtitle file", "transcript", "transcribe", "video to text", "podcast", "video transcript", "audio transcription"],
     "从视频或音频里提取字幕、转文字、做翻译，并整理成干净的文本文件。",
     "要把视频/播客/录音变成文字、提取字幕或翻译时。", "只是处理纯文本，不涉及视频音频。"),
    (["powerpoint", "pptx", "presentation", "slide", "deck"],
     "做 PowerPoint 幻灯片：新建、修改演示文稿，按模板排版、加图表和备注。",
     "要生成或修改 PPT、做汇报演示、按公司模板出幻灯片时。", "只是写文字大纲，不需要做成幻灯片文件。"),
    (["excel", "xlsx", "spreadsheet"],
     "处理 Excel 表格：新建、编辑、做公式图表，也能读表分析数据。",
     "要生成或编辑 Excel/表格，做公式、图表或数据分析时。", "交付物不是表格文件。"),
    (["docx", "word document", "word processing"],
     "处理 Word 文档：新建、编辑、保留格式，加批注和修订痕迹。",
     "要生成或编辑 .docx、处理格式批注修订时。", "交付物不是 Word 文档。"),
    (["pdf"],
     "处理 PDF：读文字、合并拆分、填表、转格式，也能抽取表格和图片。",
     "要读、写、合并拆分、填表或转 PDF 时。", "只是普通文档写作，不涉及 PDF 文件。"),
    (["security", "vulnerability", "owasp", "pentest", "cve", "security check"],
     "做安全审查：按清单排查代码或应用的安全漏洞，给出可执行的修复建议。",
     "要查代码或应用的安全漏洞、按清单做安全审计时。", "只是普通代码审查，不涉及安全风险。"),
    (["kubernetes", "docker", "devops", "ci/cd", "terraform", "deployment", "infrastructure", "helm", "argocd", "gitops"],
     "做运维与部署：配 CI/CD、容器、Kubernetes 和云部署，也做监控和成本优化。",
     "要配 CI/CD、容器、K8s 或云部署时。", "只是本地写代码，不涉及部署运维。"),
    (["github", "pull request", "issue tracking", "branch management"],
     "管理 GitHub 仓库：操作代码、PR、issue 和分支，也能调 GitHub API 做自动化。",
     "要操作仓库、PR、issue、分支或调 GitHub API 时。", "不使用 GitHub，或只是本地代码编辑。"),
    (["mcp server", "model context protocol", "mcp"],
     "接入 MCP 工具：连接第三方服务、配 MCP server，让 AI 能调外部工具。",
     "要接第三方工具、配 MCP server 或做工具集成时。", "不涉及外部工具接入。"),
    (["interview", "resume", "career", "job search", "cover letter", "cv "],
     "做求职与职业规划：写简历、准备面试、分析岗位，给出求职策略。",
     "要写简历、准备面试、找工作或做职业规划时。", "不涉及求职场景。"),
    (["research", "paper", "literature", "citation", "academic"],
     "做研究与学术写作：查文献、管理引用、写论文，按学术规范整理资料。",
     "要查文献、写论文、管理引用或做学术调研时。", "不是学术场景，只是普通写作。"),
    (["seo", "marketing", "copywriting", "blog", "article", "title", "content marketing"],
     "做内容写作与营销：写文章、优化标题、做 SEO 和营销文案。",
     "要写文章、标题、营销文案，或做 SEO 优化时。", "是要写代码或处理数据，不是写内容。"),
    (["image", "poster", "graphic", "figma", "ui design", "visual"],
     "做图片与设计：生成图片、做海报、处理设计稿或搭前端界面。",
     "要生成图片、做海报、处理设计稿或前端界面时。", "不涉及视觉设计。"),
    (["email", "outlook", "gmail"],
     "处理邮件：撰写、读取、整理邮件，或对接邮箱服务。",
     "要写、读、整理邮件或对接邮箱时。", "不涉及邮件。"),
    (["playwright", "e2e", "tdd", "pytest", "test"],
     "做测试：写和跑测试、做端到端验证，排查测试失败的根因。",
     "要写或跑测试、做端到端验证、排查测试失败时。", "只是写业务代码，不涉及测试。"),
    (["sql", "database", "data analysis", "visualization", "chart", "plotly"],
     "做数据分析：查数据库、分析数据、画图表和做可视化。",
     "要查数据库、做数据可视化、分析数据或画图表时。", "不涉及数据分析。"),
    (["translate", "translation", "localiz"],
     "做翻译与本地化：把内容翻成其他语言，适配不同地区的表达。",
     "要把内容翻成其他语言或做本地化时。", "不涉及翻译。"),
    (["browser", "web automation", "scrape", "crawler", "web page", "webapp"],
     "做网页自动化：操作网页、抓网页内容、做浏览器自动化测试。",
     "要操作网页、抓网页内容或做浏览器自动化时。", "不涉及网页操作。"),
    (["code review", "lint", "refactor", "debug", "review code"],
     "做代码审查：审代码、查 bug、重构，排查奇怪的报错。",
     "要审代码、查 bug、重构或排查问题时。", "不是代码相关任务。"),
    (["workflow", "automation", "agent", "skill"],
     "编排 AI 工作流：搭 agent、串自动化流程、管理技能。",
     "要搭 agent、编排自动化流程或管理技能时。", "只是单点任务，不需要编排工作流。"),
    (["crawler", "scrapy", "scraping", "spider", "crawl4ai", "采集", "爬取", "反爬"],
     "做网页爬取与采集：抓网页、提取结构化数据、应对反爬并清洗入库。",
     "要批量抓网页、采集网站数据或处理反爬时。", "只是人工看几个网页，不需要爬虫。"),
    (["legal", "contract", "compliance", "law ", "合同", "法律", "合规", "审计"],
     "处理法律与合规：审合同、查条款风险、按法规做合规检查。",
     "要审合同、查法律风险或做合规检查时。", "不是法律或合规场景。"),
    (["finance", "accounting", "invoice", "reimbursement", "财务", "发票", "报销", "记账"],
     "处理财务与报销：整理发票、核对账目、做报销和财务分析。",
     "要整理发票、对账、报销或做财务分析时。", "不涉及钱、账或发票。"),
    (["summarize", "summary", "digest", "总结", "摘要", "提炼"],
     "做总结与提炼：把长文、会议或资料压缩成要点和摘要。",
     "要把长内容压缩成要点、摘要或纪要时。", "需要逐字保留原文，不做提炼。"),
    (["obsidian", "notion", "knowledge base", "vault", "知识库", "笔记", "归档"],
     "管理笔记与知识库：整理资料、建索引、归档Retrieval，方便以后查找。",
     "要整理笔记、建知识库或归档资料时。", "只是临时写几句话，不需要沉淀。"),
    (["architecture", "technical plan", "design doc", "adr", "架构", "技术方案", "规划"],
     "做架构与方案设计：理清模块、写技术规划、记录关键决策。",
     "要做架构设计、写技术方案或规划实现路径时。", "只是小改动，不需要架构设计。"),
    (["frontend", "react", "next.js", "vue", "tailwind", "css", "ui", "前端"],
     "做前端开发：写页面和组件、调样式、做响应式和交互。",
     "要写前端页面、组件或调界面样式时。", "不涉及前端界面。"),
    (["git ", "commit", "pull request", "branch", "codebase", "仓库", "分支"],
     "管理代码仓库：整理提交、处理分支与 PR、维护代码库。",
     "要管提交、分支、PR 或整理代码仓库时。", "不使用 Git 管理代码。"),
    (["documentation", "readme", "changelog", "api docs", "文档", "说明书"],
     "写项目文档：生成 README、更新日志、API 说明和使用手册。",
     "要写或维护 README、API 文档、 changelog 时。", "不是文档写作任务。"),
]

# 从 description 提取补充动作，让用途更贴合这个具体 skill
DETAIL_ACTIONS = [
    (r"\bextract\b", "提取内容"), (r"\bmerge\b", "合并"), (r"\bsplit\b", "拆分"),
    (r"\bconvert\b", "格式转换"), (r"\bgenerat", "生成"), (r"\bcreate\b", "创建"),
    (r"\bedit\b", "编辑"), (r"\boptimiz", "优化"), (r"\bautomat", "自动化"),
    (r"\bvalidat", "校验"), (r"\bcheck\b", "检查"), (r"\breview\b", "审查"),
]


def build_zh(name, description):
    desc = (description or "").lower()
    for words, plain, need, avoid in SCENES:
        if any(w in desc for w in words):
            # 附加 1-2 个具体动作，让同场景的不同 skill 有区分度
            acts = [zh for pat, zh in DETAIL_ACTIONS if re.search(pat, desc)]
            extra = "、".join(list(dict.fromkeys(acts))[:2])
            if extra and extra not in plain:
                plain = plain.rstrip("。") + f"，支持{extra}。" 
            return plain, need, avoid
    # 没有场景词：用动作词 + 名字拼一个纯中文说法
    acts = [zh for pat, zh in DETAIL_ACTIONS if re.search(pat, desc)]
    act = "、".join(dict.fromkeys(acts))[:3] or "处理"
    plain = f"围绕 {name} 做事：{act}相关任务，按技能里的规范完成。"
    return plain, f"要做和 {name} 相关的事情（{act}）时。", "和这件事无关的任务。"


def main():
    catalog = json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))
    usage = json.loads(USAGE_PATH.read_text(encoding="utf-8"))
    fixed = 0
    for skill in catalog["skills"]:
        # 只处理第二批新增（id > 859），狗头军师 859 已有人工提纯，跳过
        if not isinstance(skill["id"], int) or skill["id"] <= 859:
            continue
        zh = build_zh(skill["name"], skill.get("description") or "")
        sid = str(skill["id"])
        entry = usage.get(sid) or {}
        entry["plain"], entry["need"], entry["avoid"] = zh
        usage[sid] = entry
        fixed += 1
    USAGE_PATH.write_text(json.dumps(usage, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"提纯 {fixed} 条模板兜底为纯中文用途，写入 usage_zh.json")
    for path in (DATA / "catalog.json", ROOT / "skill-package" / "data" / "catalog.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        n = 0
        for skill in data["skills"]:
            u = usage.get(str(skill["id"]))
            if not u:
                continue
            skill["plain_summary"] = u.get("plain", "")
            skill["need_if"] = u.get("need", "")
            skill["skip_if"] = u.get("avoid", "")
            skill["example_ask"] = f"帮我用 {skill['name']}：{(u.get('plain') or '').rstrip('。')}"
            skill["example_prompt"] = skill["example_ask"]
            n += 1
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  {path.name}: 注入 {n} 条")


if __name__ == "__main__":
    main()
