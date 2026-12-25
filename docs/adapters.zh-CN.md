# 扩展接口

编排内核负责切片依赖、源代码快照、变更范围检查、候选版本集成、证据和审批。团队工具通过 [contracts.py](../delivery_orchestrator/contracts.py) 中的三个接口接入。

| 角色 | 接口 | 实现责任 |
| --- | --- | --- |
| 执行器 | `execute(SliceRequest) -> None` | 在本次切片的工作区内完成修改。框架检查变更范围并创建提交。失败时抛出异常。 |
| 验收器 | `verify(Candidate) -> None` | 在候选提交的独立副本里执行真实检查。全部通过才正常返回。人工审批绑定这个提交。 |
| 交付适配器 | `publish(Candidate) -> dict[str, str]` | 对外写入前先按迭代编号和候选版本核对已有结果。成功后返回包含 `kind`、`commit` 和可选 `url` 的回执。 |

## 选择 AI 编码助手

下面的接入方式需要本地命令行工具。已经开通千问、腾讯混元、百炼应用或其他服务的 API，可以直接看[智能体和模型接口](agents.zh-CN.md)。从聊天工具登记需求可用 [MCP 入口](mcp.zh-CN.md)。

如果团队已经在用腾讯 WorkBuddy，可以让 **WorkBuddy Code CLI** 在临时 Git 工作区里改代码。驾驶舱按计划把任务交给它，检查改了哪些文件，调用项目的测试命令，再把通过核验的代码交给人评审。这里调用的是 `codebuddy` 命令。如果只安装了 WorkBuddy 桌面端，可以先用下方技能登记需求。需要腾讯助手来写代码时，请另外确认终端能找到 `codebuddy`。

