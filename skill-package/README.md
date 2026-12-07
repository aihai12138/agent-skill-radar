# agent-skill-radar：帮你挑 AI 技能的工具

一句话：**它像一个“AI 技能导购员”。你说想让 AI 干什么，它帮你从一堆 skill 里挑出能用的，并用大白话告诉你该不该装、怎么装、有没有坑。**

你不用懂 GitHub，也不用懂英文 README。复制一句话发给 AI，它就会帮你查。

---

## 你需要它吗

看看下面几条，中一条就值得装：

- 你经常让 AI 写代码、做文档、查资料，但不知道该装什么技能。
- 你看到一堆 skill 名字，觉得都很厉害，但不知道哪个适合自己。
- 你怕装到乱改文件、乱联网、乱读密钥的技能。
- 你不想一个个点开英文 README 看半天。

如果你只是把 AI 当聊天工具，从来不装技能，那现在可以不用。

---

## 一句话安装

仓库上传到 GitHub 后，复制下面这句，直接发给你正在用的 AI：

```text
请帮我把 https://github.com/aihai12138/agent-skill-radar 这个仓库里的 skill-package 安装成一个叫 agent-skill-radar 的技能，装好后告诉我可以用哪三句话开始。
```

支持 Claude Code、Codex、Cursor、OpenCode、Gemini、WorkBuddy 等能安装 skill 的工具。

---

## 如果你用的是豆包这类聊天工具

豆包本身不能直接安装 skill。你可以先复制这句，让它用大白话给你讲清楚：

```text
我还不会装 AI 技能，请你用大白话告诉我：agent-skill-radar 这个工具是干什么的，我需不需要它，以及我该怎么开始。
```

如果想真正安装，还是要在支持 skill 的 AI 编程工具里操作。

---

## 装好后一句话使用

直接复制，不用改格式：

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

---

## 它不会做什么

- 不会偷偷安装未知 skill
- 不会执行 skill 里的脚本
- 不保证任何 skill 绝对安全
- 不把 Star 高直接说成“好用”

它只做一件事：**先把东西讲明白，再让你自己决定。**

---

## 给开发者

在项目根目录：

```bash
pip install -r requirements.txt
python run_pipeline.py --limit 50
streamlit run web/app.py
```

在 skill 包目录：

```bash
python scripts/search.py --query "review" --limit 5
python scripts/explain.py --id 1
python scripts/risk.py --id 1
python scripts/refresh.py --limit 50
```
