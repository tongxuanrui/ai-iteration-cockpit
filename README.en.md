<h1 align="center">AI Iteration Cockpit</h1>

<p align="center"><strong>Run your coding agents with your team’s delivery rules.</strong></p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/pilot.md">Team pilot</a> ·
  <a href="docs/setup.md">Project setup</a> ·
  <a href="README.md">简体中文</a>
</p>

AI Iteration Cockpit is an open-source scaffold for AI-assisted software delivery. Connect your existing Git projects, coding agents and tests. Define task dependencies, file limits and review rules once, then reuse them across iterations.

**Already using WorkBuddy?** Register requirements and check progress in chat with the [desktop skill](docs/adapters.md#start-from-workbuddy-desktop). When an operator starts the cockpit, it schedules your agents, runs your tests and shows reviewers exactly which revision the results cover.

## From requirement to review

> A return arrives before the customer files a request. Staff need to receive it now and link the request later. Scanning twice must produce one receipt.

1. **Review the design.** Start with the [approved requirement](examples/return-intake/requirement.md). Check that linking a request preserves the original receipt time.
2. **Run the tasks in order.** The exercise defines two tasks. The cockpit asks Copilot to update receipt handling first and request matching second. It then runs nine automated tests.
3. **Retest the same revision.** Receive the parcel at 09:15 and scan it again at 09:40. After linking the request, you should still see one receipt showing **09:15**.

The full workflow checks the commit ID for every project. It waits for missing reports and blocks delivery if the versions differ.

[Follow the exercise](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli) · [Download video · 3 min 29 s, Mandarin](https://github.com/tongxuanrui/ai-iteration-cockpit/raw/refs/heads/main/docs/media/return-intake.zh-CN.mp4) · [Chinese subtitles](docs/media/return-intake.zh-CN.srt)

## Tools you can connect

If you already have a task plan, start with one coding agent. Add a planning model when you want it to draft the design and break down the work.

<table>
  <tr><th width="104">Task</th><th>Options</th></tr>
  <tr><td>Intake</td><td>WorkBuddy desktop, local MCP clients</td></tr>
  <tr><td>Planning</td><td>Qwen, Hunyuan, DeepSeek, Kimi, GLM, Doubao, GPT, Claude, Gemini</td></tr>
  <tr><td>Coding</td><td>WorkBuddy Code, Qwen Code, Claude Code, Codex CLI, Gemini CLI, <a href="docs/adapters.md#connect-github-copilot-cli">Copilot example</a></td></tr>
  <tr><td>Services</td><td>Tencent ADP, Bailian apps, Dify, Coze, Ollama, webhooks, <a href="docs/agents.md#api-presets">compatible APIs</a></td></tr>
</table>

[Integration guide and verification coverage](docs/agents.md) for five CLI presets and 19 API options. Bring your own service access. Some integrations have only been tested with simulated responses.

## Quick start

The offline demo needs **Python 3.11+** and no model account. It simulates development and acceptance with fictional inventory data. The system lists 12 items, but you count 11. You decide what happens next.

**Windows** users can [download the source ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main), extract it and double-click `start-demo.cmd`. To start from a terminal with Git, run these commands.

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
python -m delivery_orchestrator demo --full --ui
~~~

Already have the source? Run just the last line in the directory containing the `delivery_orchestrator` folder. Use `python3` if needed on macOS or Linux.

Leave the terminal open and start in **Decisions**. If the browser does not open, visit the local URL printed in the terminal. [Follow the demo step by step](docs/iteration-walkthrough.md#take-the-requirement-through-delivery).

![Offline demo with pending decisions on the left and the revisions under review on the right](docs/images/wms-dashboard.en.png)

## Connect your own repository

- [Pilot a small change](docs/pilot.md). Choose a Git project with tests, limit the files in scope and have a colleague independently reproduce the result.
- [Connect your tools](docs/setup.md). Configure branches, tasks and test commands. By default, you get a local Git commit.
- [Connect your release process](docs/full-delivery.md#configure-a-delivery). Supply build, deployment and acceptance reports from your pipeline. With GitHub enabled, the cockpit can open pull requests for your team to review and merge.

One operator runs the dashboard locally. Keep authenticated approvals, access control, production deployment and rollback in your existing systems. [Review the rollout checklist](docs/pilot.md#before-expanding-the-pilot).

---

[Verification record](docs/setup.md#compatibility-and-preview-status) · [Contributing](CONTRIBUTING.md) · [Issues](https://github.com/tongxuanrui/ai-iteration-cockpit/issues) · [Security](SECURITY.md) · [MIT License](LICENSE)
