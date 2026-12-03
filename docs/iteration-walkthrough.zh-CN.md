# 如何用 AI 研发员工脚手架交付一轮迭代需求

[English](iteration-walkthrough.md) · [项目首页](../README.md)

AI Iteration Cockpit 从一份迭代需求出发，编排方案、任务、编码、验证和交付。先跟着视频接入一个练习项目，再把配置换成自己的项目。页面下方也提供内置离线演示。

## 视频教程

**退货包裹先到，申请后补**

把一份已经确认的需求交给驾驶舱，跟着录屏看它怎么整理需求大纲、提出技术方案、安排开发，再把测试和人工验收关联到同一个候选提交。项目接入方式放在视频末尾。全长 3 分 18 秒，1080p。

https://github.com/user-attachments/assets/a0996c3d-8d7b-46bf-bb9c-22e39b9f0d33

[在 GitHub 打开视频](https://github.com/tongxuanrui/ai-iteration-cockpit/pull/1) · [跟着视频做一轮](#跟着视频做一轮) · [换成自己的项目](#换成自己的项目)

| 时间 | 内容 |
| --- | --- |
| 00:00 | 从已确认的需求开始 |
| 00:17 | 把需求交给驾驶舱 |
| 00:30 | 查看规划器提取的需求大纲 |
| 00:44 | 审核技术方案 |
| 01:00 | 查看任务依赖 |
| 01:18 | 核对候选提交 |
| 01:32 | 交给测试 |
| 01:48 | 构建、部署与自动验收 |
| 02:05 | 核对实际退货结果 |
| 02:21 | 补人工验收证据 |
| 02:36 | 确认交付并复验 |
| 02:50 | 换成自己的项目 |
| 03:05 | 接 GitHub 和 CI |

## 跟着视频做一轮

案例是「退货包裹先到了，顾客还没填申请」。我们让系统先登记包裹，顾客补填后再把两条记录对上。收件时间保持原样，重扫包裹和重复提交关联都只记录一次。

练习使用虚构的退货数据。GitHub Copilot CLI 负责规划文字和实际代码改动，示例配置约定两个文件的改动范围和依赖。驾驶舱负责安排执行顺序、收集测试结果和等待人工确认。视频走的是本地交付。

### 1. 准备代码目录和配置目录

先装好 Python 3.11 或更新版本、Git 和已登录的 GitHub Copilot CLI。在驾驶舱项目根目录执行下面两条命令。macOS 或 Linux 如果使用 `python3`，把命令开头的 `python` 换成 `python3`。

~~~sh
python examples/return-intake/prepare.py ../return-practice
python ../return-practice/return-desk/scenario.py --baseline
~~~

脚本创建一个独立的 Git 项目 `return-desk/` 和一套 `setup/` 配置，不需要准备测试账号或业务数据。旧版应显示「旧流程拒收。当前收件记录：0 条。」如果系统找不到 Copilot CLI，给第一条命令加 `--copilot "<执行文件绝对路径>"`。 [示例代码和准备脚本](../examples/return-intake)

### 2. 提交已确认的需求

打开 `return-practice/setup/requirement.md`，查看这份已定稿的练习需求。原收件记录怎么处理，已经写在业务规则里。开源版启动时用 `--requirement` 指定这份本地文件。配置文件 `setup/delivery.json` 指向代码目录、分支和研发工具。配置和需求都已准备好，可以直接运行。 [示例需求文档](../examples/return-intake/requirement.md)

~~~sh
python -m delivery_orchestrator --state-dir ../return-practice/state run --config ../return-practice/setup/delivery.json --requirement ../return-practice/setup/requirement.md --title "让退货包裹先收件，再补关联申请" --ui
~~~

启动后，打开终端显示的本地地址，进入驾驶舱查看本轮进度。使用时保持终端运行。

**中断后继续。** 用终端打印的迭代编号和相同的状态目录执行 `python -m delivery_orchestrator --state-dir ../return-practice/state serve 迭代编号` 继续。

### 3. 审核技术方案和任务计划

1. 到**需求与技术方案**查看规划器整理的需求大纲，核对业务规则和验收条件。练习的第一张待拍板是技术方案评审。
2. 核对实现方案能否保留原收件记录，并处理常规收件、重复操作和错误匹配。到**待拍板**批准方案，再查看**切片编排**。
3. 确认「先登记收件、再关联申请」的顺序。第一个任务只修改 `receipts.py`，第二个只修改 `matching.py`。两个任务按依赖完成后，核对**候选版本证据**里的提交号。

### 4. 看验收证据，确认交付

1. 批准创建测试请求，确认本地测试交接。示例会编译代码、把候选版复制到单独的测试目录，并执行 9 项自动测试。真实项目应使用自己的构建和测试环境。
2. 出现人工验收卡后，在另一个终端运行下方命令。核对重复扫描与重复关联都只有一条记录、错误匹配被拒绝、原收件时间仍是 09:15。真实结果填入「确认人工验收证据」。

   ~~~sh
   python ../return-practice/test-environment/scenario.py
   ~~~

3. 核对证据对应本轮的提交号，再批准创建发布请求。完成本地发布交接和签收后，按指南取回候选提交并复跑测试。 [取回候选提交](../README.md#取回本地验收通过的提交)

## 换成自己的项目

先选一项有明确验收条件的小改动。比如「报销单补材料后恢复审核」，可以像退货例子一样写清旧状态、恢复条件、重复提交和旧功能回归。行业和系统不同，业务规则由你的团队决定。

在驾驶舱根目录生成配置模板。配置中的分支名按目标项目填写。

~~~sh
python -m delivery_orchestrator init project-setup-full --full
~~~

| 你要接入什么 | 配置位置 | 如何确认填对了 |
| --- | --- | --- |
| 本轮要改的代码 | `repositories.<项目名>.repo`、`base`、`test_base`、`release_base` | `repo` 指向目标项目的 Git 工作目录，相对路径以 `delivery.json` 为起点。确认起始分支、测试分支、发布分支都存在。同一个 Git 项目里有多个模块时，仍登记为一个仓库。 |
| 需求和验收条件 | `requirement.md` | 发起迭代前，先确认改动前后的行为、范围和验收条件。每轮用 `--requirement` 提交对应的文件。如果规划器发现冲突或遗漏，可在**待拍板**请负责人补充。 |
| 规划与编码 | `planner`、`executor` | 先在终端确认助手能运行。希望从需求生成方案和任务，接模型规划器。已有方案与切片计划时，可以用文件规划器导入。 |
| 切片内的验证 | `slice_verifier.command` | 填项目实际的测试命令，例如 Python 的单元测试，或项目已有的 Maven、npm 测试命令。确保命令从被改代码的工作目录运行。 |
| 交付验收 | `checks.build_check`、`checks.deploy_check`、`checks.acceptance` | 由本地检查脚本或 CI 提供真实结果。每份结果应写明实际检查过的候选提交；人工用例要填核对证据。 |

配置模板含两个占位项目。只改一个项目时，保留需要的项目名，移除未使用的仓库配置。比如配置文件位于 `project-setup-full/`，目标项目在它的同级目录，可以把 `repositories.app` 填成下面这样。

~~~json
{
  "repo": "../my-app",
  "base": "main",
  "test_base": "staging",
  "release_base": "main",
  "forge": { "kind": "local" }
}
~~~

练习用的规划脚本和切片测试只对应退货示例。自己的项目应接入能读取你的需求和代码的规划器，并替换成自己的执行命令、测试命令和验收报告。项目还没有自动测试时，先为本轮改动写出可重复执行的核验命令，再把需要人工观察的部分列入验收。 [执行器接入示例](adapters.zh-CN.md#接入-github-copilot-cli)

第一次可以保留 `forge.kind=local`，让流程到达可验收的候选提交。使用刚刚生成的配置启动真实项目。

~~~sh
python -m delivery_orchestrator run --config project-setup-full/delivery.json --requirement project-setup-full/requirement.md --title "我的第一轮迭代" --ui
~~~

### 接 GitHub 和 CI

本地检查跑通后，在各目标仓库的配置中把 `forge` 改为 `{"kind":"github","repository":"OWNER/REPO"}`，并完成 Git HTTPS 和 GitHub CLI 认证。测试和发布使用各自的目标分支。驾驶舱创建测试 PR、观察人工合入、根据证据进行验收，验收通过后再创建发布 PR。由仓库授权人员审核和合入。 [完整交付配置](full-delivery.zh-CN.md#接自己的仓库)

默认文件验收适配器会从配置目录的 `evidence/` 读取 `build_check.json`、`deploy_check.json` 和 `acceptance.json`。已有 CI 可以生成这些报告，也可以用命令适配器查询。报告的 `versions` 用配置里的项目名映射实际验证过的提交；功能报告还应包括各项用例。部署在测试环境里的代码与候选不一致时，先核对测试部署来源，再重新出具报告。 [报告格式与适配器](full-delivery.zh-CN.md#结构化适配器)

| 停在什么地方 | 去哪里看 |
| --- | --- |
| 还没开始改代码 | 到**待拍板**查未确认的规则、技术方案或切片计划。 |
| 切片失败 | 查**运行记录**里的失败步骤。若只显示命令退出码，可从 `status` 找到该切片的工作区，在同一目录复跑出错的测试命令，然后按页面重试。 |
| 等待构建、部署或验收 | 确认测试环境或 CI 已产生本轮的报告，并核对**候选版本证据**中的提交号。 |
| 已跑完自动测试，仍未生成发布请求 | 到**验收台账**查失败用例和待人工核对项。修复后复测，人工项填写可核对的证据。 |

## 启动离线演示

想先熟悉界面，可以用内置的库位盘点练习。这个演示使用虚构数据和模拟执行器。准备 Git 和 Python 3.11 或更高版本，在本机终端运行下面三行。

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

如果你已经配置了 GitHub SSH，也可以用 `git clone git@github.com:tongxuanrui/ai-iteration-cockpit.git`。已经克隆过就直接进入项目目录，需要更新代码时再运行 `git pull`。你也可以把上面的命令交给能在本机运行终端命令的 AI 编码助手，并让它告诉你访问地址。

使用 macOS 或 Linux 时，按系统需要将 `python` 换成 `python3`。没装 Git 时可 [下载源码 ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main)，在解压后的项目目录运行最后一行。

保持终端运行。浏览器没自动打开时，复制终端实际打印的 `http://127.0.0.1:端口/` 地址打开。页面应显示 **WMS 库位盘点迭代**。如果界面是英文，可用右上角按钮切换中文。

## 从需求走到交付完成

每次选好选项后，都要点卡片下方的**确认答复**。要处理的卡片都在左侧**待拍板**。

1. **澄清需求。** 在「发现盘点差异时，怎么处理？」卡片选**提交仓库主管审批**，再确认答复。
2. **批准技术方案。** 到**需求与技术方案**查看主管审批规则，再回待拍板，在技术方案卡片选**批准**并提交。
3. **逐项检查切片。** **切片编排**里可以看到拆出来的小任务和依赖。回待拍板，对四张「确认这个切片的实现和检查结果」卡片逐一选**批准**并提交。卡片会分批出现，直到四个切片都完成。
4. **确认模拟测试合入。** 在「确认测试请求已合入」卡片选**批准**并提交。之后打开**候选版本证据**，查看这轮准备交付的提交号，以及构建、部署和功能验收状态。
5. **处理两张验收卡。** 在「防止盘点结果重复提交」选**重新检查**并提交。在「核对差异处理结果与审计记录」选**确认人工验收证据**，填写「演示核验：已查看主管审批规则和审计记录要求」，再提交。两张卡都提交后系统才会重跑，往下滚到**验收与延后项**，等待用例显示已通过。
6. **确认模拟发布合入。** 在「确认发布请求已合入」选**批准**并提交。
7. **完成模拟签收。** 在「确认生产签收并填写证据」选**批准**，填写「演示签收：已核对候选提交和验收通过状态」，再提交。页面上方显示**交付完成**后，可以回到终端按 `Ctrl+C` 退出。

![从盘点需求到候选版本证据的驾驶舱](images/wms-dashboard.zh-CN.png)

## 换成你自己的迭代需求

在 `requirement.md` 写清要实现的改动、范围和可验证的验收条件。登记涉及的 Git 仓库，配置编码助手与实际测试命令。一个 Git 仓库也可以使用完整流程。

已有方案和计划时，可以使用默认文件规划器。希望根据需求自动生成大纲、技术方案和任务计划时，通过命令或插件接入模型规划器。编码助手负责按计划改代码，驾驶舱负责调度、记录审批和关联验证证据。启用 GitHub 交付后，驾驶舱可以创建测试或发布 PR，实际合入仍由人决定。 [完整交付接入指南](full-delivery.zh-CN.md#接自己的仓库) · [规划和验收适配器](full-delivery.zh-CN.md#结构化适配器)