| 已有工具 | 配置中的 `provider` | 调用方式 |
| --- | --- | --- |
| [腾讯 WorkBuddy Code CLI](https://www.codebuddy.cn/docs/cli/installation) | `codebuddy` | 非交互运行，读取 JSON 结果和文件操作状态 |
| [Claude Code](https://code.claude.com/docs/en/cli-reference) | `claude` | 非交互运行，检查 JSON 中的完成状态 |
| [Codex CLI](https://developers.openai.com/codex/noninteractive) | `codex` | 在可写工作区执行一次任务，检查最后的完成事件 |
| [阿里 Qwen Code](https://qwenlm.github.io/qwen-code-docs/en/users/features/headless/) | `qwen` | 非交互执行，核对工具操作和完成状态 |
| [Google Gemini CLI](https://geminicli.com/docs/cli/headless/) | `gemini` | 非交互执行，核对返回结果 |

Gemini CLI 可能拒绝在未信任的目录中执行。先核实临时工作区的来源和权限，按[目录信任指南](https://geminicli.com/docs/cli/trusted-folders/)仅信任审查过的专用目录。在已核准的目录中试跑可用 `python examples/check_agent.py gemini --work-parent 专用目录`。不要为通过测试而信任整台电脑的临时目录。

### 从 WorkBuddy 桌面端发起迭代

第一次由开发人员按下文配置好项目。把包含 [SKILL.md](../integrations/workbuddy/iteration-cockpit/SKILL.md) 的 `iteration-cockpit` 文件夹打成 ZIP，按照[腾讯的技能说明](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)，在 WorkBuddy 里选择「添加技能」→「上传技能」。选择本机驾驶舱源码目录作为工作目录。该技能需要能在本机执行 Python。请只使用信任的代码、配置和插件。

项目接好后，可以这样交代任务。

> 帮我把 team-setup 里的报销需求登记为“补交发票回到原审批人”。配置和计划用这个目录的 delivery.json 和 plan.json，需求用 requirement.md，进度保存在 ../team-state。先登记，给我迭代编号。

技能用 `run --prepare-only` 保存需求和代码基线，不推进流程。按返回的 `serve` 命令打开本地网页后，驾驶舱才会按配置开始推进。比如，项目要求先审计划，就在网页确认任务范围后再让编码助手动手。以后可以让 WorkBuddy 用原状态目录和迭代编号查进度。`status 编号 --brief` 只返回阶段、状态和任务数量等摘要。登记时会加载配置并准备仓库，外部插件需要事先审查。技能和编码助手可以独立选择。

### 用一条报销规则验证接入

在驾驶舱项目根目录操作，准备 Python 3.11+、Git 和所选 CLI。下面以腾讯工具为例。使用其他工具时，把三条命令末尾的 `codebuddy` 换成对应的选项。

**第一步，检查本机安装。** 只读取版本和帮助信息。看到 `"flags": "present"` 表示找到了所需参数，尚未检查登录状态或调用模型。

~~~sh
python -m delivery_orchestrator check-agent codebuddy
~~~

**第二步，试改一份虚构文件。** 先按工具的说明完成认证。这一步会调用已配置的模型，可能消耗额度。只想生成配置可以跳到第三步。

~~~sh
python examples/check_agent.py codebuddy
~~~

[检查脚本](../examples/check_agent.py)会新建一个临时 Git 项目，让助手修改 `routing.json` 中的两条规则。补交发票后交回原审批人，重复提交忽略。脚本代为批准这个练习的计划和候选版本，检查文件内容、验收提交号和本地交付记录。看到 `"local_delivery": true` 和 `"source_unchanged": true` 才表示通过。临时项目会自动清理，不创建远端 PR。这个练习验证配置文件的改动，真实报销系统仍需自己的业务测试。

**第三步，生成自己项目的配置。** 选择一个新目录，下面的命令生成基础流程模板。

~~~sh
python -m delivery_orchestrator init team-setup --agent codebuddy
~~~

在 `team-setup/delivery.json` 填好项目路径、分支和 `verifier.command`。把已确认的需求放在 `requirement.md`，在 `plan.json` 里填写任务、允许修改的路径和依赖。接着按[基础流程](setup.zh-CN.md#从基础验收开始)启动，记得把命令里的目录名改为 `team-setup`。

要按需求评审方案、跨项目编排和验收，可以改用 `python -m delivery_orchestrator init team-full --full --agent codebuddy`。按[完整交付指南](full-delivery.zh-CN.md#接自己的仓库)填写代码仓库、规划器、`slice_verifier.command` 和各阶段报告来源。**选择编码助手只配置了执行器。** 默认规划器读取文件，需要自动生成技术方案时另接模型规划器。

### 给已有配置换助手

保留原来的测试和交付设置，只替换 `delivery.json` 中的 `executor`。下例是配置片段。

~~~json
{
  "executor": {
    "kind": "agent",
    "provider": "codebuddy",
    "timeout_seconds": 900
  }
}
~~~

完整流程允许不同项目使用不同助手。例如顶层保留 `codebuddy`，在已有的 `repositories.web` 下单独设置 `"executor": {"kind": "agent", "provider": "claude"}`。更换工具后新建迭代。旧迭代继续使用启动时保存的配置，运行失败时不会自动切换供应商。

- **命令位置**　默认从 PATH 查找。Windows 支持常见的 npm 安装目录。特殊安装可在 `executor` 中设置 `"launcher": ["C:/tools/agent.exe"]`，或显式指定 Node 和入口脚本的绝对路径。预设参数会自动追加。`check-agent` 和示例脚本只检查 PATH 上的安装。
- **文件和数据**　助手会收到需求、当前任务、允许改动的路径，以及完整流程中已批准的方案。请先确认所选工具允许处理这些数据。凭据由工具管理，别把密钥写进配置或需求。只运行可信的项目和命令。提交前的路径检查不能隔离工具对本机的访问。
- **权限和失败处理**　腾讯和 Claude 预设只列出读写、检索文件的内置工具，禁用其他 MCP 配置。Codex 使用 `workspace-write`。助手超时、返回错误、没有改动或超范围改动都会阻止该任务交付。如果 Codex 在 Windows 上无法写入，请检查工作区和沙盒权限，先在临时项目试跑。无需授予助手跳过全部权限检查的能力。
- **其他工具**　支持从标准输入读取任务的客户端可用下方的命令适配器。需要中途提问或续接会话时，参考[完整流程的结构化适配器](full-delivery.zh-CN.md#结构化适配器)。

## 命令适配器

把 `kind` 设为 `command`，把可执行程序和参数写成数组。程序通过绝对路径或 PATH 解析。Windows 可指定原生可执行文件，也可显式传入 Python 或 Node 来运行包装脚本。`{python}` 使用当前 Python。非零退出码或超时会让流程停下来。

执行器从标准输入收到 UTF-8 的任务、允许修改的路径和需求上下文。验收器从候选提交的工作区执行，标准输入关闭。配置只接入你信任的命令。

完整流程还会把当前已批准的技术方案正文和摘要值传给命令执行器。Python 执行器插件可读取 `request.approved_design` 和 `request.design_digest`。基础流程中这两个字段均为 `None`。各代码库的执行器都会收到完整方案，请勿在方案里填写密钥，修改范围仍限于当前任务允许的路径。

### 接入 GitHub Copilot CLI

先按 [GitHub Copilot CLI 安装和认证说明](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/install-copilot-cli)在运行驾驶舱的终端完成配置。将以下包装脚本存成 `copilot_executor.py`，再把后面的 `executor` 配置填进 `delivery.json`。脚本和 Copilot 可执行文件使用绝对路径，Windows 下指向实际的 `copilot.exe`。脚本从标准输入接收切片任务，并在切片工作区启动 Copilot。示例开放阅读和文件编辑，项目测试仍由驾驶舱的验收器运行。

~~~python
import subprocess
import sys

sys.stdin.reconfigure(encoding="utf-8")
prompt = sys.stdin.read()
if not prompt.strip():
    raise SystemExit("Missing task from the cockpit")
result = subprocess.run(
    [
        sys.argv[1], "--prompt", prompt,
        "--available-tools=view,apply_patch,edit,str_replace_editor,create",
        "--allow-tool=write", "--deny-tool=shell", "--disable-builtin-mcps",
        "--no-custom-instructions", "--no-auto-update", "--no-ask-user", "--no-color",
    ],
    stdin=subprocess.DEVNULL,
)
raise SystemExit(result.returncode)
~~~

~~~json
{
  "executor": {
    "kind": "command",
    "command": ["{python}", "<absolute path to copilot_executor.py>", "<absolute path to copilot>"],
    "timeout_seconds": 900
  }
}
~~~

## Python 插件

将模块加入 Python 的导入路径。角色配置示例：

~~~json
{
  "kind": "plugin",
  "factory": "my_team_tools:create_verifier",
  "options": {"expected_file": "dist/manifest.json"}
}
~~~

工厂函数接收 `options` 并返回对应角色的实例。完整示例见[英文接口说明](adapters.md#python-plugin)。可以用 `DeliveryError` 返回操作者可读的错误。配置与计划会随迭代持久化，建议在 Python 环境里固定插件版本，通过工具的凭据存储或环境变量提供认证。

## 状态与恢复

迭代编号标识冻结的计划。每次重试使用独立的尝试编号和工作目录。状态和事件在同一 SQLite 事务里写入，每个迭代由一个工作进程执行。进程重启会恢复已完成的步骤和待审批项。可能已经产生外部操作的步骤会等待操作者重试，由适配器根据稳定的迭代编号对账。

基础流程在单个 Git 仓库中运行。使用内置 GitHub 交付时，交付就绪表示找到了唯一匹配的开放或已合入 PR。框架在重试前核对仓库、来源分支、目标分支和候选提交。即使远端已删除交付分支，也会先检查已有 PR。

若 PR 已关闭且未合入，流程会停止。确认仍要继续时，先在 GitHub 重新打开原 PR，再重试。若目标分支或提交已变，先核实并恢复预期内容，或按新基线创建迭代。流程不会自动重开 PR 或合入代码。
