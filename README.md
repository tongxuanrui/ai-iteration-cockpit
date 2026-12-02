# AI 自动化迭代驾驶舱 · AI Iteration Cockpit

**用现有的 AI 编码助手，把一个或多个 Git 代码仓库中的软件改动推进到可验收的候选版本。**

AI Iteration Cockpit 是一个开源交付编排脚手架，提供本地网页驾驶舱。它按依赖调度 Git 仓库里的任务，保留人工审批，并把构建、部署和功能验收结果关联到候选提交。

[适用场景](#可以用在哪些项目) · [快速开始](#先跑一遍演示) · [接入自己的 Git 仓库](#接入自己的-git-仓库) · [兼容性与验证状态](#兼容性与首版状态) · [AI 代理指南](AGENTS.md) · [English](README.en.md)

[![兼容性测试](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT 许可证](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## 可以用在哪些项目

驾驶舱适用于用 Git 管理代码的软件项目。**Git 仓库**是一套独立管理的代码及其提交历史。单仓库和多仓库按本轮需求要改动的 Git 仓库数量划分。

- **单仓库**指本轮只改一个 Git 仓库。前端和后端在同一个 Git 仓库时，仍是单仓库。
- **多仓库**指同一轮要改两个或更多独立的 Git 仓库，例如前端和后端各有一个 Git 仓库。

**仓储管理系统（WMS）的库位盘点**是内置的虚构业务演示。接入时用自己的业务需求和本地 Git 仓库路径。

| 你遇到的场景 | 可以怎么用 |
| --- | --- |
| 在一个 Git 仓库里加功能或修缺陷 | 例如给订单接口补参数校验。指定允许修改的文件和测试命令，让编码助手执行，验收通过后查看候选提交。 |
| 前端和后端需要一起改 | 例如后端先返回新的接口字段，前端再接入。把两个 Git 仓库放进同一轮迭代，设置任务依赖，分别核对各仓库的候选提交。 |
| 团队发版需要人工确认 | 在驾驶舱里评审方案、确认高风险改动，并核对构建、部署和功能验收证据对应的提交。 |

**下载后先体验**，按[离线演示](#先跑一遍演示)运行。它用内置数据和模拟执行器，只需要 Python。

**已经有自己的项目**，按[接入指南](#接入自己的-git-仓库)生成配置，填入仓库路径、需求、执行器和验收命令。可以先用本地交付，需要创建远端 PR 时再配置 GitHub。

## 先跑一遍演示

准备 **Python 3.11 或更高版本**。仓储管理系统（WMS）库位盘点演示使用 Python 标准库、模拟执行器和虚构数据，可离线运行。

[下载源码 ZIP](https://github.com/tongxuanrui/ai-iteration-cockpit/archive/refs/heads/main.zip) 并解压，在包含 `delivery_orchestrator/` 的目录打开终端。已安装 Git 也可以用以下命令。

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

演示只需要 Python。下载 ZIP 的用户可以直接在解压后的目录运行上面的命令。使用自己的代码仓库或运行测试时需要安装 Git。

保持终端运行，访问它打印的 `http://127.0.0.1:端口/`。不想自动打开浏览器时，在启动命令末尾加 `--no-browser`。完成体验后按 `Ctrl+C` 关闭本地服务。

![WMS 演示中的交付流程、待拍板和各仓库候选版本证据](docs/images/wms-dashboard.zh-CN.png)

1. 在**待拍板**选择盘点差异的处理方式，再评审技术方案和切片计划。
2. 查看服务端和操作台的独立切片并行执行，按页面提示完成评审和模拟测试合入。
3. `--fail-first` 会让一个验收用例首次失败。在该用例的待拍板卡片上选重试，为人工用例填写示例证据，再完成模拟发布确认和生产签收。

想先看基础流程，可以去掉 `--full`。终端会显示迭代编号。用同一个状态目录运行 `python -m delivery_orchestrator serve 迭代编号` 可以恢复该迭代。若系统使用 `python3`，将后续命令开头的 `python` 换成 `python3`。

<details open>
<summary>需求与技术方案</summary>

可查看并下载需求大纲和技术方案。方案评审期间，可以导入修订版并查看当前方案版本。

![需求大纲、技术方案与当前方案版本](docs/images/wms-design.zh-CN.png)

</details>

<details open>
<summary>跨仓库切片编排</summary>

服务端和操作台的独立任务可以并行。有依赖的切片要等前置任务完成。卡片显示所属 Git 仓库和允许改动的路径，执行后可查看已完成步骤及提交号。

![两个仓库的四个切片按两层依赖展示](docs/images/wms-slices.zh-CN.png)

</details>

## 完整流程如何推进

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

已有切片计划、只需验收一个仓库的候选版本时，选**单仓库模式（schema 1）**。需要方案评审、跨仓库依赖和测试发布门禁时，选**多仓库模式（schema 2）**。第一次接入可以先使用默认的本地交付方式。以下命令在驾驶舱项目根目录执行。

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. 在 `project-setup/delivery.json` 中设置目标仓库路径 `repo` 和已有基线分支 `base`。相对路径以配置文件所在目录为准，Windows 路径可在 JSON 中使用正斜杠。
2. 配置执行器和验收命令。脚手架带有 Codex CLI 接入示例，使用时需先安装并登录。将 `verifier.command` 改为项目实际测试命令，`{python}` 表示启动驾驶舱的同一个 Python 解释器。 [GitHub Copilot CLI 接入示例](docs/adapters.zh-CN.md#接入-github-copilot-cli)
3. 在 `requirement.md` 写需求，在 `plan.json` 填切片任务、允许修改的文件或目录，以及前置依赖 `needs`。重叠的改动范围需要有明确的依赖顺序。
4. 启动迭代，到网页审批计划和验收通过的候选版本，然后核对本地交付记录。

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "我的第一个迭代" --ui
~~~

第一次接入时，先在一个临时 Git 仓库确认执行器能实际保存文件。Windows 上如果同名命令指向多个工具版本，可把 `executor.command` 的第一项改成实际可执行文件的绝对路径。

### 取回本地验收通过的提交

在驾驶舱目录运行 `python -m delivery_orchestrator status 迭代编号`。单仓库查看 `candidate.workspace` 与 `candidate.commit`，多仓库查看 `candidates` 下每个仓库的工作区和提交。默认状态目录是 `.delivery`。如果启动时指定了 `--state-dir`，查询和恢复时也在子命令前传入同一路径。

在对应的目标仓库目录打开终端，确认工作区干净，把候选提交取到一个新的评审分支。将下面的路径替换为状态里显示的候选工作区绝对路径。

~~~sh
git fetch "<候选工作区的绝对路径>" HEAD
git switch -c cockpit-review FETCH_HEAD
~~~

可以在该分支查看差异并重跑项目测试。多仓库交付按仓库分别取回对应的候选提交。

### 配置多仓库和 GitHub

- **多仓库交付**。运行 `python -m delivery_orchestrator init project-setup-full --full`，登记各仓库的本地路径、开发基线、测试分支和发布分支。按指南配置规划、执行和证据适配器，再用配置及需求文件启动。 [多仓库接入步骤](docs/full-delivery.zh-CN.md)
- **GitHub PR**。单仓库模式可将 `publisher.kind` 配为 `github`，`publisher.repository` 配为 `OWNER/REPO`。配置 Git HTTPS 认证并登录 GitHub CLI。框架在候选获批后创建该轮迭代分支和待人工合入的 PR。多仓库模式使用 `forge` 配置测试和发布目标。 [完整流程中的 GitHub 配置](docs/full-delivery.zh-CN.md#接自己的仓库)
- **接已有工具**。基础流程提供执行、验证和发布接口。完整流程支持命令或 Python 插件交换结构化 JSON，可接入模型规划、CI 报告、功能验收和代码托管。 [基础扩展接口](docs/adapters.zh-CN.md) · [结构化适配器](docs/full-delivery.zh-CN.md#结构化适配器)

网页面向本机单人操作。命令和插件以本机权限运行，请配置可信工具，并通过工具自身的凭据存储或环境变量提供认证信息。

## 兼容性与首版状态

| 验证项 | v0.1 预览版结果 |
| --- | --- |
| 跨平台 CI | Windows、macOS、Ubuntu 各在 Python 3.11 和 3.14 上通过测试，共 6 组。覆盖本地 Git、网页接口、失败重试和重启恢复。 [兼容性测试结果](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/runs/46566361295) |
| 单仓库 GitHub 联调 | GitHub Copilot CLI 在私有测试仓库的本地副本中修改代码，通过实际单测。候选获批后，框架创建了远端 PR。 |
| 双仓库 GitHub 联调 | GitHub Copilot CLI 按依赖顺序完成两个仓库的任务。测试 PR 合入后，使用实际合入的提交完成本地接口验收，框架随后创建了两个待人工合入的发布 PR。 |

GitHub 联调使用虚构用例。生产部署与生产签收仍待实测。

安装 Git 后，可在仓库根目录运行同一套兼容性测试。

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

使用时遇到问题或有接入需求，欢迎提交 [GitHub Issue](https://github.com/tongxuanrui/ai-iteration-cockpit/issues)。报告问题时，请附上操作系统、Python 版本、复现命令和错误信息。提交代码改动前可运行上面的兼容性测试。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。
