# AI 自动化迭代驾驶舱 · AI Iteration Cockpit

[English](README.en.md) · [启动演示](#先跑一遍演示) · [接入自己的仓库](#接入自己的-git-仓库) · [扩展接口](docs/adapters.zh-CN.md) · [AI 代理指南](AGENTS.md)

[![兼容性测试](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)

**面向 AI 辅助研发的软件交付编排脚手架，提供本地可视化驾驶舱。** 支持单仓库和多仓库 Git 项目，将需求澄清、方案评审、依赖调度、人工审批、提交级验收和发布交接串成一条流程。

通过脚手架接入自己的代码仓库，可以按团队环境替换执行器、测试工具和代码托管适配器。可以先体验虚构的 **WMS 库位盘点**演示，查看仓储服务和仓储操作台如何协同交付。

## 先跑一遍演示

从 GitHub [下载源码 ZIP](https://github.com/tongxuanrui/ai-iteration-cockpit/archive/refs/heads/main.zip) 后解压，也可以用 Git 克隆。

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
~~~

用 Python 3.11 或以上版本，在仓库根目录打开终端，运行完整的 WMS 演示。

~~~sh
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

如果系统使用 `python3` 启动 Python，把命令开头的 `python` 换成 `python3`。演示用 Python 标准库、模拟执行器和虚构数据，无需模型账号、远程仓库或前端构建。如果网页没有自动打开，复制终端里的 `127.0.0.1` 地址到浏览器。

1. 在**待拍板**选择盘点差异的处理方式，然后评审生成的技术方案和切片计划。
2. 查看服务端和操作台的独立切片并行执行，按页面提示完成评审和模拟测试合入。
3. 重试演示中故意失败的验收用例，给人工用例填写证据，再完成发布确认和生产签收。

想先看一条更短的链路，可以运行 `python -m delivery_orchestrator demo --ui --fail-first`，体验计划审批、切片执行、候选版本验收和交付前审批。

终端会显示迭代编号。要继续同一轮迭代，在同一个状态目录下运行 `python -m delivery_orchestrator serve 迭代编号`。

## 完整流程如何推进

~~~mermaid
flowchart LR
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
2. 配置执行器和验收命令。脚手架带有 Codex CLI 接入示例，使用时需先安装并登录。将 `verifier.command` 改为项目实际测试命令，`{python}` 表示启动驾驶舱的同一个 Python 解释器。
3. 在 `requirement.md` 写需求，在 `plan.json` 填切片任务、允许修改的文件或目录，以及前置依赖 `needs`。重叠的改动范围需要有明确的依赖顺序。
4. 启动迭代，到网页审批计划和验收通过的候选版本，然后核对本地交付记录。

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "我的第一个迭代" --ui
~~~

默认交付适配器会记录批准后的候选提交。用 `python -m delivery_orchestrator status 迭代编号` 查看候选工作区。状态默认保存在 `.delivery`。如需指定其他位置，在子命令前加 `--state-dir 路径`，恢复时使用同一路径。

### 配置多仓库和 GitHub

- **多仓库交付**。运行 `python -m delivery_orchestrator init project-setup-full --full`，登记各仓库的本地路径、开发基线、测试分支和发布分支。按指南配置规划、执行和证据适配器，再用配置及需求文件启动。 [多仓库接入步骤](docs/full-delivery.zh-CN.md)
- **GitHub PR**。单仓库模式可将 `publisher.kind` 配为 `github`，`publisher.repository` 配为 `OWNER/REPO`。配置 Git HTTPS 认证并登录 GitHub CLI。框架在候选获批后创建该轮迭代分支和待人工合入的 PR。多仓库模式使用 `forge` 配置测试和发布目标。 [完整流程中的 GitHub 配置](docs/full-delivery.zh-CN.md#接自己的仓库)
- **接已有工具**。基础流程提供执行、验证和发布接口。完整流程支持命令或 Python 插件交换结构化 JSON，可接入模型规划、CI 报告、功能验收和代码托管。 [基础扩展接口](docs/adapters.zh-CN.md) · [结构化适配器](docs/full-delivery.zh-CN.md#结构化适配器)

网页面向本机单人操作。命令和插件以本机权限运行，请配置可信工具，并通过工具自身的凭据存储或环境变量提供认证信息。

## 兼容性与首版状态

GitHub Actions 已通过 Windows、macOS、Ubuntu 与 Python 3.11、3.14 的全部 6 组测试。测试涵盖脚手架、本地网页接口、真实本地 Git 仓库、失败后重试、重启恢复和模拟 GitHub 响应。 [首轮兼容性测试结果](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/runs/46561757650)

安装 Git 后，可在仓库根目录运行同一套测试。

~~~sh
python -m unittest discover -s tests -v
~~~

v0.1 预览版已提供可运行演示、通用交付流程和扩展接口。真实 Agent 创建远端 GitHub PR 的端到端实测仍待完成。

## 代码与规范入口

| 内容 | 入口 |
| --- | --- |
| AI 编码助手 | [项目上下文、可运行命令和配置入口](AGENTS.md) |
| 命令与编排 | [命令入口](delivery_orchestrator/__main__.py) · [单仓库引擎](delivery_orchestrator/engine.py) · [完整流程](delivery_orchestrator/pipeline.py) |
| 驾驶舱与存储 | [网页界面](delivery_orchestrator/ui/) · [本地服务](delivery_orchestrator/server.py) · [SQLite 状态存储](delivery_orchestrator/store.py) |
| 配置与计划 | [配置规范](spec/config.schema.json) · [单仓库切片计划](spec/plan.schema.json) · [多仓库切片计划](spec/full-plan.schema.json) |

## 许可证

本项目采用 [MIT 许可证](LICENSE)。
