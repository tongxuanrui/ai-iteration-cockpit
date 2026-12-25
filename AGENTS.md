# AGENTS.md

## Project overview

AI Iteration Cockpit is a Python scaffold for AI-assisted software delivery orchestration. It provides a local dashboard for dependency-based execution, human approvals, Git integration, commit-linked verification evidence, and recovery after interruption. The bundled warehouse management system (WMS) cycle-count scenario uses simulated execution and fictional data.

- For a runnable example, start with the offline WMS demo below.
- For integration into an existing project, generate a scaffold in a separate configuration directory and select a workflow mode.
- For a team pilot, see the [review and verification checklist](docs/pilot.md) or [中文试点指南](docs/pilot.zh-CN.md).
- For framework changes, use the source map and run the compatibility suite.

## Run and test

Run these commands from the repository root. Use Python 3.11 or later for the demo. Use Git for real repository workflows and the test suite. Substitute `python3` on systems where that is the interpreter command.

~~~sh
python -m delivery_orchestrator demo --full --ui --fail-first
python -m unittest discover -s tests -v
~~~

The demo prints the local URL and iteration ID. Use `--no-browser` on the demo command in a headless environment. Continue an existing iteration with `python -m delivery_orchestrator serve ITERATION_ID` using the same state directory. The default state directory is `.delivery`.

## Use the scaffold

Use `python -m delivery_orchestrator list-agents` to discover all presets. [Agent APIs](docs/agents.md) support planning via `--full --planner-api PROVIDER` and explicit file editing via `--agent-api PROVIDER`. [MCP clients](docs/mcp.md) can register confirmed requirements and check progress. API checks stay offline unless explicitly invoked with `--live`.

To select a coding CLI, append `--agent PROVIDER` to either init command. See [agent presets](docs/adapters.md#choose-a-coding-agent). `check-agent PROVIDER` checks local flags. The optional `python examples/check_agent.py PROVIDER` uses the configured model and may incur charges. A chat integration can register an iteration with `run --prepare-only` and check `status ID --brief` without advancing it. Opening `serve ID` starts processing.

| Mode | Generate | Edit before running |
| --- | --- | --- |
| Single repository, schema 1 | `python -m delivery_orchestrator init project-setup` | Edit `delivery.json`, `requirement.md`, and `plan.json`. Set the target checkout, base branch, executor, and actual `verifier.command`. |
| Full delivery, schema 2 (one or more repositories) | `python -m delivery_orchestrator init project-setup-full --full` | Edit `delivery.json` and the requirement. With the file planner, edit the planning files including `plan.example.json`. With `--planner-api`, configure the provider instead. Register Git checkouts and branch targets, configure `slice_verifier.command`, and connect build, deployment, and acceptance evidence. |

Pass `--plan` to `run` in schema 1. In schema 2, the planner adapter supplies the plan.

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "My change" --ui
python -m delivery_orchestrator run --config project-setup-full/delivery.json --requirement project-setup-full/requirement.md --title "My multi-repository change" --ui
~~~

Use the default local handoff when evaluating a new project. A remote GitHub handoff requires deliberate configuration and authenticated Git and GitHub CLI access. The offline demo and compatibility suite use simulated GitHub behavior. Separate integration runs with GitHub Copilot CLI exercised a real single-repository PR and a two-repository workflow through test merges, local acceptance, and open release PRs. Both used private repositories and fictional test data. Real production deployment and sign-off are pending.

## Source map

| What you need | Where to look |
| --- | --- |
| Public overview and quick start | [简体中文](README.md) · [English README](README.en.md) |
| Single-repository configuration and plan | [Configuration schema](spec/config.schema.json) · [Plan schema](spec/plan.schema.json) · [Adapter contracts](docs/adapters.md) |
| Multi-repository configuration and plan | [Full delivery guide](docs/full-delivery.md) · [Plan schema](spec/full-plan.schema.json) · [Configuration parser](delivery_orchestrator/pipeline_contracts.py) |
| CLI and generated files | [CLI entry point](delivery_orchestrator/__main__.py) · [Full scaffold](delivery_orchestrator/pipeline_scaffold.py) |
| Runtime and web interface | [Single-repository engine](delivery_orchestrator/engine.py) · [Full workflow](delivery_orchestrator/pipeline.py) · [Web UI](delivery_orchestrator/ui/) |
| Tests and CI matrix | [Tests](tests/) · [Compatibility workflow](.github/workflows/compatibility.yml) |

Treat approvals, candidate versions, and evidence as part of the workflow contract. Real commands and Python plugins run with local privileges. Keep project-specific configuration and credentials outside examples.
