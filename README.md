# AI 自动化迭代驾驶舱 · AI Iteration Cockpit

**用团队现有的 AI 编码助手，把已确认的需求变成可评审、可复测的代码。**

企业可以基于这套开源 **AI 研发员工脚手架** 搭建自己的研发流程。接入现有项目和测试工具，定义哪些文件可以改、哪些步骤需要人批准。驾驶舱按任务依赖调度助手，检查改动范围，运行测试并记录结果。

评审时，团队能查到**改了什么、测的是哪一版、哪些步骤已获批准**。默认交付本地 Git 提交。接入 GitHub 后，驾驶舱可以创建拉取请求（PR），由团队评审和合入。网页供一名负责人在本机操作。

[企业试点指南](docs/pilot.zh-CN.md) · [可接入的工具](#团队已有的工具怎么接) · [接入自己的项目](#接入自己的-git-仓库) · [免账号演示](#先跑一遍演示) · [看视频](#从一份退货需求看开发和验收) · [English](README.en.md)

## 有了 WorkBuddy，为什么还要驾驶舱？

[WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/Overview) 能拆解和执行任务。装好[本项目的桌面技能](docs/adapters.zh-CN.md#从-workbuddy-桌面端发起迭代)后，可以在对话里登记需求、查进度。负责人启动本地驾驶舱后，开发、评审和验收就按项目配置推进。**换一个编码助手，团队仍然可以沿用同一套交付规则。**

举个例子，退货页面和后台接口都改了。测试报告显示通过，后台测的却是上一版。完整流程会核对每个项目的 Git 提交号。**缺少报告时等待，版本不符时阻止交付。** 团队查清实际测试的版本，补做验证后再重试。[查看相关测试](tests/test_pipeline.py)

## 团队已有的工具怎么接

可以只接一个编码助手，沿用团队写好的任务计划。需要 AI 拆任务时，再接规划模型。例如，让千问读需求、拟方案，团队评审后由腾讯的 `codebuddy` 命令改代码。

| 用途 | 可选工具与接入指南 |
| --- | --- |
| 登记和查询 | [WorkBuddy 桌面技能](docs/adapters.zh-CN.md#从-workbuddy-桌面端发起迭代)、[本地 MCP 客户端](docs/mcp.zh-CN.md) |
| [方案规划](docs/agents.zh-CN.md#让千问规划腾讯助手开发) | 阿里千问、腾讯混元、DeepSeek、Kimi、智谱 GLM、豆包、OpenAI GPT、Claude、Gemini |
| [代码开发](docs/adapters.zh-CN.md#选择-ai-编码助手) | [腾讯 WorkBuddy Code CLI](https://www.codebuddy.cn/docs/cli/)（`codebuddy`）、Qwen Code、Claude Code、Codex CLI、Gemini CLI。另有 [GitHub Copilot CLI 示例](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮)。 |
| [智能体与工作流](docs/agents.zh-CN.md#可选-api) | 腾讯 ADP、阿里百炼应用、Dify、扣子。按约定返回方案或修改指定文件。 |
| [模型服务](docs/agents.zh-CN.md#连接自有服务) | Ollama、兼容 OpenAI Chat Completions 的服务、Webhook。也可接入 TokenHub 和硅基流动。 |

[5 个命令行助手预设和 19 项 API 配置](docs/agents.zh-CN.md)包含通用协议、应用和工作流。团队需自行开通所选工具，确认数据发送范围和费用。各项配置的[验证进度](#兼容性与首版状态)不同，尚未逐家完成线上联调。

## 团队如何跑通第一轮迭代

| 你想先确认什么 | 准备什么，跑完看哪里 |
| --- | --- |
| [看懂流程](#先跑一遍演示) | 只需 Python 3.11+。用模拟数据体验审批、验收失败和重试，无需模型账号。 |
| [验证已有编码助手](docs/adapters.zh-CN.md#用一条报销规则验证接入) | 另需 Git 和已登录的助手。用临时项目实际调用一次，看代码能否通过测试、原分支是否保持不变。可能产生费用。 |
| [跟做视频里的退货需求](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮) | 用 Git 和已登录的 Copilot CLI 完成改动。练习会跑 9 项自动测试，你再核对首次收件时间。 |
| [试点自己的项目](docs/pilot.zh-CN.md) | 选一项低风险需求，准备有提交记录的 Git 项目、允许改动的文件和测试命令。取回同一版代码独立复测，记录人工耗时和返工。 |

[![兼容性测试](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT 许可证](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## 从一份退货需求看开发和验收

包裹先到了，顾客还没填退货申请，旧系统无法登记收件。新需求允许先收件、后关联申请。**同一个包裹扫两次只能记一笔，补申请后也要保留首次收件时间。**

**[看完整视频 · 3 分 29 秒 · 1080p](docs/media/return-intake.zh-CN.mp4)**　[跟着视频做](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮) · [中文字幕](docs/media/return-intake.zh-CN.srt)

00:00 企业怎么接入 · 00:09 可选工具 · 00:16 为什么要核对版本 · 00:24 开始退货实操 · 02:29 复测

[![视频片段预览。点击观看企业接入和 Copilot 退货练习](docs/media/team-delivery-preview.gif)](docs/media/return-intake.zh-CN.mp4)

1. **交给驾驶舱。** 启动时指定[已确认的需求文档](examples/return-intake/requirement.md)。在网页里核对技术方案，确认它会保留原始收件记录。
2. **看 AI 怎么改。** 练习预先限定了两个文件和改动顺序。Copilot 先改收件逻辑，再改申请关联逻辑。驾驶舱把通过检查的改动合成一个待验收的版本。
3. **核对结果。** 练习在本地副本上运行 9 项自动测试。你再用虚构包裹走一遍，确认重扫后只有一条记录，补申请后首次收件时间仍是 **09:15**。

[复现退货案例](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮)需要 Python 3.11+、Git 和已登录的 Copilot CLI。只想先看操作界面，可以直接运行下面的离线演示。

## 可以用在哪些项目

适合已有 Git 代码、能说清验收条件、需要反复协调开发和测试的团队。退货只是一个示例，换成自己的业务时，先选一个容易判断对错的改动。

| 项目中的需求 | 交付前怎么判断做对了 |
| --- | --- |
| 费用报销单补交发票后重新送审 | 连点两次提交，原审批人只收到一条待办。 |
| 会员到期后收回导出权限 | 过期账号看不到导出入口，直接调用接口也会被拒绝，有效会员仍能下载。 |
| 订单服务增加退款状态，客服页面同步显示 | 先验证接口，再核对页面。若两个项目分开发布，报告要列出两边实际测试的版本。 |

### 已经有 AI 编码助手，还需要驾驶舱吗？

单次小改动用现有助手就能完成。团队经常要回答“哪一步需要确认”“上次测的代码后来改过吗”“中断后从哪里继续”时，可以把这些步骤和检查交给驾驶舱重复执行。已有构建和验收工具可以通过[命令或 Python 插件](docs/full-delivery.zh-CN.md#结构化适配器)接入。

本地记录可用来复盘决定和验证结果。需要实名审批、多人权限管理或生产发布审计时，请沿用企业现有系统。[查看试点边界与验收表](docs/pilot.zh-CN.md#扩大使用前要核对什么)

### 审批后代码又变了，原来的批准还有效吗？

[完整流程的回归测试](tests/test_pipeline.py)模拟了一次限额调整。评审通过时限额是 200，后续工具却把它改成了 300。

- **审批后、验证开始前改了代码**，即使新版通过测试，提交前也要重新评审。批准过 200，不能直接提交 300。
- **验证工具运行时改了代码，或验证通过后代码又变了**，驾驶舱会停止该任务，阻止提交。查明改动来源后，需要重试该任务。
- **人工验收条件或候选提交变了**，即使用例编号相同，也要重新确认验收结果。

**自己验证一次。** 在驾驶舱项目根目录运行以下测试，需要 Python 3.11+ 和 Git。测试会创建临时 Git 项目，模拟审批后改动代码、部署报告引用旧版本等情况，检查驾驶舱是否拦截。无需模型账号，也不会发布代码。

~~~sh
python -m unittest discover -s tests -p "test_pipeline.py" -v
~~~

## 先跑一遍演示

这是独立的模拟演示。想复现视频中的退货需求，请用[退货练习](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮)。

仓储管理系统（WMS）里的库存数量和实际盘点结果对不上，你来决定如何处理差异，再看这条规则怎样进入方案和测试。演示使用模拟执行器和虚构数据，只需 **Python 3.11 或更高版本**，无需模型账号或业务系统。

第一次使用时，先克隆仓库并进入项目目录。

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
~~~

**Windows PowerShell**

~~~powershell
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

**macOS / Linux**

~~~sh
python3 -m delivery_orchestrator demo --full --ui --fail-first
~~~

已经克隆过可直接进入项目目录。没有 Git 也可以 [下载源码 ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main)，解压后在包含 `delivery_orchestrator/` 的目录执行启动命令。接入自己的仓库或运行测试需要 Git。

保持终端运行，访问它打印的 `http://127.0.0.1:端口/`。不想自动打开浏览器时，在启动命令末尾加 `--no-browser`。完成体验后按 `Ctrl+C` 关闭本地服务。

![WMS 演示中的交付流程、待拍板和各仓库候选版本证据](docs/images/wms-dashboard.zh-CN.png)

1. 在**待拍板**选择盘点差异的处理方式，审批技术方案，再查看任务计划。页面把每个有明确改动范围和依赖关系的任务称为**切片**。本演示已委托系统确认计划。
2. 查看服务端和操作台的独立切片并行执行，按页面提示完成评审和模拟测试合入。
3. `--fail-first` 会让一个验收用例首次失败。在失败用例上选**重新检查**，再填另一张人工验收卡。两张都提交后等待验收通过，再完成模拟发布和签收。

想先看基础流程，可以去掉 `--full`。终端会显示迭代编号。用同一个状态目录运行 `python -m delivery_orchestrator serve 迭代编号` 可以恢复该迭代。若系统使用 `python3`，将后续命令开头的 `python` 换成 `python3`。

<details open>
<summary>需求与技术方案</summary>

可查看并下载需求大纲和技术方案。

方案评审期间，可以导入修订版并查看当前方案版本。

![需求大纲、技术方案与当前方案版本](docs/images/wms-design.zh-CN.png)

</details>

<details open>
<summary>跨仓库切片编排</summary>

服务端和操作台的独立任务可以并行。有依赖的切片要等前置任务完成。

卡片显示所属 Git 仓库和允许改动的路径，执行后可查看已完成步骤及提交号。

![两个仓库的四个切片按两层依赖展示](docs/images/wms-slices.zh-CN.png)

</details>

## 完整流程如何推进

驾驶舱记录你批准的方案、每个任务的改动和正在验收的代码版本。检查失败时，流程会暂停，你可以查看原因、重试相关任务。

~~~mermaid
flowchart TB
    A["需求澄清与方案评审"] --> B["审批并冻结切片计划"]
    B --> C["切片执行与核验"]
    C --> D["集成候选提交"]
    D --> E["测试合入与证据核验"]
    E --> F["发布合入与生产签收"]
~~~

| 交付时要回答的问题 | 驾驶舱如何处理 |
| --- | --- |
| 哪些任务能同时做？ | 每个任务（切片）都有允许改动的范围。独立任务可以并行，有依赖的任务会等前置任务在相关项目中全部完成。 |
| 通过评审后又改了代码怎么办？ | 在独立 Git 副本里执行任务。提交前再核对改动范围和通过检查的那份差异，防止把后来改过的内容一并提交。 |
| 哪些地方需要人决定？ | 在网页查看方案、处理高风险任务和交付确认。是否单独审批任务计划取决于[授权配置](docs/full-delivery.zh-CN.md#接自己的仓库)。 |
| 测试结果能否用于这次发布？ | 逐个项目核对构建、部署和功能验收报告里的提交号。验收失败或仍有未解决项时，流程不会进入发布。 |
| 中途退出怎么办？ | 本地 SQLite 保存状态和决定。可恢复原迭代，在新副本里重试失败任务，对外创建请求前先核对已有结果。 |

默认在本地确认交付。启用 GitHub 后，团队分别合入测试和发布 PR。**构建、部署和业务测试由你接入的工具执行**，驾驶舱核对报告并记录签收。生产签收需要填写证据。[查看报告格式和交付步骤](docs/full-delivery.zh-CN.md#本地核验报告怎样填写)

## 接入自己的 Git 仓库

先配置这项工作可以使用哪些本地 Git 仓库。仓库范围通常由需求和项目结构决定。完整流程由规划器提供切片计划，计划只能引用已登记的仓库。同一个仓库配置可以复用，新的需求或切片计划按迭代提供。

### 按交付流程选择配置

- **基础验收（schema 1）**。你已有切片计划，本轮在一个 Git 仓库里执行和验收改动。

- **完整交付（schema 2）**。需要需求澄清、方案评审、依赖调度和交付验收。要根据需求生成方案和任务，可接入模型规划器。已有方案和计划时，可用默认文件规划器导入。

### 什么是单仓库和多仓库

**Git 仓库**是一套独立管理的代码及其提交历史。一轮需求只改一个 Git 仓库，就是单仓库交付。要改两个或更多独立的 Git 仓库，就是多仓库交付。前端和后端放在同一个 Git 仓库里时，仍然算一个。完整流程支持两种组织方式。

### 从基础验收开始

初次接入建议保留本地交付。先在驾驶舱项目根目录生成配置。`init` 只生成模板，里面的仓库路径是示例，测试命令留空，填好后再启动。

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. 在 `project-setup/delivery.json` 中设置目标仓库路径 `repo` 和本地已有的基线分支 `base`。本轮从该分支的提交开始，未提交的修改不会带入。相对路径以配置文件所在目录为准，Windows 路径可在 JSON 中使用正斜杠。
2. 配置编码助手和测试命令。默认模板使用 Codex 命令。可在初始化命令末尾加 `--agent qwen` 等[编码助手选项](docs/adapters.zh-CN.md#选择-ai-编码助手)，也可[接入模型或智能体 API](docs/agents.zh-CN.md)。将 `verifier.command` 改为项目实际测试命令，`{python}` 表示启动驾驶舱的同一个 Python 解释器。 [GitHub Copilot CLI 接入示例](docs/adapters.zh-CN.md#接入-github-copilot-cli)
3. 把已确认的需求与验收标准保存到 `project-setup/requirement.md`。在 `project-setup/plan.json` 填切片任务、允许修改的文件或目录，以及前置依赖 `needs`。重叠的改动范围需要有明确的依赖顺序。
4. 用下方命令启动，打开终端显示的本机地址。先核对范围并批准计划。测试通过后，按下一节取回代码复测，再决定是否批准候选版本。

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "我的第一个迭代" --ui
~~~

第一次接入时，先安装并登录所选工具，在[临时 Git 项目里试跑](docs/adapters.zh-CN.md#用一条报销规则验证接入)。Windows 上通过 npm 安装工具时，请确认 `node.exe` 可用。指定安装路径时，默认命令模板使用 `executor.command`，助手预设使用 `executor.launcher`。

### 取回本地验收通过的提交

在驾驶舱目录运行 `python -m delivery_orchestrator status 迭代编号`。基础流程查看 `candidate.workspace` 与 `candidate.commit`。完整流程在 `candidates` 下按仓库查看工作区和提交。默认状态目录是 `.delivery`，它必须放在待修改的 Git 项目之外。如果启动时指定了 `--state-dir`，查询和恢复时也在子命令前传入同一路径。

在目标仓库打开终端，先用 `git status` 确认工作区干净。把下面两个占位符换成状态中同一仓库的工作区绝对路径和完整提交号。

~~~sh
git fetch "<候选工作区的绝对路径>" "<完整候选提交号>"
git rev-parse FETCH_HEAD
~~~

两条命令都成功，且输出的提交号与验收记录一致后，再新建评审分支。若分支名已占用，请换一个新名字。

~~~sh
git switch -c cockpit-review FETCH_HEAD
~~~

在该分支检查差异并重跑项目测试。多仓库交付时，分别取回各自的候选提交。

### 配置完整交付和 GitHub

- **完整交付**。运行 `python -m delivery_orchestrator init project-setup-full --full`，登记各仓库的本地路径、开发基线、测试分支和发布分支。按指南配置规划、执行和证据适配器，再用配置及需求文件启动。 [完整交付接入步骤](docs/full-delivery.zh-CN.md#接自己的仓库)
- **GitHub PR**。基础流程可将 `publisher.kind` 配为 `github`，`publisher.repository` 配为 `OWNER/REPO`。配置 Git HTTPS 认证并登录 GitHub CLI。框架在候选获批后创建该轮迭代分支和待人工合入的 PR。完整流程使用 `forge` 配置测试和发布目标。 [完整流程中的 GitHub 配置](docs/full-delivery.zh-CN.md#接自己的仓库)
- **接已有工具**。基础流程提供执行、验证和发布接口。完整流程支持命令或 Python 插件交换结构化 JSON，可接入模型规划、CI 报告、功能验收和代码托管。 [基础扩展接口](docs/adapters.zh-CN.md) · [结构化适配器](docs/full-delivery.zh-CN.md#结构化适配器)

网页面向本机单人操作。命令和插件以本机权限运行，请配置可信工具，并通过工具自身的凭据存储或环境变量提供认证信息。

## 兼容性与首版状态

**本地验证**　Windows、Python 3.14 下通过 68 项自动化测试。[跨厂商用例](tests/test_agent_api.py)用本机模拟服务返回千问的任务计划和腾讯 ADP 的文件改动，在临时 Git 项目中执行检查。审批和外部系统响应由测试模拟。可按[接入指南](docs/agents.zh-CN.md#试用前检查)复测。

**跨平台验证**　[提交 `1070405` 的六组检查](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/runs/51759937693)覆盖 Windows、macOS 和 Ubuntu 上的 Python 3.11、3.14。[查看主分支最新结果](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml?query=branch%3Amain)

| GitHub 联调 | v0.1 预览版历史记录 |
| --- | --- |
| 单仓库 GitHub 联调 | GitHub Copilot CLI 在私有测试仓库的本地副本中修改代码，通过实际单测。候选获批后，框架创建了远端 PR。 |
| 双仓库 GitHub 联调 | GitHub Copilot CLI 按依赖顺序完成两个仓库的任务。测试 PR 合入后，使用实际合入的提交完成本地接口验收，框架随后创建了两个待人工合入的发布 PR。 |

上述两次联调使用私有测试仓库和虚构用例。生产部署与生产签收仍待实测。

安装 Git 后，在项目根目录运行离线测试。

~~~sh
python -m unittest discover -s tests -v
~~~

## 代码与规范入口

| 内容 | 入口 |
| --- | --- |
| AI 编码助手 | [项目上下文、可运行命令和配置入口](AGENTS.md) |
| 命令与编排 | [命令入口](delivery_orchestrator/__main__.py) · [单仓库引擎](delivery_orchestrator/engine.py) · [完整流程](delivery_orchestrator/pipeline.py) |
| 驾驶舱与存储 | [网页界面](delivery_orchestrator/ui/) · [本地服务](delivery_orchestrator/server.py) · [SQLite 状态存储](delivery_orchestrator/store.py) |
| 配置与计划 | [配置规范](spec/config.schema.json) · [单仓库切片计划](spec/plan.schema.json) · [多仓库切片计划](spec/full-plan.schema.json) |

## 反馈与贡献

普通问题和接入建议可以提交到 [GitHub Issues](https://github.com/tongxuanrui/ai-iteration-cockpit/issues)。请附上复现步骤和脱敏后的错误信息。提交改动前可参考[贡献指南](CONTRIBUTING.md)。涉及安全风险时，请先阅读[安全报告说明](SECURITY.md)。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。
