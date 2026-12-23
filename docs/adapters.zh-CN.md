# 扩展接口

编排内核负责切片依赖、源代码快照、变更范围检查、候选版本集成、证据和审批。团队工具通过 [contracts.py](../delivery_orchestrator/contracts.py) 中的三个接口接入。

| 角色 | 接口 | 实现责任 |
| --- | --- | --- |
| 执行器 | `execute(SliceRequest) -> None` | 在本次切片的工作区内完成修改。框架检查变更范围并创建提交。失败时抛出异常。 |
| 验收器 | `verify(Candidate) -> None` | 在候选提交的独立副本里执行真实检查。全部通过才正常返回。人工审批绑定这个提交。 |
| 交付适配器 | `publish(Candidate) -> dict[str, str]` | 对外写入前先按迭代编号和候选版本核对已有结果。成功后返回包含 `kind`、`commit` 和可选 `url` 的回执。 |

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
