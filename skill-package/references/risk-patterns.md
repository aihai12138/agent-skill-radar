# 风险规则说明

风险扫描只分析 `SKILL.md` 文本，不执行任何脚本。

当前规则检测：

- shell 命令
- curl / wget / fetch / requests 等网络访问
- 环境变量与密钥读取
- 破坏性命令
- 外部链接
- 安装命令

命中结果分三档：medium / high / info，最后汇总成 low / medium / high。命中只代表“值得人工查看”，不代表一定危险；未命中也不等于绝对安全。
