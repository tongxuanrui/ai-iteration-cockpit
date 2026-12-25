# Register requirements and check progress over MCP

[简体中文](mcp.zh-CN.md) · [Choose a coding agent](adapters.md#choose-a-coding-agent)

Use this entry point with a client that can launch a local [MCP stdio server](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports). It uses the Python standard library and opens no network port. A client that only supports remote HTTP cannot connect directly. Choose the coding agent separately.

## Configure once

Prepare Python 3.11+, Git and a configured [basic project](../README.en.md#start-with-basic-verification) or [full workflow](full-delivery.md#configure-a-delivery). Review the target repositories, permitted paths, approvals and test commands. Enter the command and arguments in your client's MCP settings, replacing the example paths with absolute paths on your machine.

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

- The basic workflow reuses the specified plan. Review its scope when requirements change. For the full workflow, remove both `--plan` and its path. The configured planner supplies the tasks.
- If your client cannot find Python, specify the full interpreter path or use `python3` as appropriate. When the client starts in the cockpit project root, the script path can be replaced by the two arguments `"-m", "delivery_orchestrator.mcp_server"`.
- Use a dedicated state directory per trust boundary outside the target source repository. A client with an iteration ID can see its summary in that directory. Registration reads local configuration, prepares Git snapshots, saves the requirement and can load plugins with local privileges. Only use trusted clients and protect the configuration, plans and local state.

## Register and review

> Register “Resubmit an invoice”. Send resubmitted expenses to the original reviewer and prevent duplicate notifications. Give me the iteration ID.

The client calls `register_iteration` with `title` and `requirement` as plain text, up to 150 and 65,536 characters respectively. Each successful call creates a new iteration. Check local state before retrying a timed-out registration.

The coding task has not started yet. From the cockpit root, replace `ITERATION_ID` with the returned ID and run the following command. **Opening the dashboard advances the configured workflow and can invoke models or other services.**

~~~sh
python -m delivery_orchestrator --state-dir "C:/team/cockpit-state" serve ITERATION_ID
~~~

Ask the client to check progress with `iteration_status` and the returned `id`. The summary includes the phase and job counts and omits the requirement, local paths and error details. At `plan_review`, review the plan in the dashboard. A status check never advances the workflow. No approval, merge or release tool is exposed.
