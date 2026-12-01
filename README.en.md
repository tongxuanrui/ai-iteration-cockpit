# AI Iteration Cockpit · AI 自动化迭代驾驶舱

[简体中文](README.md) · [Run the demo](#run-the-demo) · [Use the scaffold](#connect-your-own-repository) · [Adapter contracts](docs/adapters.md) · [AI agent guide](AGENTS.md)

[![Compatibility](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)

**A software delivery orchestration scaffold and local dashboard for AI-assisted development.** Coordinate single- or multi-repository Git changes from requirements and design review through dependency-based execution, human approvals, commit-linked verification, and release handoff.

Use the scaffold to add these workflow controls to your own repositories. The demo follows a fictional warehouse management system (WMS) cycle-count feature across a warehouse service and an operator console.

## Run the demo

[Download the source ZIP](https://github.com/tongxuanrui/ai-iteration-cockpit/archive/refs/heads/main.zip) and extract it, or clone the repository.

~~~sh
git clone https://github.com/tongxuanrui/ai-iteration-cockpit.git
cd ai-iteration-cockpit
~~~

Open a terminal in the repository root with Python 3.11 or later and run the full WMS demo.

~~~sh
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

On macOS or Linux, use `python3` if that is how Python is installed. The demo uses the Python standard library, simulated agents, and fictional data. It runs locally without model credentials, remote repositories, or a frontend build. If the browser does not open automatically, use the `127.0.0.1` URL printed in the terminal.

1. Open **Decisions** and choose how to handle a cycle-count discrepancy. Review the resulting design and plan.
2. Watch independent slices run for the service and the console. Use the decision cards to make the required reviews and simulated test merge confirmations.
3. Retry the deliberately failed acceptance check. Record evidence for the manual case, then follow the release decisions through production sign-off.

For a shorter walkthrough, run `python -m delivery_orchestrator demo --ui --fail-first`. It covers plan approval, slice execution, candidate verification, and approval before handoff.

The terminal shows the iteration ID. To reopen it, run `python -m delivery_orchestrator serve ITERATION_ID` with the same state directory.

## How the full workflow works

~~~mermaid
flowchart LR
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

Choose **single-repository mode (schema 1)** when you already have a slice plan and want to verify one candidate. Choose **multi-repository mode (schema 2)** for design review, cross-repository dependencies, and test and release approvals. Use the default local handoff for the first integration. Run the commands from the cockpit repository.

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. In `project-setup/delivery.json`, set `repo` to the local Git repository and `base` to an existing branch. Relative paths are resolved from the configuration file. Windows paths can use forward slashes in JSON.
2. Configure the executor and verifier commands. The scaffold includes a Codex CLI example for an installed and authenticated CLI. Enter the actual repository test command in `verifier.command`. The token `{python}` invokes the same Python interpreter as the cockpit.
3. Describe the change in `requirement.md`. In `plan.json`, give each slice a task, allowed paths and any `needs` dependencies. Slices with overlapping paths require an explicit dependency path.
4. Start the iteration, approve the frozen plan and verified candidate in the dashboard, and inspect the resulting local handoff.

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "My first iteration" --ui
~~~

The local publisher records the approved candidate. Run `python -m delivery_orchestrator status ITERATION_ID` to find its checkout path. State is stored in `.delivery` by default. To keep it elsewhere, put `--state-dir PATH` before the subcommand and reuse it when reopening the iteration.

### Configure multiple repositories or GitHub

- **Multiple repositories** — Run `python -m delivery_orchestrator init project-setup-full --full`. Register each Git checkout and its baseline, test, and release branches. Configure planning, execution, and evidence adapters, then run using the configuration and requirement. [Full workflow setup](docs/full-delivery.md)
- **GitHub handoff** — For a single repository, set `publisher.kind` to `github` and `publisher.repository` to `OWNER/REPO`. Configure Git HTTPS authentication and sign in to GitHub CLI. The approved candidate becomes an iteration branch and a pull request for human review and merge. The full workflow uses its `forge` configuration for separate test and release targets. [Full workflow GitHub configuration](docs/full-delivery.md#configure-a-delivery)
- **Your tools** — Basic executors, verifiers, and publishers implement a small interface. Full workflow adapters can exchange structured JSON through a command or Python plugin to connect planning, CI evidence, acceptance, and code hosting. [Basic adapter contracts](docs/adapters.md) · [Structured adapters](docs/full-delivery.md#extend-the-workflow)

The dashboard is intended for one local operator. Configure trusted commands and plugins because they run with local privileges. Keep credentials in your tool's credential store or environment.

## Compatibility and preview status

GitHub Actions has run all six combinations of Windows, macOS, and Ubuntu with Python 3.11 and 3.14. The suite covers scaffold generation, the local HTTP interface, real local Git repositories, failure recovery, restart, and simulated GitHub responses. [First compatibility run](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/runs/46561757650)

To run the test suite locally with Git installed, run this command from the repository root.

~~~sh
python -m unittest discover -s tests -v
~~~

The v0.1 preview includes the runnable demo, reusable workflows, and documented adapter interfaces. End-to-end verification with a live agent creating a remote GitHub pull request is pending.

## Reference

| Area | Files |
| --- | --- |
| AI coding agents | [Project context, commands and configuration map](AGENTS.md) |
| CLI and orchestration | [Command entry point](delivery_orchestrator/__main__.py) · [Single-repository engine](delivery_orchestrator/engine.py) · [Full workflow](delivery_orchestrator/pipeline.py) |
| Dashboard and state | [Web UI](delivery_orchestrator/ui/) · [Local server](delivery_orchestrator/server.py) · [SQLite store](delivery_orchestrator/store.py) |
| Input formats | [Configuration schema](spec/config.schema.json) · [Single-repository plan](spec/plan.schema.json) · [Multi-repository plan](spec/full-plan.schema.json) |

## License

This project is available under the [MIT License](LICENSE).
