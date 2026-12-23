# 安全报告 · Security reporting

如果你发现审批可能被绕过、候选版本与验收证据不一致、敏感信息泄露等安全问题，请勿把复现细节、配置、密钥或状态数据库发到公开的 Issue、PR 或评论中。

1. 打开[项目安全页](https://github.com/tongxuanrui/ai-iteration-cockpit/security)。如果能看到 **Report a vulnerability**，请通过该入口私下报告。
2. 如入口不可用，请仅在 [Issues](https://github.com/tongxuanrui/ai-iteration-cockpit/issues) 请求维护者提供私下联系渠道，暂不公开问题细节。
3. 通过私下渠道提供受影响的提交号、运行环境、预期行为、实际影响，以及使用虚构数据的最小复现步骤。

接入项目时请先检查配置中要执行的命令、插件和目标分支。练习使用本地副本，配置的外部程序仍会以本机账号的权限运行。请按需授予工具访问权限。

## English

Keep sensitive details, credentials, configurations, and state databases out of public issues, pull requests, and comments. Examples include approval bypasses, evidence tied to the wrong commit, or unexpected disclosure of private data.

Use **Report a vulnerability** on the [Security page](https://github.com/tongxuanrui/ai-iteration-cockpit/security) if available. Otherwise, use [Issues](https://github.com/tongxuanrui/ai-iteration-cockpit/issues) only to request a private contact method. Share the affected commit, environment, expected behavior, impact, and a minimal reproduction using fictional data privately.

Review commands, plugins, and target branches before connecting a project. External tools run with the local user's permissions even when working in a separate checkout. Give tools only the access they need.

[GitHub 私下报告指南 · GitHub reporting guide](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately)
