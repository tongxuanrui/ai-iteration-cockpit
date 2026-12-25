# AI 自动化迭代驾驶舱 · AI Iteration Cockpit

**让团队已有的 AI 助手按项目规则开发，把一份确认过的需求变成可复测、可评审的代码。**

企业可以用这套开源 **AI 研发员工脚手架** 搭建自己的研发流程。接入 Git 项目和测试工具后，驾驶舱按任务依赖调度编码助手，检查改动范围，运行测试，并记录审批结果和对应的代码版本。

[接入现有项目](#团队如何跑通第一轮迭代) · [查看支持的工具](#团队已有的工具怎么接) · [免账号试跑](#先跑一遍演示) · [看实操视频](#从一份退货需求看开发和验收) · [English](README.en.md)

## 有了 WorkBuddy，为什么还要驾驶舱？

[WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/Overview) 能拆解和执行任务。装好[配套技能](docs/adapters.zh-CN.md#从-workbuddy-桌面端发起迭代)后，你可以在对话里登记需求、查进度。**团队在驾驶舱里配置开发、审批和验收规则，换了编码助手也能沿用。**

比如，昨天测试通过了，今天 AI 又改了代码。还能用昨天的报告交付吗？在完整流程中，驾驶舱会核对 Git 提交号。**报告和代码版本对不上，就暂停交付，等新版验证通过。** [查看回归测试](tests/test_pipeline.py)

## 团队已有的工具怎么接

比如，业务同事在 WorkBuddy 登记需求。负责人启动迭代，千问起草方案，团队审核后由 Qwen Code 改代码。驾驶舱调用项目测试，核对结果，团队决定是否合入。

| 用途 | 可选工具与接入指南 |
| --- | --- |
| 登记需求、查进度 | [WorkBuddy 桌面技能](docs/adapters.zh-CN.md#从-workbuddy-桌面端发起迭代)、[本地 MCP 客户端](docs/mcp.zh-CN.md) |
| [拟方案、拆任务](docs/agents.zh-CN.md#让千问规划腾讯助手开发) | 阿里千问、腾讯混元、DeepSeek、Kimi、智谱 GLM、豆包、OpenAI GPT、Claude、Gemini |
| [在项目里改代码](docs/adapters.zh-CN.md#选择-ai-编码助手) | 腾讯 WorkBuddy Code（`codebuddy`）、Qwen Code、Claude Code、Codex CLI、Gemini CLI。另有 [GitHub Copilot CLI 示例](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮)。 |
| [接智能体和工作流](docs/agents.zh-CN.md#可选-api) | 腾讯 ADP、阿里百炼应用、Dify、扣子。按约定返回方案或修改指定文件。 |
| [接内部服务](docs/agents.zh-CN.md#连接自有服务) | Ollama、兼容 OpenAI Chat Completions 的服务、Webhook。也可接入 TokenHub 和硅基流动。 |

[5 个编码助手预设和 19 项 API 配置](docs/agents.zh-CN.md)包括通用协议和工作流。网页由一名负责人在本机操作。请用团队账号验证所选服务，项目尚未逐家完成线上联调。

## 团队如何跑通第一轮迭代

1. **选一个小改动。** 比如，报销单补交发票后应回到原审批人，连点两次也只能生成一条待办。把这两条写进需求和验收标准。
2. **接上项目和测试。** [配置项目路径、分支、编码助手和测试命令](#接入自己的-git-仓库)。已有任务计划可从[基础流程](#从基础验收开始)开始。需要模型拆任务，就用[完整流程](docs/full-delivery.zh-CN.md#接自己的仓库)。
3. **核对这次改动。** 看测试是否通过、待办是否交给了原审批人。[取回代码复测](#取回本地验收通过的提交)，或[配置 GitHub](#配置完整交付和-github) 创建待人工合入的 Pull Request（PR）。

[适用场景](#可以用在哪些项目) · [跟着视频做](docs/iteration-walkthrough.zh-CN.md#跟着视频做一轮) · [验证记录](#兼容性与首版状态)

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

适合使用 Git 管理代码、有明确验收规则的软件项目。以开头的报销需求为例，看看团队怎么把业务规则变成可复测的结果。

| 团队想复用的能力 | 在报销项目中怎么用 |
| --- | --- |
| 编排开发任务 | 先改审批接口，再让依赖这个接口的页面使用新状态。任务可以分布在一个或多个 Git 仓库。 |
| 对照版本验收 | 用项目测试检查“重复提交只生成一条待办”，[把结果和对应的提交号一起交给驾驶舱](docs/full-delivery.zh-CN.md#本地核验报告怎样填写)。 |
| 保留人工判断 | 由业务负责人核对待办是否交给原审批人。验收条件或候选提交变化时，要重新确认。 |

### 已经有 AI 编码助手，还需要驾驶舱吗？

偶尔改一个文件，直接使用编码助手就能完成。如果团队每次交付都要核对改动范围、审批记录和测试版本，可以把这些检查配置成可重复执行的流程。已有构建和验收系统可通过[命令或 Python 插件](docs/full-delivery.zh-CN.md#结构化适配器)接入。

如果前端和后端分别发布，[完整流程](docs/full-delivery.zh-CN.md)会逐个核对两个项目的提交号。缺少构建、部署或验收报告时会等待。

网页供本机单人操作。试点时可由一名负责人运行驾驶舱，团队沿用现有的评审和发布流程。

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

离线演示换了一个场景。仓储管理系统（WMS）里的库存数量和实际盘点结果对不上，你来决定如何处理差异，再看这条规则怎样进入方案和测试。演示使用模拟执行器和虚构数据，只需 **Python 3.11 或更高版本**，无需模型账号或业务系统。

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

| 编排机制 | 在项目里怎么用 |
| --- | --- |
| **计划与切片依赖** | 为本轮迭代固定需求、配置、切片计划和各仓库基线。独立切片可并行。有依赖的切片要等前置切片在相关仓库的执行单元全部完成。 |
| **切片 SOP** | 按准备、执行、核验和提交的顺序推进，每次尝试使用隔离的 Git 工作区。可插入人工或工具检查，提交前核对改动范围和验收时的差异指纹。 |
| **人工待拍板** | 方案评审、高风险切片、交付确认都可以通过网页处理。记录答复和证据，支持需要人工答复的适配器恢复原有会话。 |
| **提交级证据** | 核对构建、部署和功能验收报告中的提交号，确认它们对应本轮各仓库的候选版本。缺少证据时等待，验收失败或仍有未解决项时阻塞发布。 |
| **恢复与追溯** | 用 SQLite 保存迭代状态、决策和运行记录。重启后可以继续，失败切片可以在新工作区重试，对外交付请求会先核对已有结果。 |

完整流程会形成待人工合入的测试或发布请求。生产签收需要填写核验证据。详细的门禁、证据格式和适配器协议见[完整交付指南](docs/full-delivery.zh-CN.md)。

## 接入自己的 Git 仓库

先配置这项工作可以使用哪些本地 Git 仓库。仓库范围通常由需求和项目结构决定。完整流程由规划器提供切片计划，计划只能引用已登记的仓库。同一个仓库配置可以复用，新的需求或切片计划按迭代提供。

### 按交付流程选择配置

- **基础验收（schema 1）**。你已有切片计划，本轮在一个 Git 仓库里执行和验收改动。

- **完整交付（schema 2）**。需要需求澄清、方案评审、依赖调度和交付验收。要根据需求生成方案和任务，可接入模型规划器。已有方案和计划时，可用默认文件规划器导入。

### 什么是单仓库和多仓库

**Git 仓库**是一套独立管理的代码及其提交历史。一轮需求只改一个 Git 仓库，就是单仓库交付。要改两个或更多独立的 Git 仓库，就是多仓库交付。前端和后端放在同一个 Git 仓库里时，仍然算一个。完整流程支持两种组织方式。

### 从基础验收开始

第一次接入可以先用默认的本地交付。以下命令在驾驶舱项目根目录执行。

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. 在 `project-setup/delivery.json` 中设置目标仓库路径 `repo` 和已有基线分支 `base`。相对路径以配置文件所在目录为准，Windows 路径可在 JSON 中使用正斜杠。
2. 配置编码助手和测试命令。默认模板使用 Codex 命令。可在初始化命令末尾加 `--agent qwen` 等[编码助手选项](docs/adapters.zh-CN.md#选择-ai-编码助手)，也可[接入模型或智能体 API](docs/agents.zh-CN.md)。将 `verifier.command` 改为项目实际测试命令，`{python}` 表示启动驾驶舱的同一个 Python 解释器。 [GitHub Copilot CLI 接入示例](docs/adapters.zh-CN.md#接入-github-copilot-cli)
3. 在 `requirement.md` 写需求，在 `plan.json` 填切片任务、允许修改的文件或目录，以及前置依赖 `needs`。重叠的改动范围需要有明确的依赖顺序。
4. 启动迭代，到网页审批计划和验收通过的候选版本，然后核对本地交付记录。

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "我的第一个迭代" --ui
~~~

第一次接入时，先安装并登录所选工具，在[临时 Git 项目里试跑](docs/adapters.zh-CN.md#用一条报销规则验证接入)。Windows 上通过 npm 安装工具时，请确认 `node.exe` 可用。指定安装路径时，默认命令模板使用 `executor.command`，助手预设使用 `executor.launcher`。

### 取回本地验收通过的提交

在驾驶舱目录运行 `python -m delivery_orchestrator status 迭代编号`。基础流程查看 `candidate.workspace` 与 `candidate.commit`。完整流程在 `candidates` 下按仓库查看工作区和提交。默认状态目录是 `.delivery`。如果启动时指定了 `--state-dir`，查询和恢复时也在子命令前传入同一路径。

在对应的目标仓库目录打开终端，确认工作区干净，把候选提交取到一个新的评审分支。将下面的路径替换为状态里显示的候选工作区绝对路径。

~~~sh
git fetch "<候选工作区的绝对路径>" HEAD
git switch -c cockpit-review FETCH_HEAD
~~~

可以在该分支查看差异并重跑项目测试。多仓库交付按仓库分别取回对应的候选提交。

### 配置完整交付和 GitHub

- **完整交付**。运行 `python -m delivery_orchestrator init project-setup-full --full`，登记各仓库的本地路径、开发基线、测试分支和发布分支。按指南配置规划、执行和证据适配器，再用配置及需求文件启动。 [完整交付接入步骤](docs/full-delivery.zh-CN.md#接自己的仓库)
- **GitHub PR**。基础流程可将 `publisher.kind` 配为 `github`，`publisher.repository` 配为 `OWNER/REPO`。配置 Git HTTPS 认证并登录 GitHub CLI。框架在候选获批后创建该轮迭代分支和待人工合入的 PR。完整流程使用 `forge` 配置测试和发布目标。 [完整流程中的 GitHub 配置](docs/full-delivery.zh-CN.md#接自己的仓库)
- **接已有工具**。基础流程提供执行、验证和发布接口。完整流程支持命令或 Python 插件交换结构化 JSON，可接入模型规划、CI 报告、功能验收和代码托管。 [基础扩展接口](docs/adapters.zh-CN.md) · [结构化适配器](docs/full-delivery.zh-CN.md#结构化适配器)

网页面向本机单人操作。命令和插件以本机权限运行，请配置可信工具，并通过工具自身的凭据存储或环境变量提供认证信息。

## 兼容性与首版状态

**本地验证**　Windows、Python 3.14 下通过 68 项自动化测试。[跨厂商用例](tests/test_agent_api.py)用本机模拟服务返回千问的任务计划和腾讯 ADP 的文件改动，在临时 Git 项目中执行检查。审批和外部系统响应由测试模拟。可按[接入指南](docs/agents.zh-CN.md#试用前检查)复测。

**跨平台验证**　[查看主分支的 GitHub Actions 记录](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml?query=branch%3Amain)。每次推送都会在 Windows、macOS 和 Ubuntu 上分别安排 Python 3.11、3.14 两组测试。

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
