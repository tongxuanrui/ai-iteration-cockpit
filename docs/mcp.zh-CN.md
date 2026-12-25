# 从智能体登记需求、查询迭代

[English](mcp.md) · [配置编码助手](adapters.zh-CN.md#选择-ai-编码助手)

如果你的智能体能启动本机 [MCP stdio 服务](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)，可以在对话中提交已确认的需求、查询进度。这个入口只使用 Python 标准库，不监听网络端口。它与实际写代码的助手可以分别选择。只支持远程 HTTP 连接的产品无法直接使用这个本地入口。

## 开发人员先配一次

准备 Python 3.11+、Git 和已经配置好的[基础项目](setup.zh-CN.md#从基础验收开始)或[完整流程](full-delivery.zh-CN.md#接自己的仓库)。维护者应检查目标仓库、允许修改的范围、审批规则和测试命令。在智能体的本地 MCP 设置中填入启动程序和参数。下面使用常见的 JSON 配置格式，请将路径替换成本机的绝对路径。

~~~json
{
  "mcpServers": {
    "iteration-cockpit": {
      "command": "python",
      "args": [
        "C:/tools/ai-iteration-cockpit/delivery_orchestrator/mcp_server.py",
        "--state-dir", "C:/team/cockpit-state",
        "--config", "C:/team/setup/delivery.json",
        "--plan", "C:/team/setup/plan.json"
      ]
    }
  }
}
~~~

- 基础流程使用指定的任务计划。若需求超出旧计划的改动范围，先让维护者调整计划。完整流程请删除最后一对 `--plan` 参数及其路径，使用项目配置的规划器。
- 若客户端找不到 `python`，把 `command` 换成 Python 解释器的完整路径。macOS 和 Linux 可使用 `python3`。也可在驾驶舱项目根目录将脚本路径替换为两个参数 `"-m", "delivery_orchestrator.mcp_server"`。
- 每个信任范围使用独立的状态目录，放在被改代码项目之外。持有迭代编号的客户端可以查看该目录中的进度摘要。只连接可信客户端。登记会读取配置、准备 Git 副本并保存需求，可能加载具有本机权限的插件。请保护配置、计划和本地状态文件。

## 用一句话发起

> 帮我登记新迭代“补交发票”。需求已经确认，补交发票后由原审批人处理，重复提交不能再发一条通知。把迭代编号告诉我。

智能体使用 `register_iteration`，仅传入 `title` 和 `requirement` 两段文字。标题最多 150 个字符，需求最多 65,536 个字符。每次成功都会新建一轮并返回编号。超时后先核对本机记录，避免重复登记。

此时尚未安排编码。维护者在驾驶舱项目根目录执行下列命令，将 `ITERATION_ID` 替换为返回的编号。**启动网页会按项目配置推进流程，可能调用模型或外部服务。**

~~~sh
python -m delivery_orchestrator --state-dir "C:/team/cockpit-state" serve ITERATION_ID
~~~

以后可以直接说“查一下这轮的进度”。智能体调用 `iteration_status`，仅传入 `id`。它只显示阶段、任务数量等状态，省略需求原文、文件路径和错误详情。遇到 `plan_review` 时请到本机网页审批计划。查询不会推进流程，工具不提供审批、合入或发布操作。
