# Full delivery orchestration

[简体中文](full-delivery.zh-CN.md) · [Multi-repository plan contract](../spec/full-plan.schema.json)

~~~sh
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

The offline example delivers a fictional WMS cycle-count feature across a warehouse service and an operator console. Use the decisions panel to clarify the requirement, approve or revise the design, handle slice review, observe test and release handoff, handle automated and manual acceptance, and sign off production. Start the same iteration again with `serve ITERATION_ID`.

## Configure a delivery

~~~sh
python -m delivery_orchestrator init project-setup --full
python -m delivery_orchestrator run --config project-setup/delivery.json --requirement project-setup/requirement.md --title "My delivery" --ui
~~~

Edit the scaffold before running. Schema 2 registers each checkout and its development, test and release branches. Edit the planner files and configure an executor and slice verifier. The scaffold reads structured build, deployment and acceptance reports from its `evidence` directory. It waits while a report is absent and validates every candidate version when it arrives. Replace the file adapters with commands or plugins when integrating a planning model or querying CI directly. A logical slice may target multiple registered repositories. Dependencies must complete across all repository units before dependent units start. Each repository integrates the approved work in dependency order.

The local forge records a local handoff suitable for development and rehearsal. The GitHub forge uses Git HTTPS authentication and GitHub CLI with distinct test and release targets. It observes a human merge and records the candidate and merge commits. Teams can use a structured plugin for other code hosts. Multi-repository requests are recorded separately for reconciliation after a partial failure.

### Supply local verification reports

With the default file adapters, have CI or your verification tool check the iteration's candidates before writing reports into `project-setup/evidence/`. If the dashboard waits at build, deployment, or acceptance, check whether the corresponding report has been produced.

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

The slice SOP runs `prepare → execute → verify → commit`. Insert typed `manual` or structured `check` steps between them. The worktree is frozen by diff at verification and checked again before commit. For interactive executors use `{"kind":"structured","driver":{"kind":"command","command":[...]}}`. The driver can return `status: "waiting"`, a `session` reference and questions. The runtime resumes the same attempt with the saved session and operator's answers. Completed steps, decisions, executions and commits have correlated identities.

The workflow may delegate plan freeze and preparation of test or release requests. The audit record links each permitted delegated action to its root approval. Release checks the complete tested version vector and any unresolved cases. Test and release merges are performed by people. Production sign-off requires an evidence note.

Use `serve ITERATION_ID` or `watch ITERATION_ID` to poll external state. CLI decisions use `answer ITERATION_ID CARD_ID SUBJECT OPTION --note "Evidence"`. Pause and resume control new work. External operations already underway may finish. A crashed slice resumes through a new isolated attempt after operator retry. Delivery adapters reconcile persisted and external receipts. The framework is a local single-operator application. Configure trusted adapters and keep credentials in their environment or native credential store.
