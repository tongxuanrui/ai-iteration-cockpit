# 项目接入与验收

[项目首页](../README.md) · [企业试点指南](pilot.zh-CN.md) · [English](setup.md)

在驾驶舱源码根目录操作。准备 Python 3.11+、Git、已登录的编码助手，以及有提交记录的本地 Git 项目。下文命令在使用 `python3` 的系统上可把 `python` 替换成 `python3`。

[基础配置](#从基础验收开始) · [取回提交](#取回本地验收通过的提交) · [接入 GitHub](#配置完整交付和-github) · [交付流程图](#完整流程如何推进) · [验证记录](#兼容性与首版状态)

## 接入自己的 Git 仓库

先配置这项工作可以使用哪些本地 Git 仓库。仓库范围通常由需求和项目结构决定。完整流程由规划器提供切片计划，计划只能引用已登记的仓库。同一个仓库配置可以复用，新的需求或切片计划按迭代提供。

### 按交付流程选择配置

- **基础验收（schema 1）**。你已有任务计划，本轮在一个 Git 仓库里执行和验收改动。计划中每项有明确改动范围、可以单独检查的任务称为一个「切片」。

- **完整交付（schema 2）**。需要需求澄清、方案评审、依赖调度和交付验收。要根据需求生成方案和任务，可接入模型规划器。已有方案和计划时，可用默认文件规划器导入。

### 什么是单仓库和多仓库

**Git 仓库**是一套独立管理的代码及其提交历史。一轮需求只改一个 Git 仓库，就是单仓库交付。要改两个或更多独立的 Git 仓库，就是多仓库交付。前端和后端放在同一个 Git 仓库里时，仍然算一个。完整流程支持两种组织方式。

### 从基础验收开始

初次接入建议保留本地交付。先在驾驶舱项目根目录生成配置。`init` 只生成模板，里面的仓库路径是示例，测试命令留空，填好后再启动。

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. 在 `project-setup/delivery.json` 中设置目标仓库路径 `repo` 和本地已有的基线分支 `base`。本轮从该分支的提交开始，未提交的修改不会带入。相对路径以配置文件所在目录为准，Windows 路径可在 JSON 中使用正斜杠。
2. 配置编码助手和测试命令。默认模板使用 Codex 命令。可在初始化命令末尾加 `--agent qwen` 等[编码助手选项](adapters.zh-CN.md#选择-ai-编码助手)，也可[接入模型或智能体 API](agents.zh-CN.md)。将 `verifier.command` 改为项目实际测试命令，`{python}` 表示启动驾驶舱的同一个 Python 解释器。 [GitHub Copilot CLI 接入示例](adapters.zh-CN.md#接入-github-copilot-cli)
3. 把已确认的需求与验收标准保存到 `project-setup/requirement.md`。在 `project-setup/plan.json` 填切片任务、允许修改的文件或目录，以及前置依赖 `needs`。重叠的改动范围需要有明确的依赖顺序。
4. 用下方命令启动，打开终端显示的本机地址。先核对范围并批准计划。测试通过后，按下一节取回代码复测，再决定是否批准候选版本。

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "我的第一个迭代" --ui
~~~

第一次接入时，先安装并登录所选工具，在[临时 Git 项目里试跑](adapters.zh-CN.md#用一条报销规则验证接入)。Windows 上通过 npm 安装工具时，请确认 `node.exe` 可用。指定安装路径时，默认命令模板使用 `executor.command`，助手预设使用 `executor.launcher`。

**第一次运行前，先确认测试能检出问题。** 在目标项目里手动跑一次团队现有的测试命令，核对实际执行的用例和数量。命令适配器以退出码判断结果。如果测试工具在没有找到用例时也返回成功，请把这种情况设为失败，再接入驾驶舱。

如果启动时提示缺少本地分支，在对应项目中运行 `git branch --list`，核对 `delivery.json` 中报错的字段。完整流程的 `staging` 是示例名称。请填团队实际使用的本地测试分支，只有远程跟踪分支时需先在本地检出。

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

- **完整交付**。运行 `python -m delivery_orchestrator init project-setup-full --full`，登记各仓库的本地路径、开发基线、测试分支和发布分支。按指南配置规划、执行和证据适配器，再用配置及需求文件启动。 [完整交付接入步骤](full-delivery.zh-CN.md#接自己的仓库)
- **GitHub PR**。基础流程可将 `publisher.kind` 配为 `github`，`publisher.repository` 配为 `OWNER/REPO`。配置 Git HTTPS 认证并登录 GitHub CLI。框架在候选获批后创建该轮迭代分支和待人工合入的 PR。完整流程使用 `forge` 配置测试和发布目标。 [完整流程中的 GitHub 配置](full-delivery.zh-CN.md#接自己的仓库)
- **接已有工具**。基础流程提供执行、验证和发布接口。完整流程支持命令或 Python 插件交换结构化 JSON，可接入模型规划、CI 报告、功能验收和代码托管。 [基础扩展接口](adapters.zh-CN.md) · [结构化适配器](full-delivery.zh-CN.md#结构化适配器)

网页面向本机单人操作。命令和插件以本机权限运行，请配置可信工具，并通过工具自身的凭据存储或环境变量提供认证信息。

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
| 哪些地方需要人决定？ | 在网页查看方案、处理高风险任务和交付确认。是否单独审批任务计划取决于[授权配置](full-delivery.zh-CN.md#接自己的仓库)。 |
| 测试结果能否用于这次发布？ | 逐个项目核对构建、部署和功能验收报告里的提交号。验收失败或仍有未解决项时，流程不会进入发布。 |
| 中途退出怎么办？ | 本地 SQLite 保存状态和决定。可恢复原迭代，在新副本里重试失败任务，对外创建请求前先核对已有结果。 |

默认在本地确认交付。启用 GitHub 后，团队分别合入测试和发布 PR。**构建、部署和业务测试由你接入的工具执行**，驾驶舱核对报告并记录签收。生产签收需要填写证据。[查看报告格式和交付步骤](full-delivery.zh-CN.md#本地核验报告怎样填写)

## 适用场景与验收规则

适合已有 Git 代码、能说清验收条件、需要反复协调开发和测试的团队。先选一个容易判断对错的改动，例如下面三种。

| 项目中的需求 | 交付前怎么判断做对了 |
| --- | --- |
| 费用报销单补交发票后重新送审 | 连点两次提交，原审批人只收到一条待办。 |
| 会员到期后收回导出权限 | 过期账号看不到导出入口，直接调用接口也会被拒绝，有效会员仍能下载。 |
| 订单服务增加退款状态，客服页面同步显示 | 先验证接口，再核对页面。若两个项目分开发布，报告要列出两边实际测试的版本。 |

### 审批后代码又变了，原来的批准还有效吗？

[完整流程的回归测试](../tests/test_pipeline.py)模拟了一次限额调整。评审通过时限额是 200，后续工具却把它改成了 300。

- **审批后、验证开始前改了代码**，即使新版通过测试，提交前也要重新评审。批准过 200，不能直接提交 300。
- **验证工具运行时改了代码，或验证通过后代码又变了**，驾驶舱会停止该任务，阻止提交。查明改动来源后，需要重试该任务。
- **人工验收条件或候选提交变了**，即使用例编号相同，也要重新确认验收结果。

**自己验证一次。** 在驾驶舱项目根目录运行以下测试，需要 Python 3.11+ 和 Git。测试会创建临时 Git 项目，模拟审批后改动代码、部署报告引用旧版本等情况，检查驾驶舱是否拦截。无需模型账号，也不会发布代码。

~~~sh
python -m unittest discover -s tests -p "test_pipeline.py" -v
~~~

## 兼容性与首版状态

[![兼容性测试](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT 许可证](https://img.shields.io/badge/License-MIT-blue.svg)](../LICENSE)

**本地验证**　Windows、Python 3.14 下通过 68 项自动化测试。[跨厂商用例](../tests/test_agent_api.py)用本机模拟服务返回千问的任务计划和腾讯 ADP 的文件改动，在临时 Git 项目中执行检查。审批和外部系统响应由测试模拟。可按[接入指南](agents.zh-CN.md#试用前检查)复测。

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
| AI 编码助手 | [项目上下文、可运行命令和配置入口](../AGENTS.md) |
| 命令与编排 | [命令入口](../delivery_orchestrator/__main__.py) · [单仓库引擎](../delivery_orchestrator/engine.py) · [完整流程](../delivery_orchestrator/pipeline.py) |
| 驾驶舱与存储 | [网页界面](../delivery_orchestrator/ui/) · [本地服务](../delivery_orchestrator/server.py) · [SQLite 状态存储](../delivery_orchestrator/store.py) |
| 配置与计划 | [配置规范](../spec/config.schema.json) · [单仓库切片计划](../spec/plan.schema.json) · [多仓库切片计划](../spec/full-plan.schema.json) |
