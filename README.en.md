# AI Iteration Cockpit · AI 自动化迭代驾驶舱

**Start with an iteration requirement and orchestrate your AI coding agent through implementation, verification, and handoff.**

AI Iteration Cockpit is an open-source scaffold for AI-assisted software delivery. It connects requirement clarification, design review, task planning, coding, and acceptance in a traceable workflow.

Connect a planner, an AI coding agent, and verification tools to schedule work by dependency, record human approvals, and tie build, deployment, and acceptance evidence to the candidate commits. With GitHub configured, it can open pull requests for people to review and merge.

[Use cases](#where-to-use-it) · [Quick start](#run-the-demo) · [Connect your own repository](#connect-your-own-repository) · [Compatibility and validation](#compatibility-and-preview-status) · [AI agent guide](AGENTS.md) · [简体中文](README.md)

[![Compatibility](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## Where to use it

The cockpit works with software projects managed in Git. Follow the [requirement-to-delivery walkthrough](docs/iteration-walkthrough.md) to run a fictional cycle-count iteration end to end.

- **Add a feature or fix a bug.** For example, add input validation to an order API. Give the coding agent an allowed file scope and verify the result with your test command.

- **Coordinate changes that depend on each other.** For example, have the backend expose an API field before the frontend starts using it. Schedule those tasks in one Git repository or across multiple repositories.

- **Review a release with your team.** Approve the design and high-risk changes, then check which commits the build, deployment, and acceptance results refer to.

### What single and multiple repositories mean

A **Git repository** is an independently versioned set of code and its commit history. An iteration that changes one Git repository is a single-repository delivery. An iteration that changes two or more independent Git repositories is a multi-repository delivery. A frontend and backend in the same Git repository still count as one.

**Try it first.** Follow the [offline demo](#run-the-demo) with Python.

**Connect your own project.** Follow the [integration guide](#connect-your-own-repository) to register local repositories and verification commands. Configure GitHub when you need remote pull requests.

## Run the demo

Use **Python 3.11 or later**. The warehouse management system (WMS) cycle-count demo runs offline with the Python standard library, simulated agents, and fictional data.

[Download the source ZIP](https://codeload.github.com/tongxuanrui/ai-iteration-cockpit/zip/refs/heads/main) and open a terminal in the extracted folder containing `delivery_orchestrator/`. With Git installed, you can also clone the repository.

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

Python is all you need for the demo. If you downloaded the ZIP, run the command from the extracted directory. Install Git for working with your own repositories or running the tests.

Keep the terminal running and open the `http://127.0.0.1:PORT/` URL it prints. Add `--no-browser` to skip opening a browser automatically. Press `Ctrl+C` when you finish.

![WMS demo showing the delivery workflow, pending decisions, and repository candidate evidence](docs/images/wms-dashboard.en.png)

1. Open **Decisions** and choose how to handle a cycle-count discrepancy. Review the design and slice plan.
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

- **Full delivery (schema 2).** Use it for design review, dependency-based orchestration, or test and release evidence. It accepts one or more Git repositories.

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

Before the first integration, confirm that your executor can save a file in a disposable Git repository. On Windows, set the first item of `executor.command` to the executable's absolute path if the command name resolves to several installations.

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

| Check | v0.1 preview result |
| --- | --- |
| Cross-platform CI | All six combinations of Windows, macOS, and Ubuntu with Python 3.11 and 3.14 passed. The suite covers local Git, the browser HTTP interface, retries, and restart recovery. [Compatibility run](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/runs/46566361295) |
| Single-repository GitHub integration | GitHub Copilot CLI edited code in a local checkout of a private test repository. The unit test passed, and the orchestrator created a remote PR after candidate approval. |
| Two-repository GitHub integration | GitHub Copilot CLI completed both repositories' tasks in dependency order. After the test PRs were merged, a local API check passed against the actual merge commits. The orchestrator then opened two release PRs for human review and merge. |

The GitHub integration runs used fictional test cases. Real production deployment and sign-off still need verification.

With Git installed, run the same compatibility suite from the repository root.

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

Use [GitHub Issues](https://github.com/tongxuanrui/ai-iteration-cockpit/issues) for bug reports and integration requests. Include the operating system, Python version, reproduction command, and error output when reporting a bug. Run the compatibility suite above when contributing code changes.

## License

This project is available under the [MIT License](LICENSE).
