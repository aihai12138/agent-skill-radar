# agent-skill-radar：帮你挑 AI 技能的工具

一句话：**它是 AI 回答「该装什么 skill、这个 skill 安不安全」时的验货章 + 事实底座。** AI 很容易一本正经地编出根本不存在的 skill 名字、把文档里提了一句 curl 就说成危险；这个工具让 AI 回答前先查一份真数据——技能是不是真的存在、到底能干嘛、有没有坑、证据在哪一行。

你不用懂 GitHub，也不用懂英文 README。复制一句话发给 AI，它就会帮你查，还能直接弹出一个可视化面板给你看。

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

## 怎么更新

装了以后想跟上新版本，分两种情况：

**只是想更新数据**（技能变多了、快照更新了）——直接发这句给 AI：

```text
帮我更新 agent-skill-radar 的数据快照。
```

它只换数据文件，很快，不动技能本身。

**想更新技能本身**（技能说明改了、加了新用法）——比如这次新增了"直接看面板"的能力，老版本里没有。数据刷新不管这个，得重装。发这句给 AI：

```text
请从 https://github.com/aihai12138/agent-skill-radar 重新拉最新的 skill-package，覆盖安装我本地的 agent-skill-radar 技能，装好后告诉我更新了什么。
```

分不清该用哪种？**直接重装**，最省事也最不容易漏。重装前如果自己改过技能里的东西，记得先备份。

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

想直接看榜单、不想一句句问？发这句：

```text
打开技能雷达面板，让我看看有哪些 skill。
```

AI 会把这个已经发布的看板链接发给你，点开就能看：热门榜、有趣的玩意、搜索筛选、每条技能的中文用途和风险证据都在里面。

**看板地址（发给 AI 让它转给你，或自己直接点）：**

```text
https://agent-skill-radar.app.workbuddy.host/?sharecode=VLL4PRV5AZ
```

注意 `?sharecode=VLL4PRV5AZ` 这串要带全，删了会进不去。链接是发布好的，不用你装任何东西。偶尔打不开（502）是托管服务暂时没就绪，等一下再点。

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
