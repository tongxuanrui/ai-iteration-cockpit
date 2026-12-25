<h1 align="center">AI 自动化迭代驾驶舱</h1>

<p align="center"><strong>让 AI 编码助手按团队的流程交付代码</strong></p>

<p align="center">
  <a href="#快速体验">快速体验</a> ·
  <a href="docs/pilot.zh-CN.md">企业试点</a> ·
  <a href="docs/setup.zh-CN.md">项目接入</a> ·
  <a href="README.en.md">English</a>
</p>

**AI Iteration Cockpit** 是一套开源的 AI 研发员工脚手架。接入团队已有的 Git 项目和测试工具后，驾驶舱按计划调度编码助手，检查改动范围，把测试结果和对应的代码版本一起交给团队评审。

装好 [WorkBuddy 桌面技能](docs/adapters.zh-CN.md#从-workbuddy-桌面端发起迭代)后，可以在对话里登记需求、查进度。负责人启动驾驶舱后，开发和验收就按项目规则推进。**更换编码助手时，审批规则和测试流程可以沿用。**

## 从需求到验收

> 退货包裹先到了，顾客还没填申请。系统要允许先收件、后关联，重复扫码只能记一笔。

1. **评审方案**　把[已确认的需求文档](examples/return-intake/requirement.md)交给驾驶舱，确认补关联时会保留首次收件时间。
2. **执行任务**　按示例预设的顺序，驾驶舱先让 Copilot 改收件逻辑，再改关联逻辑，最后跑 9 项自动测试。
3. **复测结果**　09:15 收件，09:40 重扫。补关联后，只有一条收件记录，首次收件时间仍是 **09:15**。

完整流程按 Git 提交号核对测试报告。缺少报告时，驾驶舱会等待。版本不符时，驾驶舱会阻止交付。

[跟做教程](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮) · [下载视频（3 分 29 秒）](https://github.com/tongxuanrui/ai-iteration-cockpit/raw/refs/heads/main/docs/media/return-intake.zh-CN.mp4) · [中文字幕](docs/media/return-intake.zh-CN.srt)

## 接入已有工具

已有任务计划时，先接一个编码助手就能开始。需要 AI 拟方案、拆任务时，再选规划模型。

<table>
  <tr><th width="104">用途</th><th>可选工具</th></tr>
  <tr><td>需求登记</td><td>WorkBuddy 桌面端、支持本地 MCP 的客户端</td></tr>
  <tr><td>任务规划</td><td>阿里千问、腾讯混元、DeepSeek、Kimi、智谱 GLM、豆包、GPT、Claude、Gemini</td></tr>
  <tr><td>修改代码</td><td>WorkBuddy Code、Qwen Code、Claude Code、Codex CLI、Gemini CLI、<a href="docs/adapters.zh-CN.md#接入-github-copilot-cli">Copilot 示例</a></td></tr>
  <tr><td>服务接入</td><td>腾讯 ADP、阿里百炼、Dify、扣子、Ollama、Webhook、<a href="docs/agents.zh-CN.md#连接自有服务">兼容接口</a></td></tr>
</table>

项目提供 [5 个命令行助手预设和 19 项 API 配置](docs/agents.zh-CN.md)。部分接口仅做过模拟验证，试点前请用团队账号联调。

## 快速体验

只需 **Python 3.11+**，无需模型账号。离线演示用虚构的库存数据模拟开发和验收。系统里记了 12 件，实际只有 11 件，你来决定差异怎么处理。

**Windows** 可以[下载源码 ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main)，完整解压后双击 `start-demo.cmd`。也可以用 Git 从终端启动。

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
python -m delivery_orchestrator demo --full --ui
~~~

已有源码时，进入包含 `delivery_orchestrator` 文件夹的目录，只运行最后一行。macOS 或 Linux 上可将 `python` 换成 `python3`。

保持终端开启，从网页的「待拍板」开始。浏览器没打开时，访问终端显示的本机地址。[跟着提示完成第一次验收](docs/iteration-walkthrough.zh-CN.md#从需求走到交付完成)

![离线演示中，左侧处理待确认事项，右侧查看正在验收的代码版本](docs/images/wms-dashboard.zh-CN.png)

## 接入自己的 Git 仓库

- [先试一个小需求](docs/pilot.zh-CN.md)。选一个已有测试的 Git 项目，限定允许修改的文件，交给另一位同事独立复测。
- [接入开发和测试工具](docs/setup.zh-CN.md)。按项目设置分支、任务和测试命令。默认交付本地 Git 提交。
- [接入团队发布流程](docs/full-delivery.zh-CN.md#接自己的仓库)。由现有流水线提供构建、部署和验收报告。启用 GitHub 后，驾驶舱可以创建拉取请求（PR），由团队评审和合入。

网页供一名负责人在本机操作。企业的实名审批、权限管理、生产发布和回退由现有系统负责。[上线前检查清单](docs/pilot.zh-CN.md#扩大使用前要核对什么)

---

[验证记录](docs/setup.zh-CN.md#兼容性与首版状态) · [贡献指南](CONTRIBUTING.md) · [报告问题](https://github.com/tongxuanrui/ai-iteration-cockpit/issues) · [安全说明](SECURITY.md) · [MIT 许可证](LICENSE)
