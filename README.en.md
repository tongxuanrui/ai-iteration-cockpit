# AI Iteration Cockpit · AI 自动化迭代驾驶舱

**An open-source scaffold for AI-assisted development and delivery.**

Connect a planner, an AI coding agent, and verification tools to turn an iteration requirement into a release candidate ready for acceptance. With GitHub handoff configured, the cockpit can open a pull request for people to review and merge.

[Run the offline demo](#run-the-demo) · [Walk through an iteration](docs/iteration-walkthrough.md) · [Connect your own project](#connect-your-own-repository) · [简体中文](README.md)

[![Compatibility](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## Where to use it

Use it for software projects managed in Git. For example, add input validation to an order API, fix duplicate submissions, or coordinate an API change with the frontend that uses it.

- **You provide the requirement.** Describe the change and its acceptance criteria. Configure the relevant Git checkouts and development tools.
- **The cockpit advances the work.** It steps through clarification, takes a design and task plan from the planner, and schedules work for the coding agent by dependency. It records build, deployment, and acceptance evidence against the candidate commits.
- **You make the delivery decisions.** Use the dashboard to review the design and record manual acceptance checks, then decide whether to merge the pull request on GitHub.

## Run the demo

Use **Python 3.11 or later**. The warehouse management system (WMS) cycle-count demo runs offline with the Python standard library, simulated agents, and fictional data.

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
