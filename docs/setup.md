# Project setup and verification

[Home](../README.en.md) · [Team pilot](pilot.md) · [简体中文](setup.zh-CN.md)

Run the commands from the cockpit root. Prepare Python 3.11+, Git, a signed-in coding agent and an existing Git project with at least one commit. Substitute `python3` for `python` if needed.

[Basic setup](#start-with-basic-verification) · [Fetch a commit](#bring-a-locally-verified-commit-back-to-your-project) · [Connect GitHub](#configure-full-delivery-or-github) · [Workflow diagram](#how-the-full-workflow-works) · [Verification record](#compatibility-and-preview-status)

## Connect your own repository

Configure the local Git repositories available to the work. Requirements and project structure usually determine which ones need changes. In the full workflow, the planner supplies the slice plan and can only reference registered repositories. The repository configuration can be reused across iterations with different requirements or plans.

### Choose the delivery workflow

- **Basic verification (schema 1).** You have a task plan and want to make and verify changes in one Git repository. Each task with a defined scope and checks is called a slice.

- **Full delivery (schema 2).** Use it for requirement clarification, design review, dependency-based execution, and delivery verification. Connect a model-backed planner to generate a design and task plan from the requirement, or use the default file planner to import a design and plan you already have.

### What single and multiple repositories mean

A **Git repository** is an independently versioned set of code and its commit history. An iteration that changes one Git repository is a single-repository delivery. An iteration that changes two or more independent Git repositories is a multi-repository delivery. A frontend and backend in the same Git repository still count as one. The full workflow supports both layouts.

### Start with basic verification

Keep local delivery for your first run. From the cockpit repository root, generate the template. `init` creates files only. Replace the example repository path and fill in the empty test command before starting.

~~~sh
python -m delivery_orchestrator init project-setup
~~~

1. In `project-setup/delivery.json`, set `repo` to the local Git repository and `base` to an existing local branch. Work starts from its committed revision. Uncommitted edits are excluded. Relative paths are resolved from the configuration file. Windows paths can use forward slashes in JSON.
2. Configure the coding agent and tests. The default template uses a Codex command. Append a [CLI preset](adapters.md#choose-a-coding-agent) such as `--agent qwen` or [choose a model or agent API](agents.md). Enter the actual repository test command in `verifier.command`. The token `{python}` invokes the same Python interpreter as the cockpit. [GitHub Copilot CLI example](adapters.md#connect-github-copilot-cli)
3. Save the approved change and acceptance criteria in `project-setup/requirement.md`. In `project-setup/plan.json`, give each slice a task, allowed paths and any `needs` dependencies. Slices with overlapping paths require an explicit dependency path.
4. Start the iteration below and open the printed local URL. Review the scope and approve the plan. Once checks pass, follow the next section to retest the candidate before deciding whether to approve it.

~~~sh
python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "My first iteration" --ui
~~~

Before the first integration, install and authenticate your CLI, then [test it in a disposable Git repository](adapters.md#try-a-small-expense-routing-change). On Windows, npm installations require `node.exe`. To select a specific executable use `executor.command` in the default template or `executor.launcher` in an agent preset.

**Check that your test command detects failures before the first run.** Run the project's existing command manually and verify which tests ran and how many. The command adapter uses the exit code. If your runner succeeds when it finds no tests, configure it to fail on an empty suite before connecting it.

If a local branch is missing, run `git branch --list` in the affected project and check the field named in the error against `delivery.json`. The full template uses `staging` as an example. Use your actual local test branch. If you only have a remote-tracking branch, check it out locally first.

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

- **Full delivery** — Run `python -m delivery_orchestrator init project-setup-full --full`. Register each Git checkout and its baseline, test, and release branches. Configure planning, execution, and evidence adapters, then run using the configuration and requirement. [Full workflow setup](full-delivery.md#configure-a-delivery)
- **GitHub handoff** — For basic verification, set `publisher.kind` to `github` and `publisher.repository` to `OWNER/REPO`. Configure Git HTTPS authentication and sign in to GitHub CLI. The approved candidate becomes an iteration branch and a pull request for human review and merge. The full workflow uses its `forge` configuration for separate test and release targets. [Full workflow GitHub configuration](full-delivery.md#configure-a-delivery)
- **Your tools** — Basic executors, verifiers, and publishers implement a small interface. Full workflow adapters can exchange structured JSON through a command or Python plugin to connect planning, CI evidence, acceptance, and code hosting. [Basic adapter contracts](adapters.md) · [Structured adapters](full-delivery.md#extend-the-workflow)

The dashboard is intended for one local operator. Configure trusted commands and plugins because they run with local privileges. Keep credentials in your tool's credential store or environment.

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
| When does a person step in? | Review designs, high-risk tasks and handoffs in the dashboard. A [delegation setting](full-delivery.md#configure-a-delivery) controls whether the task plan needs a separate approval. |
| Can these test results support this release? | Compare build, deployment and acceptance reports with the candidate commits for each repository. Failed or unresolved cases block release. |
| How do we resume? | SQLite stores state and decisions. Resume the iteration, retry a failed task in a new checkout and reconcile existing requests before issuing new ones. |

The default handoff is local. With GitHub enabled, your team merges test and release PRs. **Your tools build, deploy and run business tests.** The cockpit checks their reports and records sign-off. Production sign-off requires evidence. [See the report format and delivery guide](full-delivery.md#supply-local-verification-reports).

## Use cases and acceptance rules

Teams with Git projects, clear acceptance criteria and repeatable review steps can start with one change whose outcome is easy to check.

| Example requirement | What a reviewer can check |
| --- | --- |
| Resume an expense approval after the receipt arrives | Submit twice. The original reviewer gets one task. |
| Remove export access when a subscription expires | Expired accounts lose the export button and direct API access. Active subscribers can still download. |
| Show the order service's new refund status in the support console | Verify the API first, then the screen. If they ship separately, check both tested revisions in the report. |

### What if a tool changes the code after review?

A [full workflow regression test](../tests/test_pipeline.py) approves a limit of 200, then has a tool change it to 300.

- **After approval but before verification**, a change requires another review before commit, even if the new code passes its tests. Approval for 200 does not cover 300.
- **During or after verification**, a change to the proposed code stops the task and blocks the commit. Identify what changed the files and retry the task.
- **Changing the acceptance criteria or candidate commits** invalidates the previous manual confirmation, even if the test case ID stays the same.

**Verify these checks locally.** Run the tests below from the cockpit root with Python 3.11+ and Git. They use temporary repositories to check that the cockpit catches edits after approval and stale deployment reports. They require no model account and publish no code.

~~~sh
python -m unittest discover -s tests -p "test_pipeline.py" -v
~~~

## Compatibility and preview status

[![Compatibility tests](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml/badge.svg?branch=main)](https://github.com/tongxuanrui/ai-iteration-cockpit/actions/workflows/compatibility.yml)
[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](../LICENSE)

**Local verification** · 68 automated tests passed on Windows with Python 3.14. The [cross-provider test](../tests/test_agent_api.py) runs checks in a temporary Git project. It simulates Qwen planning, Tencent ADP file edits, human approvals and external systems. [Repeat the test locally](agents.md#before-a-trial).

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
| AI coding agents | [Project context, commands and configuration map](../AGENTS.md) |
| CLI and orchestration | [Command entry point](../delivery_orchestrator/__main__.py) · [Single-repository engine](../delivery_orchestrator/engine.py) · [Full workflow](../delivery_orchestrator/pipeline.py) |
| Dashboard and state | [Web UI](../delivery_orchestrator/ui/) · [Local server](../delivery_orchestrator/server.py) · [SQLite store](../delivery_orchestrator/store.py) |
| Input formats | [Configuration schema](../spec/config.schema.json) · [Single-repository plan](../spec/plan.schema.json) · [Multi-repository plan](../spec/full-plan.schema.json) |
