# AI Iteration Cockpit · AI 自动化迭代驾驶舱

**Turn an approved requirement into tested code ready for review. Trace the acceptance results back to the exact commits under review.**

AI Iteration Cockpit is an open-source scaffold for AI-assisted software delivery. Connect your Git project, planner, coding agent, and test commands. The cockpit schedules tasks in dependency order. Review the design, task scope, and acceptance results in a local dashboard. Fetch the candidate commit to inspect the diff. Keep the result local by default, or configure GitHub to open a pull request for human review and merge.

[Run offline](#run-the-demo) · [Follow the video](#a-return-parcel-arrives-before-the-request) · [Connect your project](#connect-your-own-repository) · [Verification](#compatibility-and-preview-status) · [简体中文](README.md)

[![Compatibility tests](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## A return parcel arrives before the request

A customer sends an item back before filing a return request. The old system refuses the parcel. The new requirement is to accept it now and link the request later. **Scanning twice must produce one receipt, and linking the request must preserve the original arrival time.**

**[Updated walkthrough · 3 min 29 s · Mandarin, 1080p](https://github.com/tongxuanrui/ai-iteration-cockpit/raw/refs/heads/main/docs/media/return-intake.zh-CN.mp4)** · [Commands and English instructions](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli) · [Chinese subtitles](docs/media/return-intake.zh-CN.srt)

Start the exercise at 00:19, hand off to testing at 01:40, check the parcel at 02:04, and connect your own project at 02:59.

**Earlier overview · 3 min 11 s** · The recording below shows the flow. The exercise reads a local requirement file and specifies the two tasks and their order. Use the updated walkthrough above to follow along.

https://github.com/user-attachments/assets/91e2b1a3-7e58-492d-bb77-4613cd91e817

1. **Review the design.** Start with the [approved requirement](examples/return-intake/requirement.md). Check that the proposed design preserves the original receipt.
2. **Follow the changes.** The exercise specifies two files and their dependency. Copilot updates receipt handling first, then request matching. The cockpit integrates the verified changes into a candidate version.
3. **Check the result.** The exercise runs nine automated checks on a local copy. Repeat the scenario with the fictional parcel. Confirm there is still one receipt and that it still shows **09:15** after linking.

To reproduce this exercise, install Python 3.11+ and Git, sign in to GitHub Copilot CLI, and follow the [return intake guide](docs/iteration-walkthrough.md#return-intake-with-github-copilot-cli). All handoffs in the exercise stay local. To try the dashboard without an agent account, run the offline demo below.

## Where to use it

Use the cockpit with Git projects that have a test command. For example, resume an expense claim after a missing document arrives, or add an order status to both an API and a web app. An iteration can span one or more repositories.

### What if a tool changes the code after review?

A [full workflow regression test](tests/test_pipeline.py) approves a limit of 200, then has a tool change it to 300.

- **After approval but before verification**, a change requires another review before commit, even if the new code passes its tests. Approval for 200 does not cover 300.
- **During or after verification**, a change to the proposed code stops the task and blocks the commit. Identify what changed the files and retry the task.
- **Changing the acceptance criteria or candidate commits** invalidates the previous manual confirmation, even if the test case ID stays the same.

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
2. Configure the executor and verifier commands. The scaffold includes a Codex CLI example for an installed and authenticated CLI. Enter the actual repository test command in `verifier.command`. The token `{python}` invokes the same Python interpreter as the cockpit. [GitHub Copilot CLI example](docs/adapters.md#connect-github-copilot-cli)
3. Describe the change in `requirement.md`. In `plan.json`, give each slice a task, allowed paths and any `needs` dependencies. Slices with overlapping paths require an explicit dependency path.
4. Start the iteration, approve the frozen plan and verified candidate in the dashboard, and inspect the resulting local handoff.

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "My first iteration" --ui
~~~

Before the first integration, confirm that your executor can save a file in a disposable Git repository. On Windows, an npm installation of Codex CLI can use the default `codex` command when `node.exe` is available. To select a specific installation, set the first item of `executor.command` to the executable's absolute path.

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

**Local verification** · [Revision `e4d7554`](https://github.com/tongxuanrui/ai-iteration-cockpit/commit/e4d755434c65398807c7a420cfa47a9a18171ee1) passed **27 tests** on Windows with Python 3.14. The suite uses local Git and simulated GitHub responses. It covers edits after approval, stale acceptance evidence, PR retries, and recovery after a restart.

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
