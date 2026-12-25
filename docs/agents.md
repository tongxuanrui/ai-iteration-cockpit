# Connect your team's agents

[简体中文](agents.zh-CN.md) · [Home](../README.en.md) · [Full delivery](full-delivery.md) · [Team pilot guide](pilot.md)

For example, register a requirement from WorkBuddy to route resubmitted expenses to their original reviewer. Qwen drafts the design and tasks. After review, Tencent's coding CLI edits the project. The cockpit schedules tasks, checks changed paths, runs your tests and records the versions under review.

## Choose an entry point

| Goal | Interface |
| --- | --- |
| Register a requirement and check progress from chat | [Local MCP stdio](mcp.md) or the [WorkBuddy desktop skill](adapters.md#start-from-workbuddy-desktop) |
| Generate a design and task plan | `--full --planner-api PROVIDER` |
| Work in a local checkout | `--agent` with [a coding CLI](adapters.md#choose-a-coding-agent) |
| Edit selected text files via an API | `--agent-api PROVIDER` and an explicit file list |
| Connect other software | See the webhook below or use a [structured adapter](full-delivery.md#extend-the-workflow) |

A web chat login, installed CLI and API key are separate access paths. A chat client needs a compatible integration to submit work. The team chooses the editor separately. Presets describe supported protocols. Live access depends on each product, account, model and region.

## Plan with Qwen and code with Tencent

Run the following from the cockpit root with Git and Python 3.11+. For existing projects, change just the relevant `planner` and `executor` settings. Keep your repositories, tests and approvals.

~~~sh
python -m delivery_orchestrator list-agents
python -m delivery_orchestrator init team-full --full --planner-api qwen --agent codebuddy
~~~

1. In `team-full/delivery.json`, register only the Git checkouts and branches you need. Set a real `slice_verifier.command` and connect [build, deployment and acceptance evidence](full-delivery.md#configure-a-delivery).
2. Set `planner.endpoint` to the full Chat Completions URL for your Alibaba Cloud workspace and region, ending in `/compatible-mode/v1/chat/completions`. Set `planner.model` to an enabled model ID. Supply `DASHSCOPE_API_KEY` in the environment. Only the variable name belongs in `api_key_env`.
3. Install and authenticate `codebuddy`. To use Qwen Code locally, choose `--agent qwen` during initialization.
4. Put the confirmed requirement and acceptance criteria in `team-full/requirement.md`. Include relevant modules and paths. The planner cannot browse your checkout. Check the configuration and start the dashboard.

~~~sh
python -m delivery_orchestrator check-agent codebuddy
python -m delivery_orchestrator check-agent-api --config team-full/delivery.json --role planner
python -m delivery_orchestrator run --config team-full/delivery.json --requirement team-full/requirement.md --title "Route resubmitted expenses" --ui
~~~

Only the third command uses the configured planning service and may incur charges. New API planner templates require review of both design and plan. Check the target projects, file scopes and dependencies. Use `--prepare-only` in place of `--ui` to register without starting work.

## Edit selected files through an app

To use an already published Tencent ADP app, generate a new configuration and set up the projects and planner as above.

~~~sh
python -m delivery_orchestrator init team-api --full --planner-api qwen --agent-api tencent-adp
~~~

Set the app key in `TENCENT_ADP_APP_KEY`. Adjust this fragment of `delivery.json` to name your files.

~~~json
{
  "executor": {
    "kind": "agent-api",
    "provider": "tencent-adp",
    "api_key_env": "TENCENT_ADP_APP_KEY",
    "files": ["rules/routing.json"],
    "timeout_seconds": 180
  }
}
~~~

You can override `executor` for each entry in `repositories`. The API editor shares only the listed files that also fall within the current task's scope. List up to 32 exact paths. Input files combined and output files combined are each limited to 128 KiB. The entire prompt is limited to 256 KiB. Only UTF-8 text is supported. A new file may be created in an existing directory. Deletions, renames, symbolic links, hard links and binary files are unsupported.

The agent must return full file content, for example `{"files":{"rules/routing.json":"{\"owner\":\"original\"}"}}`. The cockpit applies edits in a temporary checkout, then runs the project's checks. API planners and editors cannot approve or publish through this interface.

Use `python -m delivery_orchestrator check-agent-api --config team-api/delivery.json` to check configuration and credential presence. Add `--repository ID` for a repository override. With `--live` the command sends a synthetic probe expecting `{"ready":true}`. This may trigger a workflow or incur charges. Only use trusted test endpoints without other side effects.

## API presets

Use the following names with `--planner-api` and `--agent-api`. Select a model or deployment ID for model endpoints. Published apps and workflows use their own model settings.

| Provider | Preset | Default environment variable |
| --- | --- | --- |
| [Qwen](https://help.aliyun.com/zh/model-studio/compatibility-of-openai-with-dashscope) | `qwen` | `DASHSCOPE_API_KEY` |
| [Alibaba Cloud Model Studio apps](https://help.aliyun.com/zh/model-studio/new-agent-application-api-reference) | `bailian-app` | `DASHSCOPE_API_KEY` |
| [Tencent Hunyuan](https://cloud.tencent.com/document/product/1729/111007) / [TokenHub](https://cloud.tencent.com/document/product/1823/131382) | `hunyuan` / `tokenhub` | `HUNYUAN_API_KEY` / `TOKENHUB_API_KEY` |
| [Tencent ADP](https://cloud.tencent.com/document/product/1759/129202) | `tencent-adp` | `TENCENT_ADP_APP_KEY` |
| [DeepSeek](https://api-docs.deepseek.com/api/create-chat-completion/) / [Kimi](https://www.kimi.com/resources/model-api) | `deepseek` / `moonshot` | `DEEPSEEK_API_KEY` / `MOONSHOT_API_KEY` |
| [Zhipu GLM](https://docs.bigmodel.cn/cn/best-practice/case/ai-search-engine) / [Doubao](https://docs.volcengine.com/docs/ark/chat-api?lang=en) | `zhipu` / `doubao` | `ZHIPU_API_KEY` / `ARK_API_KEY` |
| [SiliconFlow](https://docs.siliconflow.cn/docs/api/chat-completions-post) | `siliconflow` | `SILICONFLOW_API_KEY` |
| OpenAI / [Claude](https://platform.claude.com/docs/en/api/messages/create) / [Gemini](https://ai.google.dev/gemini-api/docs/openai) | `openai` / `anthropic` / `gemini` | `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` |
| [Dify Chat](https://docs.dify.ai/en/api-reference/chat-messages/send-chat-message) / [Dify Workflow](https://docs.dify.ai/en/api-reference/workflow-runs/run-workflow) | `dify` / `dify-workflow` | `DIFY_API_KEY` |
| [Coze workflows](https://docs.coze.cn/developer_guides_workflow_run) | `coze-workflow` | `COZE_API_TOKEN` |
| [Ollama](https://docs.ollama.com/api/openai-compatibility) | `ollama` | Empty for localhost |
| Chat Completions compatible / custom workflow | `openai-compatible` / `webhook` | `AGENT_API_KEY` |

- **Model endpoints** — Use `openai-compatible` for non-streaming Chat Completions. Supply the full `endpoint` and `model`. Use `anthropic` for Claude Messages.
- **Apps** — For Model Studio apps supply the full regional endpoint including the application ID, such as `/api/v1/apps/APP_ID/completion`. Tencent ADP v2 uses a new conversation per call and requires a single completed assistant reply.
- **Workflows** — `dify` supports blocking Chatbot or Chatflow requests without extra required inputs. Use `dify-workflow` or `coze-workflow` for a published synchronous workflow. Name its text input `input` and text output `output`. For Coze supply the workflow run URL from your console and a numeric `workflow_id` as a string. Paused or asynchronous results cannot complete the task.
- **Custom gateways** — `webhook` sends an HTTP POST with `{"input":"task prompt"}`. Return HTTP 200 with `{"status":"completed","output":"agent reply"}`. Serialize the business JSON as the output string. Remote endpoints use Bearer authentication. For custom signatures or multi-turn sessions use a gateway or [commands and plugins](adapters.md#command-adapter).
- **Output contract** — Each prompt specifies the required JSON. Return `{"content":"text"}` for outline and design, `{"plan":{"schema":2,"slices":[...]}}` for planning and `{"files":{"path":"full content"}}` for editing. Omit Markdown fences. Project, dependency and scope checks still apply.

## Before a trial

The planner receives the requirement, answers, design, project IDs and configured file names. The API editor receives the task, requirement, approved design and selected text. Review what can be shared. Start with synthetic data and an isolated project. Review configurations, plugins, remote agents and test commands. Tests can execute generated code. Use a restricted environment without unnecessary credentials. CLI tools have their own permissions. The file list applies only to the API editor.

API calls use direct connections without redirects. Remote endpoints require HTTPS. Plain HTTP is limited to loopback addresses. Keep credentials out of URLs and files. Responses are limited to 2 MiB and timeouts are configurable from 1 to 900 seconds.

To try this without credentials, run the following test with a temporary Git project, loopback model fixtures and simulated approvals. It exercises planning, editing, independent tests and local delivery. Model quality and live service availability require separate evaluation.

~~~sh
python -m unittest discover -s tests -p test_agent_api.py -v
~~~
