<div align="center">

<img src="docs/banner.svg" alt="Agent Skill Radar" width="900">

<br>

![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)
![Skills](https://img.shields.io/badge/Skills-667-orange.svg)
![Repos](https://img.shields.io/badge/Repos-132-green.svg)
![API Key](https://img.shields.io/badge/API%20Key-Not%20Needed-brightgreen.svg)
![Skills](https://img.shields.io/badge/Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20WorkBuddy-7c3aed.svg)

</div>

---

## 😫 先说说你大概率遇到过的场景

你听人说「给 AI 装了 skill 之后像开了挂」🚀，于是去 GitHub 搜了一下。然后：

- 🫠 出来几百个仓库，名字一个比一个酷：`superpowers`、`gstack`、`humanizer`、`impeccable`……你盯着看半天，**还是不知道它到底帮你干嘛**。
- 📖 README 第一句是 "A curated collection of agentic workflows for..."，你读完只知道它很厉害，**不知道自己要不要装**。
- 🤷 有人说这个必装，有人说这个是玩具。**你不知道该信谁**。
- 💥 好不容易装了一个，结果它乱改你的文件，或者压根没跑起来。**装之前没人告诉你它有这些行为**。
- 🔎 想找个「能帮我写周报」的 skill，翻了十几页，还是没找到。

这不是你不会用。**是这些 skill 从来没人认真翻译成人话。** 💬

---

## 🎯 一句话说清我们能做什么

> 🧭 **Agent Skill Radar = AI 技能导购员 + 检查员。**

你说想让 AI 干什么，它从 **667 个真实技能**里挑出合适的，然后只回答你四个问题：

| 你的问题 | 它怎么回答 |
|---|---|
| 🤔 这玩意是干嘛的？ | 💬 大白话讲清楚，不堆术语 |
| 🎯 我到底需不需要？ | ✅ 什么情况该装、什么情况别碰，直接说 |
| 📦 怎么装？ | 📋 复制一句话发给 AI，不用懂 GitHub |
| ⚠️ 有没有坑？ | 🔍 会不会联网、改文件、读密钥，证据摆出来 |

它不替你做决定，**只把东西摊开讲明白**。🫶

```mermaid
flowchart LR
    A[你说一句人话] --> B[从 667 个技能里筛选]
    B --> C[按热度 + 近期更新排序]
    C --> D[大白话讲解 + 风险证据]
    D --> E{你来决定}
    E -->|要装| F[给出安装命令]
    E -->|先不装| G[告诉你为什么]
```

---

## 🚀 30 秒上手：复制一句话就行

### 第一步：装这个「导购员」🧑‍💻

**如果你用 Claude Code / Codex / Cursor / OpenCode / Gemini / WorkBuddy** 这类能装 skill 的工具 🤖，把下面这句**原样复制**，发给你正在用的 AI：

```text
请帮我把 https://github.com/aihai12138/agent-skill-radar 仓库里的 skill-package 安装成一个叫 agent-skill-radar 的技能，装好后告诉我可以用哪三句话开始。
```

**如果你用豆包这类聊天工具** 💬（不能直接装 skill），先复制这句让它给你讲明白：

```text
我还不会装 AI 技能，请你用大白话告诉我：agent-skill-radar 这个工具是干什么的，我需不需要它，以及我该怎么开始。
```

### 第二步：装好后，直接这样问它 ✨

```text
帮我找一个做代码审查的 skill，用大白话讲清楚它干啥、我需不需要、怎么装。
```

```text
有没有适合做 PPT 或写文档的 skill？给我挑 3 个，按热门程度排。
```

```text
这个 skill 会不会乱装东西、乱读密钥？把风险说成人话。
```

```text
我想让 AI 帮我查资料写报告，应该装哪个 skill？别讲术语。
```

更完整的傻瓜教程见 [`skill-package/README.md`](skill-package/README.md) 📖 和看板里的「怎么安装使用」页 🖥️。

---

## 📊 它手里有什么

- 🧩 **667 个技能条目**，来自 **132 个**热门 `agent-skills` 仓库
- 📝 每条含：用途分类、热度、更新时间、质量信号、风险证据、安装线索、数据来源
- 🔥 默认按**热度优先 + 近期更新加权**排序，另提供分类、风险、中文友好筛选

9 大分类，覆盖常见场景 🗂️：

| 分类 | 数量 | 分类 | 数量 |
|---|---:|---|---:|
| 🤖 数据与 AI | 142 | ⚙️ 运维与部署 | 96 |
| 🎨 前端与 UI | 94 | 📣 产品与营销 | 83 |
| ✍️ 文档与写作 | 82 | 🔍 代码审查 | 80 |
| 🤝 效率与协作 | 38 | 🧪 测试与质量 | 34 |
| 📚 研究与学习 | 18 | | |

数据真实来自公开 GitHub 🐙，走搜索快照 + frontmatter 片段采集，**不需要 token** 🔑。

---

## 🛡️ 先把话说在前面

**它不会做这些** 🚫：

- 🚫 不会偷偷安装未知 skill
- 🚫 不会执行 skill 里的任何脚本
- 🚫 不保证任何 skill 绝对安全
- 🚫 不把 Star 高直接说成「好用」

**数据也不是完美的** ⚠️：

- 📦 收录内容分三档：**完整正文 487 个** / **说明片段 34 个** / **仅索引 146 个**，界面和目录里都标出来了
- 🔒 只做静态分析，**不执行外部脚本**
- 📉 规则判断会保留证据，但也确实会出错：首次人工标注 30 个样本，分类一致率只有 **36.7%**，风险一致率 **56.7%**。当前规则**只能当线索，不能当结论**——报告在 [`experiments/results/validation_summary.json`](experiments/results/validation_summary.json)

**热度 ≠ 质量，风险提示 ≠ 安全认证。** ⚖️ 它只负责把东西讲明白，最后判断交给你。

---

## 🧰 项目里有什么（两层交付物）

1. 👀 **给人看的**：[自动生成的技能目录 CATALOG.md](CATALOG.md) + Streamlit 看板（首页榜单、搜索筛选、技能详情、安装指引、验证报告）
2. 🤖 **给 Agent 用的**：[可安装的 skill 包 skill-package/](skill-package/) —— 别人装了之后，可以直接在对话里搜技能、看讲解、查风险

### 本地运行（开发者）🛠️

```bash
pip install -r requirements.txt
python run_import_expanded.py       # 从快照导入并扩充数据
streamlit run web/app.py            # 打开看板
```

其他脚本：

```bash
python run_pipeline.py --limit 5    # 从 GitHub API 在线采集（可选，需 token 提额）
python experiments/validate.py      # 重新生成验证报告
python skill-package/scripts/search.py --query "code review" --limit 5
python skill-package/scripts/explain.py --id 1
python skill-package/scripts/risk.py --id 1
```

### 项目结构 📁

```text
agent-skill-radar/
├── docs/                   # README 横幅等素材
├── config/                 # 发现规则、分类词表、风险规则、运行配置
├── collector/              # GitHub API、文件树、README、raw 内容采集
├── parser/                 # SKILL.md frontmatter 与正文解析
├── analyzer/               # 分类、质检、风险、热度排序
├── storage/                # SQLite 存储
├── experiments/            # 人工标注与规则验证
├── report/                 # 生成 CATALOG.md 与 catalog.json
├── web/                    # Streamlit 看板
├── skill-package/          # 可安装 skill 包（给别人用）
├── data/                   # 数据集与 GitHub 搜索快照
├── run_pipeline.py          # 从 GitHub API 在线采集
└── run_import_expanded.py   # 从搜索快照导入并扩充真实技能
```
