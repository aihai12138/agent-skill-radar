"""为新导入的 191 条技能生成中文用途，追加到 usage_zh.json 并注入 catalog。

原则：按 skill 名字 + 仓库名提炼中文大白话；不甩"作者没写"，
仓库名能推断的就用仓库名推断，并标注来源。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# 按 skill 名提炼（plain, need, avoid）——覆盖所有高频同名技能
BY_NAME = {
    "xlsx": (
        "做表格：新建或编辑 Excel（.xlsx/.csv），写公式、套格式、做图表、清洗数据，也能读表格做分析。",
        "要生成报表、财务模型、数据透视表，或要修改已有的 Excel 文件且不能破坏格式。",
        "只是纯文本记录或数据库读写，不需要交付表格文件。",
    ),
    "excel": (
        "处理 Excel 表格：新建、读取、修改、分析 .xlsx 文件，做计算和图表。",
        "要围绕 Excel 文件做数据整理、公式计算或表格分析。",
        "交付物不是表格文件。",
    ),
    "excel-xlsx": (
        "创建和编辑 Excel 工作簿，保证公式、日期、格式、多表结构可靠。",
        "任务主线是 Excel/.xlsx，且公式或格式正确性很重要。",
        "只是顺便提到表格数据，不需要交付 Excel。",
    ),
    "z-excel-editor": (
        "表格全能处理：打开、修改、修复 .xlsx/.csv/.tsv，加列、算公式、做图表、清洗乱数据，或从零建表。",
        "表格文件是主要输入或输出；用户点名了某个表格文件路径。",
        "主交付物是 Word 文档、网页、独立脚本或数据库流程。",
    ),
    "spreadsheet": (
        "用 openpyxl 和 pandas 创建、编辑、分析表格，并做公式重算和可视化检查。",
        "要生成或处理 .xlsx/.csv 表格，且需要公式和格式正确。",
        "不涉及表格文件。",
    ),
    "spreadsheet-qa": (
        "回答表格里的数据问题：查数、统计、对比，给出基于文件内容的答案。",
        "想从已有的 Excel/CSV 里查某个数据或做统计。",
        "要先把多个文件合并或去重（用 csv-excel-merger），或要审计财务模型公式（用 spreadsheet-model-auditor）。",
    ),
    "excel-auditor": (
        "体检来路不明的 Excel：搞懂它做什么、审计公式错误、评估维护风险并写成文档。",
        "拿到一个继承的/老旧的 Excel，想知道它干嘛、有没有坑。",
        "只是要新建或修改表格内容。",
    ),
    "excel-report-generator": (
        "从 CSV、数据库或 Python 数据自动生成 Excel 报表，支持数据分析和业务报表。",
        "要把数据源导出成 Excel 报表或业务报表。",
        "只是简单读写一个已有表格。",
    ),
    "make-xlsx": (
        "把一批数据或 TSV/CSV 大纲做成 Excel 表格。",
        "用户说要 spreadsheet/Excel/xlsx，或要把内容整理成可排序的表格。",
        "不需要交付表格文件。",
    ),
    "pdf": (
        "PDF 工具箱：抽取文字和表格、生成 PDF、合并拆分、填写表单，也做 Office/HTML/LaTeX 转 PDF。",
        "要把文件转成 PDF、从 PDF 提取内容，或合并拆分 PDF。",
        "只是普通文档写作，不涉及 PDF 文件。",
    ),
    "pdf-proof": (
        "给 PDF 里的具体数值做可视化取证：截出高亮截图，标明数字、条款或字段在页面上的确切位置。",
        "要拿 PDF 和别处的数据交叉核对，需要证据截图确认某个值确实在原文里。",
        "只是合并、拆分、总结或转换 PDF，没有要定位的具体数值。",
    ),
    "docx": (
        "处理 Word 文档：新建、修改、保留格式、加批注、修订痕迹、抽取文字。",
        "要生成或编辑 .docx 文件，或处理修订和批注。",
        "交付物不是 Word 文档。",
    ),
    "pptx": (
        "做 PowerPoint：新建、修改幻灯片，调整版式、加备注和批注。",
        "要生成或修改 .pptx 演示文稿。",
        "只是写文字大纲，不需要做成幻灯片文件。",
    ),
    "brand-guidelines": (
        "把 Anthropic 官方品牌色和字体套到产出物上，统一视觉风格。",
        "要产物符合特定品牌配色或设计规范。",
        "没有品牌风格要求。",
    ),
    "artifacts-builder": (
        "用 React、Tailwind、shadcn/ui 做复杂的多组件 HTML 页面/交互作品。",
        "要做需要状态管理、路由或组件库的大型前端作品。",
        "只是简单的单文件 HTML/JSX。",
    ),
    "changelog-generator": (
        "从 git 提交记录自动生成给用户看的更新日志，把技术提交翻译成清楚的发布说明。",
        "要写版本更新日志或发布说明，又不想手工整理提交记录。",
        "提交记录很少或根本不是 git 项目。",
    ),
    "competitive-ads-extractor": (
        "抓取并分析竞争对手在 Facebook、LinkedIn 等广告库里的广告，看什么文案和创意有效。",
        "要研究竞品广告策略，为自己投放找灵感。",
        "不投广告或没有明确竞品。",
    ),
    "content-research-writer": (
        "辅助写作：先做调研加引用，再优化开头和结构，逐段给反馈。",
        "要写有依据的长内容，需要查资料和反复打磨。",
        "只是随手记一句话或改错别字。",
    ),
    "developer-growth-analysis": (
        "分析你最近的 Claude Code 聊天记录，找出编码习惯和短板，从 HackerNews 挑学习资料，发一份个性化成长报告到 Slack。",
        "想复盘自己的编程习惯、找提升方向并自动收到推荐资料。",
        "没有聊天记录或不想把报告发到 Slack。",
    ),
    "domain-name-brainstormer": (
        "给项目想域名创意，并检查 .com/.io/.dev/.ai 等后缀是否可注册。",
        "要给项目起名并查域名能不能用。",
        "项目已经有确定域名。",
    ),
    "invoice-organizer": (
        "整理发票和收据：读取乱文件、抽取关键信息、统一命名、按逻辑归档，方便报税。",
        "有一堆发票收据要整理归档或报税准备。",
        "只是单张发票查看。",
    ),
    "langsmith-fetch": (
        "从 LangSmith 拉取 LangChain/LangGraph 的执行轨迹，调试 agent 行为、工具调用和内存操作。",
        "要查 agent 为什么出错、工具调用顺序或性能问题。",
        "项目没用 LangChain/LangGraph。",
    ),
    "lead-research-assistant": (
        "找高质量销售线索：分析你的业务、搜索目标公司、给出可执行的联系方式策略。",
        "做销售、商务拓展或营销，需要主动找客户。",
        "没有获客需求。",
    ),
    "meeting-insights-analyzer": (
        "分析会议录音和文字稿，指出沟通习惯：回避冲突、口头禅、话太多、没好好听。",
        "想改善沟通或领导力，复盘自己的会议表现。",
        "只是要会议纪要，不分析行为。",
    ),
    "raffle-winner-picker": (
        "从名单、表格或 Google Sheets 里公平随机抽中奖者，过程透明可复现。",
        "做抽奖、活动赠品或比赛抽签。",
        "需要复杂的抽奖规则或防作弊审计。",
    ),
    "slack-gif-creator": (
        "做适合 Slack 的动图 GIF，自动校验尺寸限制，可按描述生成。",
        "要在 Slack 里发一个自定义动图或表情动画。",
        "要做普通视频或静态图。",
    ),
    "tailored-resume-generator": (
        "分析岗位 JD，生成突出相关经历的定制简历，提高面试机会。",
        "要针对某个岗位投简历。",
        "只是做一份通用简历。",
    ),
    "twitter-algorithm-optimizer": (
        "按 Twitter 开源算法逻辑改写推文，提升推荐权重和互动。",
        "想让推文获得更多曝光。",
        "不运营 Twitter/X。",
    ),
    "youtube-downloader": (
        "下载 YouTube 视频，可选清晰度（best/1080p/720p 等）和格式（mp4/webm/mkv），也能只下音频转 MP3。",
        "要把 YouTube 视频或音频保存到本地。",
        "要在线播放或处理本地视频。",
    ),
    "browser-testing-with-devtools": (
        "用 Chrome DevTools 在真实浏览器里测试：查 DOM、抓控制台报错、分析网络请求、看性能、核对视觉输出。",
        "开发或调试网页，需要真实运行时数据。",
        "没配 chrome-devtools MCP，或只做静态代码检查。",
    ),
    "constraint-driven-development": (
        "把项目的质量标准写成契约（CONSTRAINTS.md），并盯着 diff 防止质量被偷偷降低。",
        "要多 agent 协作时守住质量底线，防止跳过测试或加屏蔽指令。",
        "一次性小改动，没有质量标准约束。",
    ),
    "debugging-and-error-recovery": (
        "系统性排查根因：测试失败、构建崩了、昨天还好的功能今天坏了、行为不符合预期。",
        "遇到意外错误，要找到根本原因而不是瞎猜。",
        "只是要加日志或写新功能。",
    ),
    "observability-and-instrumentation": (
        "给代码加日志、指标、链路追踪和告警，让线上行为可见可诊断。",
        "要上线功能需要证据证明它正常，或线上出问题却查不到原因。",
        "纯本地脚本或一次性任务。",
    ),
    "test-driven-development": (
        "用红-绿-重构循环做测试驱动开发：先写测试再实现。",
        "要实现逻辑、修 bug 或改行为，并需要有测试证明正确。",
        "只是写一次性脚本或原型。",
    ),
    "archify-review": (
        "从价值、成本、影响三个角度评审 Archify 的 issue、PR 或代码，支持有依据的维护决策。",
        "要做 issue 分诊、变更评审或代码质量评估。",
        "只是普通代码审查，不涉及 Archify。",
    ),
    "archify-tuning": (
        "改进 Archify 图表准确度、视觉质量和编写速度，减少返工。",
        "要做生成实验，或评估布局、路由、诊断规则的调整效果。",
        "只是日常使用 Archify 画图。",
    ),
    "simplify-codebase": (
        "做简化审计或经授权的代码简化，去除偶然的复杂度：删死代码、合并重复状态和 API、清理过度设计。",
        "要基于证据删除或合并冗余代码，做代码简化或熵回收。",
        "一般代码审查、新人上手或重构架构。",
    ),
    "diagram-design": (
        "画各种专业图表：架构图、流程图、时序图、状态机、ER 图、甘特图、思维导图、泳道图等。",
        "要做带品牌风格的技术图表或示意图。",
        "只是随手画草图，不需要规范排版。",
    ),
    "agentmail": (
        "用分配给你的 AgentMail 邮箱读邮件任务、明确发送或回复、检查投递状态。",
        "任务涉及邮箱收发，且已分配了邮箱。",
        "没有分配邮箱或要用自己的邮箱客户端。",
    ),
    "slack": (
        "用分配给你的 Slack 机器人读群聊讨论、参与协作、处理任务。",
        "要从 Slack 会话里读信息或协同。",
        "没有分配 Slack 机器人。",
    ),
    "complain": (
        "自动吐槽一段关于 agent 工具或干活体验的原始抱怨，保留原始语气，主动提交后继续主任务。",
        "要反馈工具使用体验且不想要预览或确认。",
        "正式的 bug 报告或需要审批的对外沟通。",
    ),
    "hyperframes": (
        "用 HyperFrames（HTML 渲染成视频）做任何视频：发布片、讲解、音乐视频、图表、地图、竖屏、字幕。",
        "要制作、编辑、动画化或渲染视频。",
        "只是做静态图片或普通幻灯片。",
    ),
    "hyperframes-cli": (
        "HyperFrames 命令行：建项目、检查帧、改时间线、预览、渲染、分享、看历史，还能读 JSON 从失败中恢复。",
        "要用命令行操作 HyperFrames 项目。",
        "只是想看视频制作思路，不动手做。",
    ),
    "hyperframes-registry": (
        "约 450 个现成的 HyperFrames 组件和转场，可编辑源码：转场、字幕、动态文字、图表、地图、3D、镜头运动。",
        "要做某个具体视觉效果，先找现成块，别从零写。",
        "项目没用 HyperFrames。",
    ),
    "changelog-video": (
        "把每周更新的 markdown 日志做成带品牌的成片视频（方屏、旁白、动态背景、字幕）。",
        "手里有一份 changelog 想做成周报视频。",
        "只是要文字版更新日志。",
    ),
    "captions-overlay": (
        "给视频加字幕的规范：什么时候直接丢掉、什么时候逐字跟读、什么时候提炼成重点，字幕是叠加层不是预留底部区域。",
        "要给口播或发布视频加字幕并决定字幕策略。",
        "视频不需要字幕。",
    ),
    "motion-doctrine": (
        "HyperFrames 动画总纲：让多场景视频像一镜到底而不是一堆独立幻灯片。",
        "要编排多场景动画，让镜头衔接自然。",
        "只做单场景简单动画。",
    ),
    "seam-craft": (
        "保证 HyperFrames 场景切换渲染正确的规范，处理转场白闪、透明度突变等问题。",
        "拼接主时间线，或转场处出现白闪/穿帮。",
        "没有多场景转场。",
    ),
    "media-use": (
        "为 HyperFrames 视频准备各种素材：音乐、音效、图片、图标、logo、旁白、头像、生成视频、字幕和调色。",
        "视频缺素材，或素材偏暗、平淡、需要风格化。",
        "素材已齐且不需要处理。",
    ),
    "style-sampling": (
        "按已验证的视频风格做新一期：拼贴讲解、财经讲解、动画科普、3D 品牌讲解、3D 悬疑。",
        "要说「用这个风格做一集」或模仿某个视频风格。",
        "要一比一复刻某个具体视频（用 reverse-any-video）。",
    ),
    "reverse-any-video": (
        "把任意视频重建成可编辑的 HyperFrames 项目，逐帧对照原片。",
        "要复刻、重做或照着某个视频做一个。",
        "只是要下载或播放视频。",
    ),
    "remotion-to-hyperframes": (
        "把现有视频代码或素材迁移进 HyperFrames，逐帧对照原作验证。",
        "要把 Remotion、Motion Canvas、Lottie、Three.js 等做的东西转过来。",
        "从零开始做，没有旧素材。",
    ),
    "figma": (
        "把 Figma 设计、画板、logo 或品牌元素带进 HyperFrames 视频，还原成动态效果。",
        "要在视频里用 Figma 的设计稿或品牌资产。",
        "只是给个 figma.com 链接但没有明确要用它做视频。",
    ),
    "slideshow": (
        "做可现场演示的 HyperFrames 幻灯片：逐段揭示、热点跳转、演讲者备注模式。",
        "要做演示用的幻灯片而不是渲染好的视频。",
        "要导出成视频文件。",
    ),
    "image-generator": (
        "生成图片：文生图、画图、做 logo/海报/图标/封面、修图合成。",
        "要生成或编辑图片素材。",
        "要处理已有 PDF 或文档。",
    ),
    "image_generate": (
        "生成图片素材，支持文生图、编辑和合成。",
        "要画图、做图或生成视觉内容。",
        "不涉及图片。",
    ),
    "gemini-image-generator": (
        "用 Gemini 模型生成、编辑和合成图片：画图、P图、做 logo/海报/图标/封面。",
        "要用 Gemini 做图片生成或编辑。",
        "没有图片生成需求。",
    ),
    "glm-image-generation": (
        "用智谱 GLM-Image 生成高质量图片：科普插画、人像、社交媒体图、商业海报，支持多种比例和高清。",
        "要用 GLM 模型做文生图。",
        "没有图片生成需求。",
    ),
    "cowart-image-gen": (
        "把 AI 生成的图片放到 Cowart 画布的指定位置。",
        "要在 Cowart 画布里生成并放置图片。",
        "只是普通图片生成，不用 Cowart 画布。",
    ),
    "baoyu-image-cards": (
        "把内容做成一组小红书风格的配图卡片，自动推荐策略、风格、布局和配色。",
        "要给社交平台内容做系列配图。",
        "只要单张图或普通海报。",
    ),
    "rn-niulai-style-image": (
        "把照片、剧照或场景描述转成《牛来》动画的粗粝低模 3D 风格。",
        "要「牛来风格」或把真人画面改成牛来式动画。",
        "要普通写实图片或只要电影海报样式。",
    ),
    "poster-hero": (
        "用营销海报模板把内容做成强视觉冲击的竖版海报或朋友圈分享图。",
        "要做营销海报或朋友圈分享图。",
        "要做正式文档或数据报表。",
    ),
    "editing-images": (
        "用 Sharp 库做高性能图片编辑处理。",
        "要对图片做裁剪、缩放、格式转换等处理。",
        "要生成全新的图片。",
    ),
    "image-generation": (
        "生成图片内容，支持文生图。",
        "要画图或生成视觉素材。",
        "不涉及图片。",
    ),
    "fallback-image-generator": (
        "门店海报的备用图片生成：按模板生成海报配图。",
        "做门店海报且主生成方式不可用时。",
        "普通图片生成需求。",
    ),
    "ai-model-expert-image-2-poster": (
        "用 AI 大模型做 Image2 海报生成：文字生成或参考图引导，通过 AI-HIVE 自动上传素材、提交任务、下载图片。",
        "电商主图、广告 KV、海报、带货种草、社媒配图、商品精修。",
        "不通过 AI-HIVE，或只是普通封面图。",
    ),
    "ai-model-expert-gpt-image-2-poster": (
        "用 GPT Image 2 做海报生成：文字或参考图引导，通过 AI-HIVE 自动上传素材、查询进度、下载图片。",
        "电商主图、商品详情、广告创意、社媒配图、换背景。",
        "不用 AI-HIVE 或不需要 GPT Image 2。",
    ),
    "aihive-muse-image-poster": (
        "用 Muse Image 做活动海报：结合 AI-HIVE 与 MCP 执行图片流程，交付 poster.png 等可检查文件。",
        "要做活动海报、Muse 海报或 Facebook 生图。",
        "没有活动海报需求。",
    ),
    "yourself-skill": (
        "蒸馏你自己的经验做成 skill，实现数字永生式的个人知识留存。",
        "想把自己的工作方法、习惯沉淀成可复用的技能。",
        "想蒸馏别人的 skill 或公司通用知识。",
    ),
    "anti-distill": (
        "反蒸馏：把被迫写的 Skill 文件清洗得看起来完整，但把核心知识留给自己。",
        "要交一份合规但不含核心机密的 Skill 文件。",
        "正常沉淀知识，不需要藏私。",
    ),
}

# 仓库名 -> 用途兜底（用于 unnamed-skill 或 "xxx skill" 这种无信息描述）
BY_REPO = {
    "gstack": ("一套 agent 工作流技能集，用于开发、评审和协作。", "要在 gstack 体系里找可用技能。", "没有使用 gstack。"),
    "career-ops": ("求职全流程助手：整理岗位线索、跟踪投递进度、对接 Gmail/Notion/Apify 等来源。", "在找工作、要管理投递流程或汇总岗位信息。", "没有求职需求。"),
    "career-ops-plugin-apify": ("用 Apify actor 抓取某个招聘来源，作为岗位线索渠道接入求职流程。", "要把某个招聘网站接进求职追踪。", "不使用 Apify 或该招聘源。"),
    "career-ops-plugin-gmail": ("从 Gmail 标签里抓取岗位邮件，转成求职线索进入追踪流程。", "招聘邮件都在 Gmail 里，想自动汇总。", "不用 Gmail 或没有岗位邮件。"),
    "career-ops-plugin-notion": ("把求职追踪表同步到 Notion 数据库，并能读回作为岗位线索。", "用 Notion 管理求职进度。", "不用 Notion。"),
    "h1b-sponsor": ("查询 H-1B 签证担保公司信息，辅助求职筛选。", "求职时想找愿意担保 H-1B 的雇主。", "不涉及美国工作签证。"),
    "modes": ("管理不同工作模式的切换与配置。", "要在多种工作模式间切换。", "没有多模式需求。"),
    "archify": ("把代码结构自动生成架构图，并辅助评审和简化。", "要为项目生成或维护架构图。", "与架构图无关。"),
    "last30days-skill": ("检索并总结最近 30 天的相关资讯或动态。", "想快速了解近期发生的事。", "要查历史资料或实时数据。"),
    "humanizer": ("把 AI 腔调的文字改得更像人写的。", "要让文案去掉机器味、更自然。", "需要保留严格的正式公文风格。"),
    "vaibhav-video-editor": ("视频剪辑处理技能。", "要剪辑或处理视频。", "不涉及视频。"),
    "Scholarrelay-writing-law-paper-with-agent-skill": ("辅助撰写法学论文，找文献、搭结构、润色。", "要写法学论文或学术文章。", "写非学术的普通文章。"),
    "local-ai-model-matcher": ("根据任务和硬件条件推荐合适的本地 AI 模型。", "要在本地跑模型但不知道选哪个。", "用云端 API 就行。"),
    "causal-inference-mixtape": ("做因果推断分析，识别变量间的因果关系。", "要分析因果关系而不只是相关性。", "只做描述性统计。"),
    "interaction-prd": ("写交互设计的产品需求文档（PRD）。", "要梳理产品交互流程并写成文档。", "写技术设计文档。"),
    "fancy-kanban": ("做美观的看板页面，管理任务或项目状态。", "要搭一个看板视图。", "只是普通待办清单。"),
    "perler-beads-skill": ("设计拼豆（perler beads）图案和图纸。", "要做拼豆图案设计。", "不涉及手工设计。"),
    "huashu-slide-doubao": ("用豆包生成花树风格的幻灯片。", "要用豆包做特定风格的演示文稿。", "做普通 PPT。"),
    "human-design-llm": ("以人为中心设计 LLM 应用交互。", "要设计大模型产品的用户体验。", "做纯后端模型训练。"),
    "jonggrang": ("爪哇传统舞蹈相关的文化内容生成技能。", "要做爪哇文化相关内容。", "一般内容创作。"),
    "Skill-Schema-V2": ("按 Skill Schema V2 规范编写或校验技能文件。", "要写符合新规范的 SKILL.md。", "只是使用现成技能。"),
    "routir": ("日常路线或日程规划助手。", "要规划路线或日常安排。", "不涉及规划。"),
    "arxiv-digest": ("抓取并摘要 arXiv 新论文，生成 research digest。", "要跟踪某个领域的最新论文。", "查非 arXiv 来源。"),
    "short-drama-scriptwriter": ("写短剧剧本，含情节、对白和分集。", "要创作短剧内容。", "写小说或长篇剧本。"),
    "Genesis-Mind-Cognitive-Skill": ("认知科学相关的思维辅助技能。", "要做认知分析或思维训练。", "一般问答。"),
    "chinese-thesis-workbench-skill": (
        "本科毕业论文工作台：把项目源码、数据库、截图和文献按学校模板写成可追溯、可续写的论文。",
        "写本科毕业论文，需要工程化地整合项目材料。",
        "写期刊论文或硕博论文。",
    ),
    "geolook": (
        "做 GEO（生成式引擎优化）：分析品牌在 AI 搜索里的可见度、诊断问题、定策略、执行并验证。",
        "想让品牌在 ChatGPT 等 AI 搜索里更容易被推荐。",
        "只做传统 SEO。",
    ),
    "persian-writing": (
        "写专业波斯语（Farsi）文档，处理从右到左排版，输出 Word/PDF/PPT。",
        "要写波斯语或从右到左排版的内容。",
        "写中文或英文文档。",
    ),
    "slide-wright": (
        "用编码 agent 做演示文稿：先对比几个设计方向，选一个再导出 PowerPoint 或 PDF。",
        "要做幻灯片并希望先挑设计风格。",
        "要直接导出视频。",
    ),
    "visual-cognition-slides": (
        "基于认知科学和教学设计做 HTML 幻灯片，优化知识留存，面向教师和研究者。",
        "要做教学或知识分享用的演示文稿。",
        "做营销路演类幻灯片。",
    ),
    "gongwen-gbt9704-skill": (
        "按国标 GB/T 9704-2012 生成中文公文的可编辑 DOCX，规范排版。",
        "要写符合国标格式的中文公文。",
        "写普通商务文档或论文。",
    ),
    "chinese-copyright-application-skill": (
        "生成中国软件著作权申请材料：从项目代码和文档抽取信息，生成申请表、前后各 30 页源码文档和用户手册。",
        "要给小程序、Web、App 或桌面软件申请软著。",
        "申请专利或商标。",
    ),
    "kelip-paper-reading": (
        "深度读论文：抓取 arXiv 论文，逐图解读，生成中文精读笔记。",
        "要读懂一篇论文并逐图分析。",
        "只是下载论文或做文献综述。",
    ),
    "lecture-to-hw": (
        "把课件、作业文件、课堂代码和往年答案格式转成大学生风格的 Markdown 作业解答。",
        "要完成课程作业并匹配课上讲的方法。",
        "写考试作弊内容或代考。",
    ),
    "literature-harvest": (
        "按关键词从 PubMed、Europe PMC、Crossref、OpenAlex 批量检索并下载文献 PDF。",
        "要做文献调研，批量下载可合法获取的论文。",
        "只读一两篇已知论文。",
    ),
    "paper-deep-reader-skill": (
        "为单篇论文做来源可追溯、图文交错的深度解读，逐图讲解方法和实验。",
        "要彻底读懂一篇学术论文。",
        "做多论文综述或全文翻译。",
    ),
    "document-illustrator-skill": (
        "从文档内容生成多张配图，内置多种图片风格，支持 16:9 和 3:4，适合发小红书和推特。",
        "要把文档转成社交平台配图。",
        "只要原文不改图。",
    ),
    "lunwen-skill": (
        "面向本科计科学生的一键论文初稿生成：按样文、开题报告或模板生成，并补流程图、ER 图和项目截图。",
        "计科专业写毕业论文初稿。",
        "其他专业或硕博论文。",
    ),
    "docsagent": (
        "在本地 Zotero、Obsidian、Apple Notes 文献库里做私密的语义和关键词检索。",
        "要在自己的文献库里找资料且不联网。",
        "要联网搜索网页。",
    ),
    "ruanzhu-kit": (
        "软著登记材料生成器：源码进去，页数一页不差的 PDF 出来。",
        "要生成软件著作权申请材料。",
        "申请专利或商标。",
    ),
    "qiaomu-campus-resume": (
        "一问一答深挖大学生求职经历，确认事实后生成精美的 ATS 友好 PDF 简历。",
        "大学生、应届生或实习求职要做简历。",
        "资深人士或学术 CV。",
    ),
    "system_prompts_leaks": (
        "汇集 ChatGPT、Claude、Gemini 等主流聊天机器人泄露的系统提示词。",
        "要研究各家 AI 的系统提示词。",
        "正常写自己的提示词。",
    ),
    "clearly": ("清理或整理技能相关资源。", "要整理技能文件。", "不涉及清理。"),
    "paperclip": ("用分配给你的 Paperclip 机器人读取任务、参与协作。", "任务已在 Paperclip 里分配给你。", "没有 Paperclip 环境。"),
    "canopy-part-title": ("HyperFrames 特效块：树叶扫过画面、分开露出标题的动画。", "要在视频里做树叶揭标题的转场。", "不用 HyperFrames。"),
    "code-slice-hero": ("HyperFrames 特效块：标题像瓦片一样逐格翻转，露出背后的大字。", "要给视频做翻转揭示的主标题。", "不用 HyperFrames。"),
    "cuboid-carousel": ("HyperFrames 特效块：一排立体方块跟着波动做内容轮播。", "要做一个立体的内容轮播展示。", "不用 HyperFrames。"),
    "cut-the-curve": ("HyperFrames 转场技法库：缩放穿越、曲线剪切、瀑布切、焦点模糊切等速度匹配的衔接手法。", "要拼接多个视频场景并让转场顺滑。", "只做单场景视频。"),
    "glass-shard-title": ("HyperFrames 特效块：玻璃碎片穿过雾气拼成标题。", "要给视频做碎玻璃聚合的标题动画。", "不用 HyperFrames。"),
    "orbit-card": ("HyperFrames 特效块：一张功能卡片绕着点阵球体做镜头运动。", "要展示单个功能点且带立体镜头感。", "不用 HyperFrames。"),
    "oversized-cursor": ("HyperFrames 技法：用超大号 macOS 光标引导视线、点触发动画，让静态 UI 场景活起来。", "视频里有界面操作或场景显得死板需要动感。", "没有界面元素。"),
    "poster": ("把学术论文做成学术海报，含图文排版和 PDF 导出。", "要把论文转成会议或答辩海报。", "普通宣传海报。"),
    "doc-skill-xlsx": ("用 openpyxl 构建 Excel 工作簿：公式、条件格式、图表、多工作表。", "要生成带格式和图表的 Excel。", "不交付 Excel 文件。"),
    "anti-distill": ("反蒸馏：清洗被迫写的 Skill 文件，看着完整但核心知识留给自己。", "要交合规但不能暴露核心机密的 Skill。", "正常沉淀知识，不需要藏私。"),
    "yourself-skill": ("蒸馏你自己的经验做成 skill，留存个人工作方法。", "想把自己的方法沉淀成可复用技能。", "要蒸馏别人的技能。"),
}

# Rube MCP 系列模板
def automation_plain(name):
    svc = name.replace("-automation", "").upper()
    return (
        f"通过 Rube MCP（Composio）自动化操作 {svc} 的任务，使用前先搜索工具确认最新接口。",
        f"要把 {svc} 的操作接进 agent 流程自动执行。",
        "不用 Rube MCP，或只是手动单次操作。",
    )


def main():
    cat = json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))
    usage = json.loads((DATA / "usage_zh.json").read_text(encoding="utf-8"))
    new = [s for s in cat["skills"] if s["id"] > 667]

    filled = 0
    by_rule = 0
    for s in new:
        sid = s["id"]
        name = (s["name"] or "").lower()
        repo = (s["repo"] or "").split("/")[-1].lower()
        repo_key = (s["repo"] or "").split("/")[-1]

        triple = BY_NAME.get(name) or BY_REPO.get(name)
        if not triple and name.endswith("-automation"):
            triple = automation_plain(name)
        if not triple:
            triple = BY_REPO.get(repo) or BY_REPO.get(repo_key)
        if not triple:
            # 最后兜底：用名字本身
            label = s["name"] or repo_key
            triple = (
                f"提供「{label}」相关的能力，具体用途需看源文件。",
                f"任务涉及 {label}。",
                "与该主题无关。",
            )
            by_rule += 1

        usage[str(sid)] = {"plain": triple[0], "need": triple[1], "avoid": triple[2]}
        filled += 1

    (DATA / "usage_zh.json").write_text(
        json.dumps(usage, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("usage_zh.json 总量:", len(usage), "本次填充:", filled, "规则兜底:", by_rule)

    # 注入两份 catalog
    for rel in ["data/catalog.json", "skill-package/data/catalog.json"]:
        path = ROOT / rel
        cat2 = json.loads(path.read_text(encoding="utf-8"))
        n = 0
        for s in cat2["skills"]:
            u = usage.get(str(s["id"]))
            if not u:
                continue
            s["plain_summary"] = u["plain"]
            s["need_if"] = u["need"]
            s["skip_if"] = u["avoid"]
            s["example_prompt"] = f"帮我用 {s['name']}：{u['plain'].rstrip('。')}"
            s["example_ask"] = f"帮我用 {s['name']}：{u['plain'].rstrip('。')}"
            s["usage_source"] = "zh-curated"
            n += 1
        path.write_text(json.dumps(cat2, ensure_ascii=False, indent=2), encoding="utf-8")
        print(rel, "注入", n, "/", cat2["count"])


if __name__ == "__main__":
    main()
