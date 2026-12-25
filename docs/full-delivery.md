# Full delivery orchestration

[简体中文](full-delivery.zh-CN.md) · [Multi-repository plan contract](../spec/full-plan.schema.json) · [Team pilot guide](pilot.md)

~~~sh
python -m delivery_orchestrator demo --full --ui
~~~

The offline example delivers a fictional WMS cycle-count feature across a warehouse service and an operator console. Use the decisions panel to clarify the requirement, approve or revise the design, review slices, and confirm the simulated test and release handoffs. Manual acceptance and sign-off require a note. To practice retrying a failed check, append `--fail-first` when starting a new demo. Resume an existing iteration with `serve ITERATION_ID`.

## Configure a delivery

Run the command below from the cockpit project root. Prepare Python 3.11 or later, Git, and local Git checkouts with an initial commit and the branches you plan to configure.

~~~sh
python -m delivery_orchestrator init project-setup-full --full
~~~

Append `--agent` followed by `codebuddy`, `qwen`, `gemini`, `claude` or `codex` to set the default `executor`. To use a different agent for a particular repository, set its own `executor` under the corresponding entry in `repositories`. [Try a temporary project first](adapters.md#choose-a-coding-agent).

Add `--planner-api qwen` to generate a planner configuration without local planning files. The `--agent-api` option selects an API file editor. See [agent and model APIs](agents.md).

`init` only generates templates. The `app` and `data` projects are placeholders and the test command is empty. Edit these files in `project-setup-full/` before starting.

1. In `delivery.json`, register each local checkout under `repositories` with its development, test and release branches. For a single repository, keep its entry and update the repository IDs in the plan.
2. Set `executor` to an installed and authenticated coding assistant. Set `slice_verifier.command` to the actual slice test command for your project. [GitHub Copilot CLI example](adapters.md#connect-github-copilot-cli)
3. Write the requirement in `requirement.md`. For the default file planner, edit `outline.md`, `questions.json`, `design.md` and `plan.example.json` to supply the design and slice plan. A model-driven planner can also reference registered repositories.

**Decide who approves the plan.** In the default file planner template, `workflow.delegate` is `["freeze_plan"]`. Design approval can authorize plan approval. Set it to `[]` to review the plan separately. New `--planner-api` templates already use `[]` and omit `plan.example.json`. High-risk work still requires human confirmation.

Start the iteration in the same terminal and follow the review and verification steps in the local dashboard.

~~~sh
python -m delivery_orchestrator run --config project-setup-full/delivery.json --requirement project-setup-full/requirement.md --title "My delivery" --ui
~~~

A slice can target multiple registered repositories. All units of a prerequisite slice must finish before dependent work starts. Each repository integrates the approved work in dependency order. Use command or plugin adapters to integrate a planning model or query CI directly.

The default local forge records a human-confirmed handoff. It does not create a remote PR or deploy the application. The GitHub forge uses Git HTTPS authentication and GitHub CLI with distinct test and release targets. It observes a human merge and records the candidate and merge commits. Teams can use a structured plugin for other code hosts. Multi-repository requests are recorded separately for reconciliation after a partial failure.

The GitHub forge [reconciles existing PRs](adapters.md#state-and-recovery). On each merge check it verifies the repository, PR number, source and target branches, and candidate commit. An open PR waits. A closed, unmerged or retargeted PR blocks progress. A merged PR must have a valid merge commit ID. Build and deployment tools should record the actual revision they used.

### Supply local verification reports

With the default file adapters, have CI or your verification tool check the iteration's candidates before writing reports into `project-setup-full/evidence/`. If the dashboard waits at build, deployment, or acceptance, check whether the corresponding report has been produced. A version mismatch raises an error. Identify what the pipeline built, deployed and tested, repeat verification as needed and retry with accurate results.

Run `python -m delivery_orchestrator status ITERATION_ID` from the cockpit directory and use `candidates` to identify the candidate commit for each repository. The following `acceptance.json` example shows the required shape. Replace the repository IDs, commits, and case result with those verified by your tools.

~~~json
{
  "status": "passed",
  "versions": {
    "app": "<candidate commit for app>",
    "data": "<candidate commit for data>"
  },
  "cases": [
    {"id": "shared-version", "status": "passed"}
  ]
}
~~~

The `build_check.json` and `deploy_check.json` reports also require `status` and the complete `versions` map. They can omit `cases`. If you started with a custom `--state-dir`, reuse it when checking status.

For a manual check, include an entry like this in `cases` and record your observations in the dashboard.

~~~json
{"id":"limit-review","status":"manual","definition_version":2,"description":"Check manager approval","criteria":"A manager must approve orders over the limit"}
~~~

Retries reuse a manual confirmation only when every candidate commit and every field in that case still match. A changed case needs fresh evidence. Previous answers remain in the decision history. Bump `definition_version` when external criteria change. Put run-specific timestamps in top-level `evidence` to avoid prompting again on every run.

## Extend the workflow

A structured command receives a JSON request on stdin and returns one JSON object on stdout. A Python `module:factory` may implement `run_stage(request)`. Requests include the phase, identity, idempotency key, requirement and artifacts, answers, project baselines and candidate versions. Checks must return the commits they observed for each repository.

| Phase | Result |
| --- | --- |
| `outline`, `design` | Text `content`, optional `questions`. Each question has `id`, `title`, and an `options` object. The design reviewer may request revisions with a note, or download and import a replacement during review. |
| `plan` | `plan` matching the schema 2 example. High-risk work requires a separate human decision. |
| `build_check`, `deploy_check` | `status`, exact per-repository `versions`, optional `evidence`. Status may be `waiting`, `passed`, or `failed`. |
| `acceptance` | The same report plus `cases`. Each case has an `id` and a `passed`, `failed`, or `manual` status. Manual confirmations require evidence. Deferred cases block release until resolved. |
| `test_request`, `release_request` | A forge plugin returns `status: "ready"` and the exact `commit`, plus its `reference` and optional `url`. Reconcile by `idempotency_key` before creating a request. |
| `test_merge`, `release_merge` | A forge plugin returns the exact `commit` and `status: "waiting"` or `"merged"`. It can also report the actual `merge_commit`. |
| `patrol` | An optional workflow adapter can report `questions` while delivery is waiting for external evidence. Configure its interval with `workflow.patrol.interval_seconds`. |

The slice SOP runs `prepare → execute → verify → commit`. Insert typed `manual` or structured `check` steps between them. Run file-writing checks before approval and verification where possible. Reviews bind the attempt, baseline and Git tree. Edits between review and the start of verification require another approval of the verified tree. If the diff changes while the verifier runs or after verification passes, the commit is blocked. Identify the cause and retry the slice. An unfinished slice verified before this upgrade may also need a retry.

Before execution, the runtime checks the current design against its approval. A command executor receives the approved design with the task, scope and requirement on standard input. After a revision, only the final approved design is sent to that command. Include tests for the rules the implementation must satisfy.

Resuming a slice preserves that attempt's answers. Restarting the slice creates a new workspace and clears the executor session. Previous answers remain in the decision log. The executor must ask again on the new attempt.

For interactive executors use `{"kind":"structured","driver":{"kind":"command","command":[...]}}`. The driver can return `status: "waiting"`, a `session` reference and questions. The runtime resumes the same attempt with the saved session and operator's answers. Completed steps, decisions, executions and commits have correlated identities.

The workflow may delegate plan freeze and preparation of test or release requests. The audit record links each permitted delegated action to its root approval. Release checks the complete tested version vector and any unresolved cases. Test and release merges are performed by people. Production sign-off requires an evidence note.

Use `serve ITERATION_ID` or `watch ITERATION_ID` to poll external state. CLI decisions use `answer ITERATION_ID CARD_ID SUBJECT OPTION --note "Evidence"`. Pause and resume control new work. External operations already underway may finish. A crashed slice resumes through a new isolated attempt after operator retry. Delivery adapters reconcile persisted and external receipts. The framework is a local single-operator application. Configure trusted adapters and keep credentials in their environment or native credential store.
