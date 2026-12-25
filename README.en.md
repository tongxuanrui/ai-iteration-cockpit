# AI Iteration Cockpit · AI 自动化迭代驾驶舱

**Turn an approved requirement into a Git commit your team can retest. Reviewers can see what changed, which revision passed the checks and which decisions still need a person.**

This open-source scaffold connects your coding agents to your existing Git projects and test tools. The cockpit schedules tasks in dependency order, checks the changed files, runs project tests and records decisions and revisions locally.

By default you review a local commit. With GitHub configured, the cockpit can open a pull request (PR) for your team to review and merge. One operator runs the dashboard locally.

[Team pilot guide](docs/pilot.md) · [Supported tools](#which-tools-can-we-connect) · [Connect a project](#connect-your-own-repository) · [Try it offline](#run-the-demo) · [Watch the walkthrough](#a-return-parcel-arrives-before-the-request) · [简体中文](README.md)

## We already use WorkBuddy. What does the cockpit add?

[WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/Overview) can plan and execute tasks. With the [desktop skill](docs/adapters.md#start-from-workbuddy-desktop), you can register approved requirements and check progress in chat. When an operator starts the local service, the cockpit applies your project's development, review and acceptance rules. **You can keep these rules when you switch agents.**

Suppose a returns page and its API both changed. Tests passed, but the team tested yesterday's API. The full workflow compares the report with the candidate commit for each repository. **The cockpit waits for missing reports and blocks delivery on a version mismatch.** Check what actually ran, repeat verification as needed and retry with accurate results. [See regression tests](tests/test_pipeline.py).

## Which tools can we connect?

Start with one coding agent and a plan your team wrote. For model-assisted planning, you could ask Qwen to draft a design and tasks, review them, then use Tencent's `codebuddy` command to edit the project.

| Task | Options and setup guides |
| --- | --- |
| Submit and track work | [WorkBuddy desktop skill](docs/adapters.md#start-from-workbuddy-desktop), [local MCP client](docs/mcp.md) |
| [Draft a plan](docs/agents.md#plan-with-qwen-and-code-with-tencent) | Alibaba Qwen, Tencent Hunyuan, DeepSeek, Kimi, GLM, Doubao, OpenAI GPT, Claude, Gemini |
| [Edit code](docs/adapters.md#choose-a-coding-agent) | [Tencent WorkBuddy Code CLI](https://www.codebuddy.cn/docs/cli/) (`codebuddy`), Qwen Code, Claude Code, Codex CLI, Gemini CLI. See also the [GitHub Copilot CLI example](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli). |
| [Use apps and workflows](docs/agents.md#api-presets) | Tencent ADP, Bailian apps, Dify and Coze can return plans or edits to explicitly allowed files through the API contract. |
| [Connect services](docs/agents.md#api-presets) | Ollama, services compatible with OpenAI Chat Completions, webhooks, TokenHub and SiliconFlow. |

The [five CLI presets and 19 API options](docs/agents.md) include protocols, apps and workflows. Bring your own access and check data handling and costs. [Verification coverage](#compatibility-and-preview-status) varies. Some integrations have only been tested against simulated services.

## Run your first iteration as a team

| What do you want to verify? | What you need and what to look for |
| --- | --- |
| [Explore the workflow](#run-the-demo) | Python 3.11+ only. Try approvals, a failed check and a retry with simulated data. No model account needed. |
| [Try your coding agent](docs/adapters.md#try-a-small-expense-routing-change) | Add Git and a signed-in agent. Run a real request in a temporary project. Check that tests pass and the original branch stays unchanged. Usage charges may apply. |
| [Repeat the returns exercise](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli) | Use Git and a signed-in Copilot CLI to make the change. The exercise runs nine checks. Verify the first receipt time yourself. |
| [Pilot a real change](docs/pilot.md) | Pick a low-risk change. Supply an existing Git project, allowed paths and a test command. Independently retest the same commit and record hands-on time and rework. |

[![Compatibility tests](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## A return parcel arrives before the request

A customer sends an item back before filing a return request. The old system refuses the parcel. The new requirement is to accept it now and link the request later. **Scanning twice must produce one receipt, and linking the request must preserve the original arrival time.**

**[Watch the walkthrough · 3 min 29 s · Mandarin, 1080p](docs/media/return-intake.zh-CN.mp4)** · [English instructions](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli) · [Chinese subtitles](docs/media/return-intake.zh-CN.srt)

00:00 Team setup · 00:09 Tool options · 00:16 Why verify the revision · 00:24 Copilot exercise · 02:29 Retest

[![Video highlights. Open the team integration and Copilot walkthrough](docs/media/team-delivery-preview.gif)](docs/media/return-intake.zh-CN.mp4)

1. **Review the design.** Start with the [approved requirement](examples/return-intake/requirement.md). Check that the proposed design preserves the original receipt.
2. **Follow the changes.** The exercise specifies two files and their dependency. Copilot updates receipt handling first, then request matching. The cockpit integrates the verified changes into a candidate version.
3. **Check the result.** The exercise runs nine automated checks on a local copy. Repeat the scenario with the fictional parcel. Confirm there is still one receipt and that it still shows **09:15** after linking.

To reproduce this exercise, install Python 3.11+ and Git, sign in to GitHub Copilot CLI, and follow the [return intake guide](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli). All handoffs in the exercise stay local. To try the dashboard without an agent account, run the offline demo below.

## Where to use it

Teams with Git projects, clear acceptance criteria and repeatable review steps can start with one change whose outcome is easy to check.

| Example requirement | What a reviewer can check |
| --- | --- |
| Resume an expense approval after the receipt arrives | Submit twice. The original reviewer gets one task. |
| Remove export access when a subscription expires | Expired accounts lose the export button and direct API access. Active subscribers can still download. |
| Show the order service's new refund status in the support console | Verify the API first, then the screen. If they ship separately, check both tested revisions in the report. |

### When does the cockpit help if you already use a coding agent?

An agent alone may be enough for a one-off edit. When a team repeatedly has to check which steps need review, whether code changed after testing or where to resume interrupted work, the cockpit can repeat those checks across iterations. Connect existing build and acceptance systems through [commands or Python plugins](docs/full-delivery.md#extend-the-workflow).

Local records help reconstruct decisions and results. Keep authenticated approvals, access control and production auditing in your existing systems. [See the pilot checklist](docs/pilot.md#before-expanding-the-pilot).

### What if a tool changes the code after review?

A [full workflow regression test](tests/test_pipeline.py) approves a limit of 200, then has a tool change it to 300.

- **After approval but before verification**, a change requires another review before commit, even if the new code passes its tests. Approval for 200 does not cover 300.
- **During or after verification**, a change to the proposed code stops the task and blocks the commit. Identify what changed the files and retry the task.
- **Changing the acceptance criteria or candidate commits** invalidates the previous manual confirmation, even if the test case ID stays the same.

**Verify these checks locally.** Run the tests below from the cockpit root with Python 3.11+ and Git. They use temporary repositories to check that the cockpit catches edits after approval and stale deployment reports. They require no model account and publish no code.

~~~sh
python -m unittest discover -s tests -p "test_pipeline.py" -v
~~~

## Run the demo

The [offline walkthrough](docs/iteration-walkthrough.md#start-the-offline-demo) uses a separate example. A warehouse count differs from the quantity on file, and you decide how the software should handle the discrepancy. It uses fictional data and simulated execution. All you need is **Python 3.11 or later**.

For a first run, clone the repository and open its directory.

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
~~~

**Windows PowerShell**

~~~powershell
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

**macOS / Linux**

~~~sh
python3 -m delivery_orchestrator demo --full --ui --fail-first
~~~

If you already cloned the repository, open its directory. You can also [download the source ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main) and run the demo from the extracted directory containing `delivery_orchestrator/`. Git is required for real repository workflows and tests.

Keep the terminal running and open the `http://127.0.0.1:PORT/` URL it prints. Add `--no-browser` to skip opening a browser automatically. Press `Ctrl+C` when you finish.

![WMS demo showing the delivery workflow, pending decisions, and repository candidate evidence](docs/images/wms-dashboard.en.png)

1. Open **Decisions** and choose how to handle a cycle-count discrepancy. Approve the design and inspect the plan. Each task, called a slice, has a scope and dependencies. The demo delegates plan approval.
2. Watch independent slices run for the service and console. Follow the decision cards through review and the simulated test merge.
3. With `--fail-first`, one acceptance case fails on its first run. Choose retry on its decision card, record sample evidence for the manual case, and complete the simulated release and production sign-off.

Omit `--full` for the basic workflow. To reopen an iteration, run `python -m delivery_orchestrator serve ITERATION_ID` with the same state directory. The terminal prints the ID when the demo starts. Use `python3` for subsequent commands if that is how you launch Python.

<details open>
<summary>Requirements and technical design</summary>

View and download the requirement outline and technical design.

During design review, import a revised design and check its current version.

![Requirement outline, technical design, and current design version](docs/images/wms-design.en.png)

</details>

<details open>
<summary>Cross-repository slice orchestration</summary>

Independent service and console tasks can run in parallel. Dependent slices wait for their prerequisites.

Each card shows its Git repository and allowed paths. Completed steps and the commit appear as they become available.

![Four slices across two repositories grouped by dependency level](docs/images/wms-slices.en.png)

</details>

## How the full workflow works

The cockpit tracks the approved design, each task’s changes, and the commits under test. A failed check pauses the workflow. You can inspect the reason and retry the affected work.

~~~mermaid
flowchart TB
    A["Clarify requirements and review design"] --> B["Approve and freeze slice plan"]
    B --> C["Execute and verify slices"]
    C --> D["Integrate candidate commits"]
    D --> E["Test merge and verify evidence"]
    E --> F["Release merge and production sign-off"]
~~~

| Delivery question | How the cockpit handles it |
| --- | --- |
| Which tasks can run together? | Each task (slice) has an allowed scope. Independent tasks can run in parallel. Dependent tasks wait for every prerequisite unit across the relevant repositories. |
| Did the changes survive review intact? | Work runs in separate Git checkouts. Before committing, the cockpit checks file scope and compares the changes against the verified diff. |
| When does a person step in? | Review designs, high-risk tasks and handoffs in the dashboard. A [delegation setting](docs/full-delivery.md#configure-a-delivery) controls whether the task plan needs a separate approval. |
| Can these test results support this release? | Compare build, deployment and acceptance reports with the candidate commits for each repository. Failed or unresolved cases block release. |
| How do we resume? | SQLite stores state and decisions. Resume the iteration, retry a failed task in a new checkout and reconcile existing requests before issuing new ones. |

The default handoff is local. With GitHub enabled, your team merges test and release PRs. **Your tools build, deploy and run business tests.** The cockpit checks their reports and records sign-off. Production sign-off requires evidence. [See the report format and delivery guide](docs/full-delivery.md#supply-local-verification-reports).

## Connect your own repository

Configure the local Git repositories available to the work. Requirements and project structure usually determine which ones need changes. In the full workflow, the planner supplies the slice plan and can only reference registered repositories. The repository configuration can be reused across iterations with different requirements or plans.

### Choose the delivery workflow

- **Basic verification (schema 1).** You already have a slice plan and want to make and verify changes in one Git repository.

- **Full delivery (schema 2).** Use it for requirement clarification, design review, dependency-based execution, and delivery verification. Connect a model-backed planner to generate a design and task plan from the requirement, or use the default file planner to import a design and plan you already have.

### What single and multiple repositories mean

A **Git repository** is an independently versioned set of code and its commit history. An iteration that changes one Git repository is a single-repository delivery. An iteration that changes two or more independent Git repositories is a multi-repository delivery. A frontend and backend in the same Git repository still count as one. The full workflow supports both layouts.

### Start with basic verification

Keep local delivery for your first run. From the cockpit repository root, generate the template. `init` creates files only. Replace the example repository path and fill in the empty test command before starting.

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. In `project-setup/delivery.json`, set `repo` to the local Git repository and `base` to an existing local branch. Work starts from its committed revision. Uncommitted edits are excluded. Relative paths are resolved from the configuration file. Windows paths can use forward slashes in JSON.
2. Configure the coding agent and tests. The default template uses a Codex command. Append a [CLI preset](docs/adapters.md#choose-a-coding-agent) such as `--agent qwen` or [choose a model or agent API](docs/agents.md). Enter the actual repository test command in `verifier.command`. The token `{python}` invokes the same Python interpreter as the cockpit. [GitHub Copilot CLI example](docs/adapters.md#connect-github-copilot-cli)
3. Save the approved change and acceptance criteria in `project-setup/requirement.md`. In `project-setup/plan.json`, give each slice a task, allowed paths and any `needs` dependencies. Slices with overlapping paths require an explicit dependency path.
4. Start the iteration below and open the printed local URL. Review the scope and approve the plan. Once checks pass, follow the next section to retest the candidate before deciding whether to approve it.

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "My first iteration" --ui
~~~

Before the first integration, install and authenticate your CLI, then [test it in a disposable Git repository](docs/adapters.md#try-a-small-expense-routing-change). On Windows, npm installations require `node.exe`. To select a specific executable use `executor.command` in the default template or `executor.launcher` in an agent preset.

### Bring a locally verified commit back to your project

Run `python -m delivery_orchestrator status ITERATION_ID` from the cockpit directory. For basic verification, look for `candidate.workspace` and `candidate.commit`. For full delivery, find the checkout path and commit for each repository under `candidates`. The default state directory is `.delivery`. Keep it outside the target repository. If you started with `--state-dir`, pass the same path before the subcommand when checking or reopening the iteration.

In the target repository, run `git status` to check that the working tree is clean. Substitute the absolute checkout path and full commit ID from the same candidate record.

~~~sh
git fetch "<absolute candidate checkout path>" "<full candidate commit ID>"
git rev-parse FETCH_HEAD
~~~

Only continue if both commands succeed and the printed ID matches the verified commit. Choose a new name if the branch already exists.

~~~sh
git switch -c cockpit-review FETCH_HEAD
~~~

Review the diff and rerun your tests on this branch. Repeat for each repository in the delivery.

### Configure full delivery or GitHub

- **Full delivery** — Run `python -m delivery_orchestrator init project-setup-full --full`. Register each Git checkout and its baseline, test, and release branches. Configure planning, execution, and evidence adapters, then run using the configuration and requirement. [Full workflow setup](docs/full-delivery.md#configure-a-delivery)
- **GitHub handoff** — For basic verification, set `publisher.kind` to `github` and `publisher.repository` to `OWNER/REPO`. Configure Git HTTPS authentication and sign in to GitHub CLI. The approved candidate becomes an iteration branch and a pull request for human review and merge. The full workflow uses its `forge` configuration for separate test and release targets. [Full workflow GitHub configuration](docs/full-delivery.md#configure-a-delivery)
- **Your tools** — Basic executors, verifiers, and publishers implement a small interface. Full workflow adapters can exchange structured JSON through a command or Python plugin to connect planning, CI evidence, acceptance, and code hosting. [Basic adapter contracts](docs/adapters.md) · [Structured adapters](docs/full-delivery.md#extend-the-workflow)

The dashboard is intended for one local operator. Configure trusted commands and plugins because they run with local privileges. Keep credentials in your tool's credential store or environment.

## Compatibility and preview status

**Local verification** · 68 automated tests passed on Windows with Python 3.14. The [cross-provider test](tests/test_agent_api.py) runs checks in a temporary Git project. It simulates Qwen planning, Tencent ADP file edits, human approvals and external systems. [Repeat the test locally](docs/agents.md#before-a-trial).

**Cross-platform checks** · [Six checks on `1070405`](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/runs/51759937693) cover Python 3.11 and 3.14 on Windows, macOS and Ubuntu. [Latest results on main](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml?query=branch%3Amain).

| Integration | Earlier v0.1 preview results |
| --- | --- |
| Single-repository GitHub integration | GitHub Copilot CLI edited code in a local checkout of a private test repository. The unit test passed, and the orchestrator created a remote PR after candidate approval. |
| Two-repository GitHub integration | GitHub Copilot CLI completed both repositories' tasks in dependency order. After the test PRs were merged, a local API check passed against the actual merge commits. The orchestrator then opened two release PRs for human review and merge. |

These separate GitHub integration runs used fictional test cases. Real production deployment and sign-off still need verification.

Install Git and run the offline suite from the project root.

~~~sh
python -m unittest discover -s tests -v
~~~

## Reference

| Area | Files |
| --- | --- |
| AI coding agents | [Project context, commands and configuration map](AGENTS.md) |
| CLI and orchestration | [Command entry point](delivery_orchestrator/__main__.py) · [Single-repository engine](delivery_orchestrator/engine.py) · [Full workflow](delivery_orchestrator/pipeline.py) |
| Dashboard and state | [Web UI](delivery_orchestrator/ui/) · [Local server](delivery_orchestrator/server.py) · [SQLite store](delivery_orchestrator/store.py) |
| Input formats | [Configuration schema](spec/config.schema.json) · [Single-repository plan](spec/plan.schema.json) · [Multi-repository plan](spec/full-plan.schema.json) |

## Feedback and contributions

Use [GitHub Issues](https://github.com/tongxuanrui/ai-iteration-cockpit/issues) for ordinary bug reports and integration requests. Include reproduction steps and redacted error output. See the [contribution guide](CONTRIBUTING.md) before submitting changes and [security reporting instructions](SECURITY.md) for sensitive issues.

## License

This project is available under the [MIT License](LICENSE).
