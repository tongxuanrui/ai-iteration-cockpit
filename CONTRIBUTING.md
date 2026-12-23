# 参与贡献 · Contributing

普通问题和接入建议可以发到 [Issues](https://github.com/tongxuanrui/ai-iteration-cockpit/issues)。涉及安全风险时请先看[安全报告说明](SECURITY.md)。

## 复现和验证

1. 说明使用的是离线演示、退货练习还是自己的项目。附上操作系统、Python 和 Git 版本、出错步骤、预期与实际结果。用虚构数据复现，删掉日志中的密钥、个人路径和业务内容。
2. 在独立分支修改代码。修复缺陷时，尽量加一个能重现问题的测试。若改变了命令、配置或审批行为，同步更新相关中英文文档。
3. 在项目根目录用 Python 3.11+ 和 Git 运行下面的测试。测试会创建临时 Git 仓库，使用本地 HTTP 服务和模拟的 GitHub 响应，无需模型账号。改动网页时，也可以用第二条命令检查界面。

~~~sh
python -m unittest discover -s tests -v
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

提交 PR 时说明改了什么、如何验证、哪些外部服务没有实测。请勿提交本地状态目录、模型会话、凭据或真实业务数据。

## English

For ordinary bugs, [open an issue](https://github.com/tongxuanrui/ai-iteration-cockpit/issues) with the workflow, OS, Python and Git versions, reproduction steps, and expected and actual results. Use synthetic examples and redact logs. Follow [SECURITY.md](SECURITY.md) for sensitive reports.

Work on a branch. Include a regression test for a bug when possible. Update the affected Chinese and English instructions if behavior changes. Run the commands above from the project root with Python 3.11+ and Git. The first runs the offline suite with local repositories and simulated GitHub responses. The second opens the dashboard with a simulated failure for UI checks.

In your PR, describe the change, tests, and any unverified integrations. Keep local state, agent transcripts, credentials, and private project data out of commits.
