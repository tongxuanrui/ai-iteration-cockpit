# 接入团队已有的智能体

[English](agents.md) · [项目首页](../README.md) · [完整交付](full-delivery.zh-CN.md) · [企业试点指南](pilot.zh-CN.md)

一份需求可以交给不同的工具分工。比如，业务同事在 WorkBuddy 里登记“补交发票后回到原审批人”。千问先提出方案和修改计划。团队确认以后，再由腾讯编码助手在指定项目里改代码。驾驶舱负责安排顺序、核对改动范围、运行团队已有的测试，并保留交付记录。

## 从哪里开始

| 想做什么 | 需要的工具 | 接入方式 |
| --- | --- | --- |
| 在聊天里发起一轮迭代、查看进度 | 能启动本机 MCP 服务的智能体，或 WorkBuddy 桌面端 | [MCP 配置](mcp.zh-CN.md) · [WorkBuddy 技能](adapters.zh-CN.md#从-workbuddy-桌面端发起迭代) |
| 按已确认的需求起草方案、拆分任务 | 提供 API 的模型、已发布的智能体或工作流 | 完整流程使用 `--planner-api` |
| 在本机浏览项目、修改代码 | 腾讯 WorkBuddy Code CLI、Qwen Code、Claude Code、Codex CLI、Gemini CLI | [选择一个命令行助手](adapters.zh-CN.md#选择-ai-编码助手)，使用 `--agent` |
| 只把指定的几个文件交给远程工具修改 | 能返回约定 JSON 的 API | 使用 `--agent-api`，逐个列出允许发送的文件 |
| 接入其他内部系统 | HTTP 接口、命令行或 Python 接口 | 参阅下文的通用接口或[结构化适配器](full-delivery.zh-CN.md#结构化适配器) |

**先分清账号和接口。** 网页聊天账号、桌面客户端、编码 CLI 和云端 API 的开通方式可能不同。支持本机 MCP 的客户端可以提交需求，但是否能写代码取决于团队配置的执行工具。只提供网页聊天且没有可用接口的产品无法直接连接。接入选项表示实现了对应协议，不代表已用每个厂商的生产账号验证。

## 让千问规划，腾讯助手开发

在驾驶舱根目录用 Python 3.11+ 和 Git 操作。下方以新配置目录为例。已有配置请按需修改 `planner` 和 `executor`，保留自己的仓库、审批和测试设置。

~~~sh
python -m delivery_orchestrator list-agents
python -m delivery_orchestrator init team-full --full --planner-api qwen --agent codebuddy
~~~

1. 打开 `team-full/delivery.json`。在 `repositories` 里填写要改的 Git 项目路径和分支。只涉及一个项目就只保留一个条目。用团队实际的验证命令填写 `slice_verifier.command`。完整流程还需接入[构建、部署和验收报告](full-delivery.zh-CN.md#接自己的仓库)。
2. 从百炼控制台复制当前地域和业务空间的**完整请求地址**到 `planner.endpoint`，路径以 `/compatible-mode/v1/chat/completions` 结尾。在 `planner.model` 填已开通的模型 ID。在启动驾驶舱的环境中设置 `DASHSCOPE_API_KEY`。配置里的 `api_key_env` 只填环境变量名。
3. 安装并登录 `codebuddy`。要改用阿里的本机编码助手，把初始化命令中的 `--agent codebuddy` 换成 `--agent qwen`。规划和编码也可以用同一家服务。
4. 把已经确认的需求及验收标准写入 `team-full/requirement.md`。写清要改的项目、模块和已知路径，规划器不会自行浏览 Git 项目。按下面的命令检查配置并启动。

~~~sh
python -m delivery_orchestrator check-agent codebuddy
python -m delivery_orchestrator check-agent-api --config team-full/delivery.json --role planner
python -m delivery_orchestrator run --config team-full/delivery.json --requirement team-full/requirement.md --title "补交发票回到原审批人" --ui
~~~

前两条命令只检查命令行参数或本机配置和凭据是否存在。第三条会启动网页、调用配置的规划服务，可能消耗额度。新生成的 API 规划模板会分别等待方案和计划审批。检查项目、改动范围和依赖顺序后再批准。想只登记，先把最后的 `--ui` 换成 `--prepare-only`。

## 用已发布的智能体改指定文件

假设团队已经在腾讯 ADP 发布了能按要求返回 JSON 的应用。也可以在生成模板时使用以下组合。

~~~sh
python -m delivery_orchestrator init team-api --full --planner-api qwen --agent-api tencent-adp
~~~

按上一节配置项目和规划器。腾讯 ADP 通过 `TENCENT_ADP_APP_KEY` 读取应用密钥。下面是 `delivery.json` 中的执行器片段，请把路径换成项目实际文件。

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

顶层执行器可供多个项目共用。若项目使用不同的工具或允许发送不同文件，在 `repositories` 的对应条目中配置独立的 `executor`。API 执行器只读取同时列在 `files` 和当次任务范围内的文件。不要填目录或通配符。即使模型提出了更大范围，未列出的文件也不会由此接口读取或写入。

- 最多登记 32 个文件。单次输入文件合计和输出文件合计各限 128 KiB，完整请求提示词限 256 KiB。只支持 UTF-8 文本。可以在已有目录中创建列明的新文件。不处理删除、重命名、符号链接、硬链接或二进制文件。
- 模型返回完整文件内容。比如 `{"files":{"rules/routing.json":"{\"owner\":\"original\"}"}}`。驾驶舱在本轮 Git 副本中应用改动，再运行团队配置的测试。模型无权通过这个接口直接批准或发布。
- 检查执行器用 `python -m delivery_orchestrator check-agent-api --config team-api/delivery.json`。如使用项目级配置，追加 `--repository 项目标识`。追加 `--live` 会向配置的地址发一条不含项目代码的连通性测试，期望回复 `{"ready":true}`，可能计费或触发工作流。只对可信、无额外副作用的测试服务使用。

## 可选 API

运行 `python -m delivery_orchestrator list-agents` 查看完整预设。使用 `--planner-api` 或 `--agent-api` 时，填写表中对应的名称。模型类接口要填实际 `model` 或部署 ID。应用和工作流使用已发布的配置，无需填写模型名。

| 平台或接口 | 配置名 | 默认环境变量 |
| --- | --- | --- |
| [千问 Qwen](https://help.aliyun.com/zh/model-studio/compatibility-of-openai-with-dashscope) | `qwen` | `DASHSCOPE_API_KEY` |
| [阿里百炼应用](https://help.aliyun.com/zh/model-studio/new-agent-application-api-reference) | `bailian-app` | `DASHSCOPE_API_KEY` |
| [腾讯混元](https://cloud.tencent.com/document/product/1729/111007) / [TokenHub](https://cloud.tencent.com/document/product/1823/131382) | `hunyuan` / `tokenhub` | `HUNYUAN_API_KEY` / `TOKENHUB_API_KEY` |
| [腾讯 ADP](https://cloud.tencent.com/document/product/1759/129202) | `tencent-adp` | `TENCENT_ADP_APP_KEY` |
| [DeepSeek](https://api-docs.deepseek.com/api/create-chat-completion/) / [Kimi](https://www.kimi.com/resources/model-api) | `deepseek` / `moonshot` | `DEEPSEEK_API_KEY` / `MOONSHOT_API_KEY` |
| [智谱 GLM](https://docs.bigmodel.cn/cn/best-practice/case/ai-search-engine) / [豆包](https://docs.volcengine.com/docs/ark/chat-api?lang=en) | `zhipu` / `doubao` | `ZHIPU_API_KEY` / `ARK_API_KEY` |
| [硅基流动](https://docs.siliconflow.cn/docs/api/chat-completions-post) | `siliconflow` | `SILICONFLOW_API_KEY` |
| OpenAI / [Claude](https://platform.claude.com/docs/en/api/messages/create) / [Gemini](https://ai.google.dev/gemini-api/docs/openai) | `openai` / `anthropic` / `gemini` | `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` |
| [Dify Chat](https://docs.dify.ai/en/api-reference/chat-messages/send-chat-message) / [Dify Workflow](https://docs.dify.ai/en/api-reference/workflow-runs/run-workflow) | `dify` / `dify-workflow` | `DIFY_API_KEY` |
| [扣子工作流](https://docs.coze.cn/developer_guides_workflow_run) | `coze-workflow` | `COZE_API_TOKEN` |
| [Ollama](https://docs.ollama.com/api/openai-compatibility) | `ollama` | 本机默认留空 |
| 兼容 Chat Completions 的服务 / 自建工作流 | `openai-compatible` / `webhook` | `AGENT_API_KEY` |

### 连接自有服务

- **兼容接口**　选择 `openai-compatible`，填写含路径的完整 `endpoint` 和 `model`。服务需支持非流式 Chat Completions。直接使用 Claude Messages 协议时选 `anthropic`。
- **百炼应用与腾讯 ADP**　百炼应用需填写相应地域的应用调用地址，含应用 ID，路径类似 `/api/v1/apps/APP_ID/completion`。腾讯 ADP 使用 v2 对话接口，只接受完整结束的单份助手回复。每次调用开启独立会话。
- **Dify 和扣子**　`dify` 使用阻塞式对话，支持无需额外输入的 Chatbot 或 Chatflow。`dify-workflow` 和 `coze-workflow` 需要已发布的同步工作流，把入口文本字段命名为 `input`，出口文本字段命名为 `output`。扣子还需填写控制台提供的完整工作流执行地址以及字符串形式的 `workflow_id`。暂停、等待人工输入或异步任务不能当作完成结果。
- **通用 Webhook**　用 `webhook` 连接自己的智能体网关。接收 HTTP POST 的 JSON 请求 `{"input":"任务提示词"}`，成功时返回 HTTP 200 和 `{"status":"completed","output":"模型回复文本"}`。如果要返回业务 JSON，把它序列化成 `output` 字符串。外部服务使用 Bearer 认证。需要专有签名、多轮会话或异步回调时，使用自建网关或[命令和插件](adapters.zh-CN.md#命令适配器)。
- **回复约定**　每次提示词都会带上本阶段需要的格式。需求梳理和方案返回 `{"content":"正文"}`，任务规划返回 `{"plan":{"schema":2,"slices":[...]}}`，文件执行返回 `{"files":{"路径":"完整内容"}}`。不要加 Markdown 代码块。返回内容还要通过内置的依赖和路径检查。

## 试用前检查

API 规划器会收到需求、答复、方案、项目标识及配置的文件名。执行器会收到任务、需求、已批准方案和选定的文本。请确认这些内容可以交给对应服务。首次接入使用虚构数据和隔离的 Git 项目。配置、插件、远程智能体和测试命令都应经过审查。验证命令可能运行生成的代码，请在隔离、权限受限的环境执行，避免暴露本机凭据。文件清单只约束 API 文件执行器，命令行工具有各自的权限机制。

API 客户端直连指定地址，不跟随重定向。外网使用 HTTPS，本机回环可用 HTTP。凭据不放进 URL。单次响应上限 2 MiB，超时配置 1 至 900 秒。不要在公开仓库里提交密钥或生产资料。

想先看流程，不需要付费账号。以下测试使用临时 Git 项目和本机模拟服务，复现千问规划、腾讯 ADP 改文件、测试核对、模拟审批及本地交付。它可以检查接口行为，无法证明真实模型的编码质量。

~~~sh
python -m unittest discover -s tests -p test_agent_api.py -v
~~~
