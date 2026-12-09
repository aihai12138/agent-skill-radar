<div align="center">

<img src="docs/banner.svg" alt="Agent Skill Radar" width="900">

<br>

![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)
![Skills](https://img.shields.io/badge/Skills-2968-orange.svg)
![Repos](https://img.shields.io/badge/Repos-1597-green.svg)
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

## 🤖 先回答一个扎心的问题：用户能直接问 AI，为什么还要你？

问得好。现在谁都会直接问 AI「我该装什么 skill」——**这个习惯改不了，也不用改**。
但 AI 会瞎编：编出一个根本不存在的 skill 名字、把文档里「提到 curl」说成危险、把 Star 高直接说成好用。🙃

所以这个项目的定位**不是另一个导购入口**，而是：

> 🛡️ **Agent Skill Radar = AI 回答 skill 问题时，背后那个「验货章 + 事实底座」。**
> 用户还是问 AI，但 AI 查我们的数据，才不会张口就编。

它给的是**可复核的事实**，而不是又一轮「听我的」：

| AI 想说的话 | 我们让它先查的证据 |
|---|---|
| 🤔 这玩意是干嘛的？ | 💬 从 description 提纯的中文用途，不是照抄英文 README |
| 🎯 我到底需不需要？ | ✅ 什么情况该装、什么情况别碰，直接说 |
| ⚠️ 这个 skill 安全吗？ | 🔍 扫到几处、在代码块还是说明文字、**带 GitHub 原文行号链接**，点开自己核对 |
| 📊 数据有多全？ | 🕒 快照时间、完整正文/片段/仅索引分档，如实标注不装懂 |

查不到就明说「我们没收录」，**不编一个出来**。热度不等于质量，风险提示不等于安全认证。🫶

```mermaid
flowchart LR
    A[用户问 AI: 该装什么] --> B[AI 查我们的验货数据]
    B --> C[2968 个真实技能 + 用途提纯]
    C --> D[风险证据带 GitHub 行号链接]
    D --> E[AI 带证据回答, 不瞎编]
    E --> F{用户自己决定}
    F -->|要装| G[给出安装命令]
    F -->|先不装| H[说明原因]
```

---

## 🚀 30 秒上手：复制一句话就行

### 第一步：装这个「验货章」🧑‍💻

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

> 💡 装好之后，问它「这个 skill 安全吗」时会先跑 `verify.py` 出一份验货报告：用途、什么时候用/别用、数据完整程度、风险等级和带链接的证据、快照时间——**基于证据回答，不凭记忆编**。数据旧了？让它跑 `refresh.py`，直接从 GitHub 拉最新快照，不用项目仓库、不用 token。

---

## 📊 它手里有什么

- 🧩 **2968 个技能条目**，来自 **1597 个**热门 `agent-skills` 仓库
- 📝 每条含：用途分类、热度、更新时间、质量信号、风险证据、安装线索、数据来源
- 🔥 默认按**热度优先 + 近期更新加权**排序，另提供分类、风险、中文友好筛选

每个技能都有一句**属于它自己**的用途说明 🗣️——从它 README 里的 description 提纯出来，讲清「它能帮你干什么 / 什么情况适合用 / 什么情况先别用」。分类只是筛选标签，**不决定你看到什么**：就算分到「其他」，用途也照常展示，不让你对着一句"说明不够标准"发呆。

10 类标签方便筛选 🗂️：产品与营销、代码审查、文档与写作、效率与协作、数据与 AI、测试与质量、前端与 UI、研究与学习、运维与部署、安全与合规。判不准的归「其他」，用途说明不受影响。

找不到名字也没关系 🔎：搜索页有「按用途快速找」，写论文、做表格、做 PPT、审代码、生成图片……点一下就出结果，还能直接搜中文用途（同义词也能命中，比如搜「表格」会找到 Excel/xlsx 相关技能）。

不只是罗列技能 🧩：看板还有「**场景套餐**」——按"写长报告 / 做数据汇报 / 接手陌生代码库 / 部署上线"这类真实任务，一次配一组能搭伙用的 skill；「**仓库视角**」则按仓库看整批收录，方便找到一整套技能源。

专业归专业，也得有点乐趣 🎭：榜单和搜索里有「**有趣的玩意**」标签，收了狗头军师、摸鱼护栏、官方吐槽机、会议照妖镜这类**真实收录、确实有点意思**的 skill。标签是叠加的，不污染正经分类；搞怪的是名字和场景，用途、完整度、风险证据一样不少。要看就切到榜单的「🎭 有趣的玩意」页，或搜索时勾「只看有趣的玩意」。

数据真实来自公开 GitHub 🐙，走搜索快照 + frontmatter 片段采集，**不需要 token** 🔑。

---

## 🛡️ 先把话说在前面

**它不会做这些** 🚫：

- 🚫 不会偷偷安装未知 skill
- 🚫 不会执行 skill 里的任何脚本
- 🚫 不保证任何 skill 绝对安全
- 🚫 不把 Star 高直接说成「好用」

**数据也不是完美的** ⚠️：

- 📦 收录内容分三档：**完整正文 980 个** / **说明片段 233 个** / **仅索引 1755 个**，界面和目录里都标出来了
- 🔒 只做静态分析，**不执行外部脚本**
- 📉 规则判断会保留证据，但也确实会出错：人工标注 30 个样本，分类一致率 **30.0%**，风险一致率 **56.7%**。修正「子串误判」（`pricing` 里的 `ci` 曾被当成运维）、去掉正文兜底之后，一致率从 36.7% 降到 30.0%——旧数字里有一批是靠误伤「蒙对」的，修掉后露出了关键词表覆盖不足的真问题。当前规则**只能当线索，不能当结论**——报告在 [`experiments/results/validation_summary.json`](experiments/results/validation_summary.json)
- 🔍 **风险扫描做了「位置感知」升级**：文档里「提到 curl / API_KEY」不再算风险，只有代码块或命令行里真的执行才算。升级后高风险从 29 条降到 16 条，`claude-api` 这类教人用 API 的参考文档不再被冤枉。每条证据都能点开跳到 GitHub 原文那一行。
- ⚠️ **但仍约有 18.7% 误报**：代码块里的配置/示例偶尔会被当成命令（如 playwright 的 `url:` 配置）。逐条核验记录在 [`experiments/results/risk_false_positive_review.json`](experiments/results/risk_false_positive_review.json)。**带证据、可复核，但不承诺零误报。**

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
python skill-package/scripts/verify.py --id 1    # 一句话验货报告，带证据链接
python skill-package/scripts/refresh.py --check # 比对本地与 GitHub 快照版本
python skill-package/scripts/refresh.py         # 拉最新快照覆盖本地（装包用户也能用）
```

skill 包的设计逻辑：**AI 是入口，本包是入口背后的质检数据源**。`verify.py` 把「用途 + 完整度 + 风险证据链接 + 快照时间」一次性给 AI，让它回答风险类问题时有据可查，而不是凭记忆下结论。

### 部署成网站 🌐

看板是纯 Streamlit 应用，不依赖数据库服务，`data/catalog.json` 就是全量快照。云服务器上装好依赖后一条命令即可：

```bash
python -m streamlit run web/app.py --server.port 8501 --server.address 0.0.0.0
```

建议套一层 Nginx 反向代理 + HTTPS；更新数据只需重跑采集脚本或让 skill 包里的 `refresh.py` 拉新快照。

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
