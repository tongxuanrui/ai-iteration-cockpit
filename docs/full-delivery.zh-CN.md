# 完整交付编排

[English](full-delivery.md) · [多仓库切片计划契约](../spec/full-plan.schema.json) · [企业试点指南](pilot.zh-CN.md)

## 先跑离线示例

~~~powershell
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

示例是一个虚构的 WMS 库位盘点迭代，覆盖仓储服务和仓储操作台两个代码仓库。先决定如何处理盘点差异，再走方案修订、切片 SOP、测试合入、构建与部署核验、发布和生产签收。网页的待拍板里选答案并确认。开启 `--fail-first` 时，有一个自动验收用例需要重试，一个人工用例需要填写核验结果。生产签收也需要填写证据。终端会显示迭代编号，重启时用 `serve 迭代编号` 恢复。

## 接自己的仓库

在驾驶舱项目根目录执行下面的命令。准备 Python 3.11 或更高版本、Git，以及要接入的本地 Git 仓库。目标仓库应已有提交和配置中使用的分支。

~~~powershell
python -m delivery_orchestrator init project-setup-full --full
~~~

使用腾讯编码助手时，在上述命令末尾加 `--agent codebuddy`。也可以选择 `qwen`、`gemini`、`claude` 或 `codex`。顶层 `executor` 是默认助手。需要另一个助手负责某个项目时，在 `repositories` 的对应条目下单独设置 `executor`。[先在临时项目试跑](adapters.zh-CN.md#选择-ai-编码助手)

想让模型生成方案时可同时加 `--planner-api qwen`。这种模板不生成规划文件，改为在 `planner` 中配置模型接口。也可以用 `--agent-api` 接入能按约定回传文件的智能体。[千问规划与腾讯智能体协作示例](agents.zh-CN.md)

`init` 只生成配置模板。默认的 `app`、`data` 是示例项目，测试命令为空。启动前，在 `project-setup-full/` 中按以下步骤配置。

1. 在 `delivery.json` 的 `repositories` 中登记每个本地仓库及其开发基线、测试目标分支和发布目标分支。如果本轮只涉及一个仓库，保留对应的条目，并同步修改计划里的仓库标识。
2. 将 `executor` 配为已安装并通过登录验证的编码助手，将 `slice_verifier.command` 改为项目实际使用的切片测试命令。 [GitHub Copilot CLI 接入示例](adapters.zh-CN.md#接入-github-copilot-cli)
3. 在 `requirement.md` 写需求。使用默认文件规划器时，编辑 `outline.md`、`questions.json`、`design.md` 和 `plan.example.json` 来提供方案与切片计划。模型生成的计划也只能引用已登记的仓库。

**确认计划由谁批准。** 默认文件规划模板中，`workflow.delegate` 为 `["freeze_plan"]`，方案获批后可据此确认任务计划。要求单独评审计划时设为 `[]`。用 `--planner-api` 生成的新模板已设为 `[]`，无需填写 `plan.example.json`。高风险任务仍需人工确认。

配置好后，在同一个终端启动迭代，按本地网页提示评审和验收。

~~~powershell
python -m delivery_orchestrator run --config project-setup-full/delivery.json --requirement project-setup-full/requirement.md --title "我的迭代" --ui
~~~

可按团队习惯调整 `workflow.slice_sop` 和授权代办策略。仓库登记与 SOP 连同需求、初始分支提交固定在本次迭代。

文件规划模板中的 `plan.example.json` 展示了任务计划的格式。切片可以覆盖多个仓库，同一个切片的两个仓库分别产生执行单元。切片之间的 `needs` 等待前置切片的全部单元完成。同仓库的后置切片继承依赖链上的提交。跨仓库代码按各自依赖顺序集成，各仓库独立生成候选提交。

默认 `forge.kind=local` 用于本地核对候选提交并记录人工确认，不会创建远程 PR 或部署应用。GitHub 交付可设为 `{"kind":"github","repository":"OWNER/REPO"}`，需安装并认证 GitHub CLI，配置 Git HTTPS 认证，使用分开的测试和发布目标分支。框架创建 PR 并观察人工合入状态，保留候选提交和实际合入提交。其他代码托管可通过结构化插件接入。多仓库对外操作逐仓持久化，重试按迭代、环境、仓库和候选提交对账。

构建、部署和功能验收默认读取 `evidence` 目录下对应的结构化报告。仓库的 CI 或验收工具可以输出这些文件，字段见下面的表。报告尚未生成时会持续等待，已有报告必须匹配本轮所有候选提交。版本不符时流程会报错。先核对流水线实际构建、部署和测试的版本，再补齐验证并重试。需要直接查询远端时，换成命令或插件适配器。

GitHub 交付会[核对已有 PR](adapters.zh-CN.md#状态与恢复)。确认合入时，再核对仓库、PR 编号、来源分支、目标分支和候选提交。开放的 PR 继续等待，关闭未合入、改投其他分支或缺少有效合入提交号都会阻止流程推进。只有 GitHub 报告已合入并返回合入提交号，流程才会记下该仓库的合入结果。构建与部署工具还应记录实际使用的版本。

### 本地核验报告怎样填写

使用默认的文件适配器时，先让 CI 或验收工具核对本轮候选版本，再写入 `project-setup-full/evidence/`。窗口停在构建、部署或验收阶段且显示等待时，检查相应报告是否已经生成。

在驾驶舱目录运行 `python -m delivery_orchestrator status 迭代编号`，用 `candidates` 核对本轮各仓库的候选提交。下面是 `acceptance.json` 的最小示例。将仓库标识、候选提交和用例结果换成工具实际核验的内容。

~~~json
{
  "status": "passed",
  "versions": {
    "app": "<app 的候选提交>",
    "data": "<data 的候选提交>"
  },
  "cases": [
    {"id": "shared-version", "status": "passed"}
  ]
}
~~~

`build_check.json` 和 `deploy_check.json` 同样需要 `status` 和完整的 `versions`，可省略 `cases`。如果启动时另设了 `--state-dir`，查询状态时使用同一路径。

需要人工验收时，将下面这样的用例放进 `cases`，在网页中核对当前要求并填入实测证据。

~~~json
{"id":"limit-review","status":"manual","definition_version":2,"description":"核对经理审批","criteria":"超过额度时必须由经理确认"}
~~~

重试时，只有各仓库的候选提交和这条用例的全部字段都未变，才会沿用人工确认。改变描述、验收标准或版本后，旧证据保留在历史答复里，当前用例需要重新确认。若标准放在外部文档里，修改标准时请同时更新 `definition_version`。将每次运行都变化的时间戳放在报告顶层的 `evidence` 中，以免重复发起确认。

## 结构化适配器

命令适配器从标准输入读取 JSON，在标准输出返回一个 JSON 对象。Python 插件用 `{"kind":"plugin","factory":"module:factory","options":{}}` 接入，工厂返回具有 `run_stage(request)` 的对象。请求包含阶段、需求、已有技术方案、答复、项目基线、候选提交、已建请求和身份链。标准错误交给接入工具自行管理。

| 阶段 | 应返回的字段 |
| --- | --- |
| `outline` | `content`，可选 `questions`。用问题的编号、标题和选项提交待拍板。 |
| `design` | `content`。可读取 `answers` 与 `prior_design` 完成修订。网页可下载方案，审核阶段可导入新的 UTF-8 Markdown。 |
| `plan` | `plan`，结构见 `plan.example.json`。高风险切片有单独人工门禁。 |
| `build_check`、`deploy_check` | `status` 为 `waiting`、`passed` 或 `failed`，`versions` 为按仓库报告实际核对过的候选提交，`evidence` 记录检查来源。请求里的 `merges` 提供实际合入提交或本地确认回执。 |
| `acceptance` | 同上，并提供 `cases`，其中每项含 `id` 和 `status`。用例状态为 `passed`、`failed` 或 `manual`。失败项即使登记延后也继续阻塞发布，直到新报告通过。人工确认需要填写证据。 |
| `test_request` / `release_request` | 由托管插件实现。返回 `status: "ready"`、`commit`、`reference`，可选 `url`。先按 `idempotency_key` 对账，避免重复创建。 |
| `test_merge` / `release_merge` | 返回相同 `commit` 和 `waiting` 或 `merged`。已合入时可记录 `merge_commit`。 |
| `patrol` | 可选巡检插件返回 `questions`。通过 `workflow.patrol` 配置，等待外部证据期间按间隔发起只读检查。 |

待拍板问题示例：

~~~json
{"id":"language","title":"指南需要支持哪种语言？","options":{"en":"英文","zh":"中文","both":"中英双语"}}
~~~

### 切片 SOP 与执行器

SOP 内的 `prepare → execute → verify → commit` 是交付顺序。可在其中插入 `{ "id": "team-review", "kind": "manual", "title": "核对切片结果" }`，或 `kind: "check"` 并配置结构化 `adapter`。

建议将会改文件的步骤放在核验和人工审批之前。每次审批绑定本次执行的基线和 Git 文件树。审批后、核验开始前发生改动，提交前会再次请求受影响的审批。核验器运行前后的改动内容不一致，或核验通过后内容又变，都会阻止提交。排查原因后重试该切片。升级前已核验但尚未提交的旧切片也可能需要重新执行。

普通命令执行器从标准输入收到任务、改动范围、需求和已批准的技术方案。执行前会核对方案和审批记录。方案修订后，执行器只收到最终获批的版本。请把关键规则也写进测试，以便核对实现结果。

继续当前切片时，执行器能读取本次尝试的答复。选择重新开始切片后，系统会创建新工作区和新会话。上一次的答复仅留在决策记录里，执行器需要重新询问。

需要回传问题、保留执行器会话时，可改用 `{"kind":"structured","driver":{"kind":"command","command":[...]}}`。这个适配器收到 `slice_sop` 请求，含 `workspace`、`scopes`、`task`、`session` 和完整身份链。它可以返回 `status: "waiting"`、`session`、`questions`。答复后框架把同一会话标识和答复交回适配器。完成时返回 `status: "passed"`。切片记录、人工问题和提交都关联到迭代、交付、仓库、切片、SOP、步骤、执行尝试、分支和提交。

### 人工授权与恢复

可选代办动作包括冻结切片计划、创建测试请求、创建发布请求。代办记录指向既有人工批准。高风险计划、测试与发布实际合入、生产签收由人工处理。发布前核对完整验收版本图和延后项。默认单人本地操作，操作者身份记为本机操作人。

打开 `serve 迭代编号` 时服务会持续核对外部状态。只用终端也可运行 `watch 迭代编号`，用 `status` 看卡片，再用 `answer 迭代编号 卡片编号 审批对象指纹 选项 --note "证据"` 答复。用 `pause` 和 `resume` 控制新的工作。已启动的外部调用可能先完成，恢复时沿持久化记录继续。进程中断的本地切片由操作者重试，使用新的尝试和工作区。对外动作适配器要按稳定操作编号对账。

适配器凭据通过工具自身的凭据存储或环境变量提供。本地运行数据含需求、证据、答复和提交副本，应使用与项目匹配的访问权限。
