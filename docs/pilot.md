# Team pilot guide · Review one AI-assisted change in your project

[Home](../README.en.md) · [Agent setup](agents.md) · [Full delivery](full-delivery.md) · [简体中文](pilot.zh-CN.md)

Pick one low-risk change in a project with automated tests. **Can a second person independently reproduce the result on the same commit?** Answer that question before connecting build, deployment and release systems.

## Agree on acceptance and ownership

In the [returns example](../examples/return-intake/requirement.md), a parcel arrives before the customer files a request. Staff need to register it now and link it later.

| Role | Prepare | Verify |
| --- | --- | --- |
| Business owner | Approved requirement, acceptance criteria and fictional data | Receive at 09:15 and scan again at 09:40. There should be one receipt. Linking the request must preserve 09:15. |
| Engineering lead | Local Git checkout, base branch, allowed files and test command | Compare the candidate with the baseline. Look for out-of-scope edits, deleted tests or weakened assertions. |
| Independent reviewer | Separate checkout and test environment | Fetch the exact commit and rerun tests. Try linking an unrelated request. It should fail without changing the original receipt. |

The [guided exercise](iteration-walkthrough.md#return-intake-with-github-copilot-cli) supplies the scope and order of two tasks, uses Copilot CLI, runs nine automated tests and includes a manual check. To evaluate how a model breaks down a requirement, connect a [model-backed planner](agents.md#plan-with-qwen-and-code-with-tencent) separately.

## Connect your project for the first time

This example uses Qwen Code and an existing Git project with tests. Prepare Python 3.11+, Git and an installed, signed-in agent. Keep the cockpit and the target project in separate directories. Run commands from the cockpit repository root. Substitute `python3` for `python` where needed.

### 1. Verify access to the agent

~~~sh
python -m delivery_orchestrator list-agents
python -m delivery_orchestrator check-agent qwen
~~~

The first command lists integrations. The second checks the local CLI and its flags. To see whether your account can actually edit code, run the optional check below. It calls the agent and **may incur charges**.

~~~sh
python examples/check_agent.py qwen
~~~

This uses a separate temporary expense project. Look for `verified_commit` and check that `source_unchanged` and `local_delivery` are both `true`. The script simulates approvals and cleans up the project. It tests the local agent and handoff only.

### 2. Define the permitted change

~~~sh
python -m delivery_orchestrator init pilot-setup --agent qwen
~~~

This generates templates in a new directory. **Your team supplies the plan in the basic workflow.** Keep the default plan review, candidate review and local handoff.

| File | What to change |
| --- | --- |
| `pilot-setup/requirement.md` | Supply the approved requirement, acceptance criteria and existing behavior to preserve. |
| `pilot-setup/delivery.json` | Set `repo` to your local checkout and `base` to an existing local branch. Relative paths start at the configuration directory. Uncommitted edits are excluded. |
| `verifier.command` in the same file | Use your project's test command as an argument array. For Python unittest, try `["{python}", "-m", "unittest", "discover", "-s", "tests", "-v"]`. Run it on the baseline first and record how many tests it finds and how they perform. |
| `pilot-setup/plan.json` | For each task, set `task` and repository-relative `scopes`. List prerequisite IDs in `needs`. Order tasks explicitly when they can touch the same file. |

Run the pilot in an isolated environment with a low-privilege account, sanitized requirements and test data. The agent edits a separate checkout. **File scope checks cannot prevent external commands from reading local files or using the network.** Review the agent's data handling before use.

### 3. Register the work, then start it

~~~sh
python -m delivery_orchestrator run --config pilot-setup/delivery.json --plan pilot-setup/plan.json --requirement pilot-setup/requirement.md --title "First project pilot" --prepare-only
~~~

Save the returned iteration ID (`id`). The inputs are registered and execution has yet to begin. Replace `ITERATION_ID` with that ID to continue the same run.

~~~sh
python -m delivery_orchestrator serve ITERATION_ID
~~~

Open the local URL printed in the terminal. Check tasks and paths before approving the plan. The cockpit schedules work, checks changes and runs tests. When a candidate is ready, inspect its diff and results. Investigate unexpected edits or missing coverage before approving it.

### 4. Ask a colleague to reproduce the result

When prompted to approve the candidate, leave the service running. In another terminal at the cockpit root, use the same ID.

~~~sh
python -m delivery_orchestrator status ITERATION_ID
~~~

1. **Check the result.** Confirm `evidence.result` is `passed` and `evidence.commit` matches `candidate.commit`. This means the configured command succeeded. Check which tests actually ran.
2. **Fetch the code.** Use `candidate.workspace` and `candidate.commit` to [create a local review branch](../README.en.md#bring-a-locally-verified-commit-back-to-your-project). Use an approved internal Git host for reviews on another machine. Share only the fields needed for review. The full status can include local paths and configuration.
3. **Review the changes.** On the review branch, substitute the `baseline` value from `status` for `BASE_COMMIT` below. Confirm that HEAD matches `candidate.commit`, then review changed files and individual edits.

~~~sh
git rev-parse HEAD
git diff --stat BASE_COMMIT HEAD
git diff BASE_COMMIT HEAD
~~~

Rerun project tests on this branch. Repeat the agreed business checks and record the outcome before deciding whether to approve the candidate. After approval, run `status` again. For a successful local handoff, `phase` should be `complete`, `receipt.kind` should be `local` and `receipt.commit` should match the retested revision. Your team controls the original branch. After interruption, call `serve` with the same state directory and ID to resume.

## When to connect the full workflow

- **Model-assisted planning.** Follow the [Qwen and Tencent example](agents.md#plan-with-qwen-and-code-with-tencent). Name the projects and modules in the requirement. The planner cannot browse the entire checkout. A new API planner template requires separate design and plan approvals. The default file planner allows plan approval to be delegated at design review. Set `workflow.delegate` to `[]` for separate approvals.
- **Build, deployment and acceptance checks.** Have your pipeline supply [all three reports](full-delivery.md#supply-local-verification-reports). A missing report pauses progress. If versions differ, identify the revision actually tested, rebuild, redeploy and retest as needed, then retry with genuine results. Never relabel a report to make it pass.
- **GitHub review.** [Configure the handoff](../README.en.md#configure-full-delivery-or-github). Full delivery requires separate test and release targets on GitHub. Your team merges the PRs. Keep the candidate, actual merge revision and deployment record. If merging creates a new commit, verify the deployed code in your pipeline.

## Pilot scorecard

Copy this table for each run. Choose an earlier task of similar size and complexity for comparison. Sum hands-on time across participants and record initial setup separately. Read model and CI costs from their respective usage statements. One run establishes feasibility only.

| Item | Record |
| --- | --- |
| Scope and ownership | Requirement ID ___ · criteria ___ · owner ___ · reviewer ___ |
| Revision and review | Base commit ___ · candidate ___ · changed files ___ · review record ___ |
| Independent verification | Tests passed / total ___ · key scenarios ___ · negative and regression checks ___ · evidence ___ |
| Hands-on time in minutes | Comparable task ___ · setup ___ · review and rework ___ · independent checks ___ |
| Duration and spend | Registration to acceptance ___ · waiting ___ · retries ___ · model and CI charges ___ |
| Decision | Continue / adjust and repeat / pause · reason ___ · next action and owner ___ |

Consider expanding if key scenarios are reproducible, evidence matches the code, edits stayed in scope and review costs are acceptable. If setup and rework consumed the time saved, adjust the scope or checks and try another comparable task.

## Before expanding the pilot

- [ ] **Identity and approvals.** One local operator uses the dashboard. Decision records help with reconstruction. Keep authenticated approvals, separation of duties and audit controls in existing systems. GitHub teams can configure [branch protection, reviews and required checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches).
- [ ] **Data and privileges.** Check which services receive requirements, designs and source files. For API editing, review the intersection of `executor.files` and the task scope. Check permissions for commands, plugins and external services. Use a credential manager or environment variables. See [security guidance](../SECURITY.md).
- [ ] **Recovery and retention.** Assign responsibility for state, logs, checkouts and reports, including when to remove them. Rehearse recovery from an interruption and check for duplicate handoffs.
- [ ] **Release and rollback.** Verify report provenance and deployed revisions. Rehearse a failed release and rollback in a test environment. Your release systems and operators own production deployment, monitoring and recovery.
