# 如何用 AI 研发员工脚手架交付一轮迭代需求

[English](iteration-walkthrough.md) · [项目首页](../README.md) · [企业试点指南](pilot.zh-CN.md)

先看团队怎么把已有的 AI 工具接进开发和验收流程。前 24 秒介绍可选的分工，随后用 GitHub Copilot CLI 完成一次本地退货练习。想先看操作界面，可以直接跳到[离线演示](#启动离线演示)。接入自己的项目时，请按[项目接入步骤](#换成自己的项目)创建独立配置。

## 视频教程

**[下载企业接入与退货实操视频 · 3 分 29 秒 · 1080p](https://github.com/tongxuanrui/ai-iteration-cockpit/raw/refs/heads/main/docs/media/return-intake.zh-CN.mp4)** · [中文字幕](media/return-intake.zh-CN.srt) · [跟着视频做一轮](#跟着视频做一轮)

下载了项目源码也可以直接打开 `docs/media/return-intake.zh-CN.mp4`。视频用原练习的录屏讲解，省略了等待模型运行的时间。你实际运行时的提交号、端口和方案文字会不同。

| 新版时间 | 你要做什么 | 怎么判断做对了 |
| --- | --- | --- |
| 00:00 | 看 WorkBuddy、编码助手和驾驶舱怎么分工 | 从聊天里登记，负责人启动流程，团队评审结果 |
| 00:09 | [选择团队已有的工具](agents.zh-CN.md) | 规划和编码可以使用不同工具，需分别配置 |
| 00:16 | 核对这次交付的版本 | 昨天的测试报告不能用来确认今天的新代码 |
| 00:24 | 看已确认的需求 | 没填申请能收件，补申请后保留首次收件时间 |
| 00:44 | [创建练习项目](#1-准备代码目录和配置目录)并运行旧版 | 旧版拒收，收件记录为 0 条 |
| 00:51 | [传入配置和需求](#2-提交已确认的需求) | 终端打印迭代编号和本地地址 |
| 01:03 | [检查大纲和技术方案](#3-审核技术方案和任务计划) | 方案保留原收件记录，另存关联关系 |
| 01:34 | 核对练习预设的任务顺序 | 先改收件，再改关联，两项检查通过后得到候选版本 |
| 02:05 | [交给本地测试](#4-看验收证据确认交付) | 确认测试交接后，练习自动创建测试副本 |
| 02:29 | 在新终端运行退货场景 | 重复扫描只有一条记录，首次时间为 09:15，关联申请为 R-101 |
| 02:53 | 在验收卡里填写实际结果 | 「验收与延后项」中 9 项自动测试和 1 项人工核对通过 |
| 03:07 | 核对版本，再完成本地交接和签收 | 测试副本的 `candidate.txt` 和网页「候选版本证据」里的 `app` 提交号完全一致 |
| 03:21 | [取回代码查看差异](setup.zh-CN.md#取回本地验收通过的提交) | 在 `return-desk` 的评审分支复测，`main` 保持不变 |
| 03:23 | [换成自己的项目](#换成自己的项目) | 先在本地复测。接入 GitHub 后可创建待审 PR |

## 跟着视频做一轮

案例是「退货包裹先到了，顾客还没填申请」。我们让系统先登记包裹，顾客补填后再把两条记录对上。收件时间保持原样，重扫包裹和重复提交关联都只记录一次。

这次练习使用虚构数据，**会调用已登录的 GitHub Copilot CLI** 生成方案、任务说明并修改代码。示例预先指定两个文件和先后顺序。驾驶舱负责调度、检查和收集证据。只想看界面，可以先跑[离线盘点演示](#启动离线演示)。

练习只在本机交付。页面中的「测试合入」「发布合入」和「生产签收」用于练习交接。操作会留下本地记录，不会创建 GitHub PR、改动练习项目的 `main` 分支或部署到生产环境。

### 1. 准备代码目录和配置目录

准备 Python 3.11+、Git 和已登录的 GitHub Copilot CLI。在驾驶舱项目根目录（包含 `delivery_orchestrator/`）打开终端。下文每次另开终端也从这里开始。若系统使用 `python3`，将命令开头的 `python` 换成 `python3`。

脚本会在驾驶舱旁边创建 `../return-practice/`。这个目录须为空或尚不存在。重做练习时，请换一个新目录，并同步替换后续命令里的路径。

~~~sh
python -B examples/return-intake/prepare.py ../return-practice
python -B ../return-practice/return-desk/scenario.py --baseline
~~~

第一条命令创建独立的 Git 项目 `return-desk/` 和配置目录 `setup/`。如果提示找不到 Copilot CLI，给第一条命令加 `--copilot "<可执行文件的绝对路径>"`。第二条命令运行旧代码，应看到「旧流程拒收。当前收件记录：0 条。」 [示例代码和准备脚本](../examples/return-intake)

### 2. 提交已确认的需求

打开 `../return-practice/setup/requirement.md`，查看[已确认的业务规则](../examples/return-intake/requirement.md)。启动命令用 `--requirement` 指定这份文件，用 `--config` 指定代码目录、分支和工具配置。

~~~sh
python -B -m delivery_orchestrator --state-dir ../return-practice/state run --config ../return-practice/setup/delivery.json --requirement ../return-practice/setup/requirement.md --title "让退货包裹先收件，再补关联申请" --ui
~~~

打开终端打印的本地地址，记下迭代编号，保持终端运行。若界面是英文，可在右上角切换语言。**每张卡片选好选项后都要点「确认答复」**，再等待下一步。

**中断后继续。** 将 `迭代编号` 替换成刚才记下的编号，运行 `python -B -m delivery_orchestrator --state-dir ../return-practice/state serve 迭代编号`。若执行中的任务被中断，检查失败信息后点「重试此步骤」。

### 3. 审核技术方案和任务计划

1. 到**需求与技术方案**核对大纲和方案。看它如何保留首次收件时间、处理重复操作、拒绝错误关联。符合需求后，在**待拍板**的技术方案卡片选「批准」并确认。
2. 打开**切片编排**。这里把一项有明确改动范围的开发任务叫作「切片」。第一项只改 `receipts.py`，第二项等第一项通过后再改 `matching.py`。核对顺序和范围后，回到**待拍板**，在「确认冻结此切片计划」卡片选「批准」并确认。
3. 等两个任务执行并通过各自的检查。集成完成后，**候选版本证据**里的 `app` 提交号标识这轮待验收的代码。集成前这里显示的是起始版本。

### 4. 看验收证据，确认交付

1. **交给测试。** 依次处理「批准创建测试请求」和「确认测试请求已合入」两张卡片，分别选「批准」并确认。练习会检查两个模块能否编译，再把候选代码和测试脚本复制到本机的 `../return-practice/test-environment/`，在这里运行 9 项自动测试。
2. **自己走一遍退货。** 等到「处理验收用例 · audit-receipt-manually」出现，另开终端运行下方命令。

   ~~~sh
   python -B ../return-practice/test-environment/scenario.py
   ~~~

3. **记录核对结果。** 重扫后应只有一条收件记录，误选其他申请会被拒绝。最后一行应显示首次收件时间仍为 **09:15**，关联的是 **R-101**。核对无误后，选「确认人工验收证据」，把实际结果填入「补充说明或证据」并确认。到**验收与延后项**看 9 项自动测试和 1 项人工核对是否全部通过。
4. **完成本地交接。** 核对 `../return-practice/test-environment/candidate.txt` 与网页上的 `app` 提交号一致。依次批准「批准创建发布请求」和「确认发布请求已合入」。在「确认生产签收并填写证据」卡片选「批准」，写明本次仅核对了本地练习、实际核对的版本和结果，再确认答复。

看到「交付完成」后可按 `Ctrl+C` 关闭服务。想检查代码差异，运行 `python -B -m delivery_orchestrator --state-dir ../return-practice/state status 迭代编号`，找到 `candidates.app.workspace` 和 `candidates.app.commit`。按[取回候选提交](setup.zh-CN.md#取回本地验收通过的提交)在 `../return-practice/return-desk/` 建立评审分支。切换到该分支并核对提交号后，在练习项目目录运行 `git diff main...HEAD` 和 `python -B -m unittest -v`。

## 换成自己的项目

团队已有模型账号？可以直接按[千问拟方案、腾讯助手开发](agents.zh-CN.md#让千问规划腾讯助手开发)生成配置。若已有确认过的方案和任务计划，按以下步骤使用本地文件。两种方式任选一种。

先选一项有明确验收条件的小改动。比如「报销单补材料后恢复审核」，可以像退货例子一样写清旧状态、恢复条件、重复提交和旧功能回归。行业和系统不同，业务规则由你的团队决定。

在驾驶舱根目录生成一套新配置。退货练习的规划脚本、执行器和测试只适用于示例，请为自己的项目单独配置。

~~~sh
python -B -m delivery_orchestrator init project-setup-full --full
~~~

### 1. 指定本轮要改的项目

以下用一个已有单元测试的 Python 项目演示。假设 `my-app/` 和 `project-setup-full/` 同级，项目有本地分支 `main` 和 `staging`。在 `project-setup-full/delivery.json` 里，把 **`repositories` 字段的值**替换成下面的对象，其他字段保留。按你的项目修改路径和分支名，路径相对 `delivery.json` 所在目录解析。

~~~json
{
  "app": {
    "repo": "../my-app",
    "base": "main",
    "test_base": "staging",
    "release_base": "main",
    "forge": { "kind": "local" }
  }
}
~~~

### 2. 提供需求、方案和任务

在 `project-setup-full/requirement.md` 写清现有行为、期望结果和验收条件。默认文件规划器读取你准备的 `outline.md`、`design.md`、`questions.json` 和 `plan.example.json`。没有待确认的问题时，可以保留空问题列表。需要模型生成方案和任务时，另接[规划适配器](full-delivery.zh-CN.md#结构化适配器)。

模板的两个示例任务分别涉及 `data` 和 `app`。只留 `app` 时，计划也要去掉针对 `data` 的任务和对它的依赖。下面是可替换整个 `plan.example.json` 的单任务示例。将任务描述和允许修改的路径改成项目里的实际内容。

~~~json
{
  "schema": 2,
  "slices": [
    {
      "id": "resume-review",
      "task": "报销单补齐材料后恢复审核，重复提交不会重复创建审核任务。",
      "needs": [],
      "targets": [{"repository": "app", "scopes": ["src/reimbursement.py"]}]
    }
  ]
}
~~~

这里的 `repository` 对应 `repositories` 里的 `app`，`needs` 只填还在计划中的前置任务编号。默认模板会在方案批准后代为冻结计划。要像退货练习一样单独审批计划，将 `workflow.delegate` 改为 `[]`。

### 3. 接入编码助手、测试和验收

- **编码助手。** 模板的 `executor` 默认调用 Codex CLI。先确认本机已安装并登录，或按[接入示例](adapters.zh-CN.md#接入-github-copilot-cli)换用自己的工具。
- **切片测试。** 模板的 `slice_verifier.command` 为空，启动前必须填写。假设项目已有可导入的测试模块 `tests.test_reimbursement`，先在目标项目根目录运行 `python -B -m unittest -v tests.test_reimbursement`，确认能找到预期测试。再把 `slice_verifier.command` 设为 `["{python}", "-B", "-m", "unittest", "-v", "tests.test_reimbursement"]`。每个参数单独占一项。`{python}` 指启动驾驶舱的解释器，请确认它装有项目依赖。其他项目请用自己的验证命令。
- **交付验收。** 默认配置会等待 CI 或验收工具把 `build_check.json`、`deploy_check.json` 和 `acceptance.json` 写入 `project-setup-full/evidence/`。这些报告要对应本轮实际检查的候选提交。请先安排好[报告生成和提交号核对](full-delivery.zh-CN.md#本地核验报告怎样填写)，或将 `checks` 换成自己的命令或插件。只配置切片测试，流程仍会停在等待交付报告的阶段。

### 4. 启动自己的迭代

回到驾驶舱项目根目录，保持 `forge.kind=local` 先验证本地流程。

~~~sh
python -B -m delivery_orchestrator run --config project-setup-full/delivery.json --requirement project-setup-full/requirement.md --title "报销单补齐材料后恢复审核" --ui
~~~

### 接 GitHub 和 CI

本地检查跑通后，在各目标仓库的配置中把 `forge` 改为 `{"kind":"github","repository":"OWNER/REPO"}`，并完成 Git HTTPS 和 GitHub CLI 认证。测试和发布使用各自的目标分支。驾驶舱创建测试 PR、观察人工合入、根据证据进行验收，验收通过后再创建发布 PR。由仓库授权人员审核和合入。 [完整交付配置](full-delivery.zh-CN.md#接自己的仓库)

GitHub 合入后仍需提供构建、部署和功能验收报告。报告的 `versions` 用项目名映射实际验证过的候选提交。若部署来源与候选版本对不上，先核查测试部署记录再出具报告。

| 停在什么地方 | 去哪里看 |
| --- | --- |
| 还没开始改代码 | 到**待拍板**查未确认的规则、技术方案或切片计划。 |
| 切片失败 | 查**运行记录**里的失败步骤。若只显示命令退出码，可从 `status` 找到该切片的工作区，在同一目录复跑出错的测试命令，然后按页面重试。 |
| 等待构建、部署或验收 | 确认测试环境或 CI 已产生本轮的报告，并核对**候选版本证据**中的提交号。 |
| 已跑完自动测试，仍未生成发布请求 | 到**验收与延后项**查失败用例和待人工核对项。修复后复测，人工项填写可核对的证据。检查是否还有待批准的发布请求。 |

## 启动离线演示

想先熟悉操作，可以运行内置的仓储管理系统（WMS）库位盘点练习。它使用虚构数据、模拟执行器和模拟验收结果，无需模型账号。已有源代码和 Python 3.11+ 时，在驾驶舱项目根目录只运行最后一行。用 Git 首次下载时运行下面三行。

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
python -m delivery_orchestrator demo --full --ui
~~~

如果你已经配置了 GitHub SSH，也可以用 `git clone git@github.com:tongxuanrui/ai-iteration-cockpit.git`。已经克隆过就直接进入项目目录，需要更新代码时再运行 `git pull`。你也可以把上面的命令交给能在本机运行终端命令的 AI 编码助手，并让它告诉你访问地址。

没装 Git 时可[下载源码 ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main)。完整解压，进入同时包含 `README.md` 和 `delivery_orchestrator` 文件夹的那一层。Windows 上双击 `start-demo.cmd` 即可。macOS 或 Linux 上运行最后一行，按需将 `python` 换成 `python3`。

保持终端运行。浏览器没自动打开时，复制终端实际打印的 `http://127.0.0.1:端口/` 地址打开。页面应显示 **WMS 库位盘点迭代**。如果界面是英文，可用右上角按钮切换中文。

启动遇到问题时，在上述目录运行 `python -m delivery_orchestrator --version`，会显示驾驶舱和 Python 的版本。如果提示 `No module named delivery_orchestrator`，先检查你所在的文件夹。中断后，回到原目录运行 `python -m delivery_orchestrator serve 迭代编号`，把编号换成之前终端里 `Iteration` 后的值。

在启动命令末尾加 `--no-browser` 可关闭自动打开浏览器的行为。去掉 `--full` 可体验基础流程。

## 从需求走到交付完成

每次选好选项后，都要点卡片下方的**确认答复**。要处理的卡片都在**待拍板**。手机上可点「交付流程」展开全部步骤，点提示里的链接直接查看方案或验收结果。

1. **澄清需求。** 在「发现盘点差异时，怎么处理？」卡片选**提交仓库主管审批**，再确认答复。
2. **批准技术方案。** 到**需求与技术方案**查看主管审批规则，再回待拍板，在技术方案卡片选**批准**并提交。
3. **逐项检查切片。** **切片编排**里可以看到拆出来的小任务和依赖。回待拍板，对四张「确认这个切片的实现和检查结果」卡片逐一选**批准**并提交。卡片会分批出现，直到四个切片都完成。
4. **确认模拟测试合入。** 在「确认测试请求已合入」卡片选**批准**并提交。之后打开**候选版本证据**，查看这轮准备交付的提交号，以及构建、部署和功能验收状态。
5. **核对验收结果。** 防重复提交的自动检查已通过。剩下的一张卡请你核对差异处理和审计记录的要求。看过方案后，选**确认人工验收证据**，填写「演示中已核对主管审批和审计记录要求」，再提交。
6. **确认模拟发布合入。** 在「确认发布请求已合入」选**批准**并提交。
7. **完成模拟签收。** 在「确认生产签收并填写证据」选**批准**，填写「演示中已核对本次代码版本和验收通过记录」，再提交。页面上方显示**交付完成**后，可以回到终端按 `Ctrl+C` 退出。整个练习都在本机模拟，没有发布代码。

**可选练习 · 验收失败后怎么重试**

另开一轮 `python -m delivery_orchestrator demo --full --ui --fail-first`。第 5 步会出现两张卡。在标有「失败」的「防止盘点结果重复提交」卡上选**重新检查**并提交。另一张卡仍按第 5 步确认人工验收。两张都答复后，去「验收与延后项」看重试结果。

![从盘点需求到候选版本证据的驾驶舱](images/wms-dashboard.zh-CN.png)

<details open>
<summary>需求与技术方案</summary>

可查看并下载需求大纲和技术方案。

方案评审期间，可以导入修订版并查看当前方案版本。

![需求大纲、技术方案与当前方案版本](images/wms-design.zh-CN.png)

</details>

<details open>
<summary>跨仓库切片编排</summary>

服务端和操作台的独立任务可以并行。有依赖的切片要等前置任务完成。

卡片显示所属 Git 仓库和允许改动的路径，执行后可查看已完成步骤及提交号。

![两个仓库的四个切片按两层依赖展示](images/wms-slices.zh-CN.png)

</details>

接下来可以[跟着视频做一轮退货练习](#跟着视频做一轮)，或[接入自己的项目](#换成自己的项目)。
