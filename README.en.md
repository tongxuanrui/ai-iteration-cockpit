# AI Iteration Cockpit · AI 自动化迭代驾驶舱

**Give your coding agents an approved requirement and get back a change your team can test and review.**

This open-source delivery scaffold connects to your Git projects and test tools. It schedules work by dependency, checks which files changed, runs your tests and ties the results to the code under review. Your team decides what to merge.

[Connect a project](#run-your-first-iteration-as-a-team) · [Supported tools](#which-tools-can-we-connect) · [Try it offline](#run-the-demo) · [Watch the walkthrough](#a-return-parcel-arrives-before-the-request) · [简体中文](README.md)

## We already use WorkBuddy. What does the cockpit add?

[WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/Overview) can plan and execute tasks. With the [project skill](docs/adapters.md#start-from-workbuddy-desktop), you can register requirements and check progress in chat. **Configure your delivery rules once in the cockpit and reuse them across iterations, even when you switch coding agents.**

Suppose tests passed yesterday and an agent changed the code again today. Can you merge it? In the full workflow, the cockpit compares commit IDs. **A report for yesterday’s code stops delivery until the current revision has been verified.** [See the regression tests](tests/test_pipeline.py).

## Which tools can we connect?

For example, register a requirement in WorkBuddy. Once an operator starts the iteration, Qwen drafts a plan. After team review, Qwen Code edits the project. The cockpit runs your tests and checks the results. Your team decides what to merge.

| Task | Options and setup guides |
| --- | --- |
| Submit and track work | [WorkBuddy desktop skill](docs/adapters.md#start-from-workbuddy-desktop), [local MCP client](docs/mcp.md) |
| [Draft a plan](docs/agents.md#plan-with-qwen-and-code-with-tencent) | Alibaba Qwen, Tencent Hunyuan, DeepSeek, Kimi, GLM, Doubao, OpenAI GPT, Claude, Gemini |
| [Edit code](docs/adapters.md#choose-a-coding-agent) | Tencent WorkBuddy Code (`codebuddy`), Qwen Code, Claude Code, Codex CLI, Gemini CLI. See also the [GitHub Copilot CLI example](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli). |
| [Use apps and workflows](docs/agents.md#api-presets) | Tencent ADP, Bailian apps, Dify and Coze can return plans or edits to explicitly allowed files through the API contract. |
| [Connect services](docs/agents.md#api-presets) | Ollama, services compatible with OpenAI Chat Completions, webhooks, TokenHub and SiliconFlow. |

The [five CLI presets and 19 API options](docs/agents.md) include generic protocols and workflows. Bring your own access. Live verification varies by provider. A single operator runs the dashboard locally. Your team controls merges and releases.

## Run your first iteration as a team

1. **Pick one change.** A resubmitted expense claim must return to its original reviewer. Submitting it twice must create only one task. Include both conditions in the requirement.
2. **Connect the project and its tests.** [Set the checkout, branch, coding agent and test command](#connect-your-own-repository). Use [basic verification](#start-with-basic-verification) with an existing plan or the [full workflow](docs/full-delivery.md#configure-a-delivery) with a model-backed planner.
3. **Review the result.** Check the test results and confirm the original reviewer received one task. [Fetch and retest the code](#bring-a-locally-verified-commit-back-to-your-project) or [connect GitHub](#configure-full-delivery-or-github) to open a pull request for human review and merge.

[Where it fits](#where-to-use-it) · [Follow the video](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli) · [Verification](#compatibility-and-preview-status)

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

Use it for Git-based software projects with clear acceptance criteria. Here is how the team can verify the expense change from the first iteration.

| Capability | How the expense project uses it |
| --- | --- |
| Task orchestration | Change the approval API first, then update the page that depends on the new status. Tasks can span one or more Git repositories. |
| Commit-specific verification | Have the project tests check that a double submission creates just one task. In the full workflow, [provide the results and the commits tested](docs/full-delivery.md#supply-local-verification-reports). |
| Human review | Ask a business reviewer to confirm the task went to the original approver. Changes to the acceptance criteria or candidate commits require fresh confirmation. |

### When does the cockpit help if you already use a coding agent?

A coding agent may be enough for a one-off edit. When every delivery requires checking the scope, approvals, and tested commits, you can configure those checks once and repeat them across iterations. Connect existing build and acceptance systems through [commands or Python plugins](docs/full-delivery.md#extend-the-workflow).

For separate frontend and backend releases, the [full workflow](docs/full-delivery.md) checks each project’s commit and waits for missing build, deployment or acceptance reports.

The dashboard runs locally for one operator. For a pilot, one person can run the cockpit while the team keeps its existing review and release process.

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

| Mechanism | What you can inspect or control |
| --- | --- |
| **Plan and slice dependencies** | Freeze the requirement, settings, plan, and repository baselines for the iteration. Run independent slices in parallel. A dependent slice waits for all its prerequisites, including the units in other repositories. |
| **Slice procedure** | Prepare an isolated local Git checkout, execute the task, verify it, and commit. Add manual decisions or checks to the procedure. Verify the file scope and recheck the diff before committing. |
| **Human decisions** | Review designs, scope, high-risk slices, and handoffs. The dashboard records answers and evidence. An adapter can pause for an answer and resume the same session. |
| **Version-specific evidence** | Compare build, deployment, and acceptance reports with the candidate commits for each repository. Missing evidence waits and failed or unresolved cases block release. |
| **Recovery and traceability** | Store state, decisions, and events in SQLite. Reopen an iteration after a restart, retry an interrupted slice in a new checkout, and reconcile existing delivery requests before creating new ones. |

The full workflow prepares test and release requests for humans to merge. Production sign-off requires an evidence note. See the [full workflow guide](docs/full-delivery.md) for the review points, version checks, and adapter protocol.

## Connect your own repository

Configure the local Git repositories available to the work. Requirements and project structure usually determine which ones need changes. In the full workflow, the planner supplies the slice plan and can only reference registered repositories. The repository configuration can be reused across iterations with different requirements or plans.

### Choose the delivery workflow

- **Basic verification (schema 1).** You already have a slice plan and want to make and verify changes in one Git repository.

- **Full delivery (schema 2).** Use it for requirement clarification, design review, dependency-based execution, and delivery verification. Connect a model-backed planner to generate a design and task plan from the requirement, or use the default file planner to import a design and plan you already have.

### What single and multiple repositories mean

A **Git repository** is an independently versioned set of code and its commit history. An iteration that changes one Git repository is a single-repository delivery. An iteration that changes two or more independent Git repositories is a multi-repository delivery. A frontend and backend in the same Git repository still count as one. The full workflow supports both layouts.

### Start with basic verification

Use the default local handoff for a first integration. Run these commands from the cockpit repository.

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. In `project-setup/delivery.json`, set `repo` to the local Git repository and `base` to an existing branch. Relative paths are resolved from the configuration file. Windows paths can use forward slashes in JSON.
2. Configure the coding agent and tests. The default template uses a Codex command. Append a [CLI preset](docs/adapters.md#choose-a-coding-agent) such as `--agent qwen` or [choose a model or agent API](docs/agents.md). Enter the actual repository test command in `verifier.command`. The token `{python}` invokes the same Python interpreter as the cockpit. [GitHub Copilot CLI example](docs/adapters.md#connect-github-copilot-cli)
3. Describe the change in `requirement.md`. In `plan.json`, give each slice a task, allowed paths and any `needs` dependencies. Slices with overlapping paths require an explicit dependency path.
4. Start the iteration, approve the frozen plan and verified candidate in the dashboard, and inspect the resulting local handoff.

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "My first iteration" --ui
~~~

Before the first integration, install and authenticate your CLI, then [test it in a disposable Git repository](docs/adapters.md#try-a-small-expense-routing-change). On Windows, npm installations require `node.exe`. To select a specific executable use `executor.command` in the default template or `executor.launcher` in an agent preset.

### Bring a locally verified commit back to your project

Run `python -m delivery_orchestrator status ITERATION_ID` from the cockpit directory. For basic verification, look for `candidate.workspace` and `candidate.commit`. For full delivery, find the checkout path and commit for each repository under `candidates`. The default state directory is `.delivery`. If you started with `--state-dir`, pass the same path before the subcommand when checking or reopening the iteration.

Open a terminal in the corresponding target repository with a clean working tree. Replace the example path below with the absolute candidate checkout path and fetch the commit onto a new review branch.

~~~sh
git fetch "<absolute candidate checkout path>" HEAD
git switch -c cockpit-review FETCH_HEAD
~~~

Review the diff and rerun your project tests on that branch. For multi-repository delivery, fetch the matching candidate for each repository.

### Configure full delivery or GitHub

- **Full delivery** — Run `python -m delivery_orchestrator init project-setup-full --full`. Register each Git checkout and its baseline, test, and release branches. Configure planning, execution, and evidence adapters, then run using the configuration and requirement. [Full workflow setup](docs/full-delivery.md#configure-a-delivery)
- **GitHub handoff** — For basic verification, set `publisher.kind` to `github` and `publisher.repository` to `OWNER/REPO`. Configure Git HTTPS authentication and sign in to GitHub CLI. The approved candidate becomes an iteration branch and a pull request for human review and merge. The full workflow uses its `forge` configuration for separate test and release targets. [Full workflow GitHub configuration](docs/full-delivery.md#configure-a-delivery)
- **Your tools** — Basic executors, verifiers, and publishers implement a small interface. Full workflow adapters can exchange structured JSON through a command or Python plugin to connect planning, CI evidence, acceptance, and code hosting. [Basic adapter contracts](docs/adapters.md) · [Structured adapters](docs/full-delivery.md#extend-the-workflow)

The dashboard is intended for one local operator. Configure trusted commands and plugins because they run with local privileges. Keep credentials in your tool's credential store or environment.

## Compatibility and preview status

**Local verification** · 68 automated tests passed on Windows with Python 3.14. The [cross-provider test](tests/test_agent_api.py) runs checks in a temporary Git project. It simulates Qwen planning, Tencent ADP file edits, human approvals and external systems. [Repeat the test locally](docs/agents.md#before-a-trial).

**Cross-platform checks** · [View GitHub Actions runs on main](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml?query=branch%3Amain). Each push schedules Python 3.11 and 3.14 tests on Windows, macOS, and Ubuntu.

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
