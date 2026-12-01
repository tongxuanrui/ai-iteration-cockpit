# AI Iteration Cockpit · AI 自动化迭代驾驶舱

[简体中文](README.zh-CN.md) · [Adapter contracts](docs/adapters.md) · [Plan schema](spec/plan.schema.json) · [Config schema](spec/config.schema.json)

Run a reviewable delivery workflow on your own Git repository. Freeze a slice plan, execute independent slices in parallel, integrate their commits, and verify the candidate before preparing a pull request for a human to merge.

## Full multi-repository delivery

The full demo follows a fictional WMS cycle-count feature from requirement clarification through production sign-off.

~~~sh
python -m delivery_orchestrator demo --full --ui --fail-first
~~~

[Full multi-repository delivery](docs/full-delivery.md)

## Open the demo

From the repository root with Python 3.11 or later:

~~~sh
python -m delivery_orchestrator demo --ui --fail-first
~~~

On macOS or Linux, use `python3` if that is how Python is installed. The demo uses a simulated executor and opens a local browser page. Approve the plan, retry the deliberately failed verification, then approve the candidate. It runs with the Python standard library and uses synthetic records.

The terminal prints the local URL and iteration ID. To resume the same iteration after closing the process:

~~~sh
python -m delivery_orchestrator serve ITERATION_ID
~~~

## Run your own repository

1. Keep a checkout of your Git project and a separate local configuration and state directory. Clone the framework separately, and run the following commands from the framework root.
2. Generate editable files.

   ~~~sh
   python -m delivery_orchestrator init project-setup
   ~~~

3. Edit `project-setup/delivery.json`. Set `repo` to the path of your Git project, relative to the configuration file or absolute. Set `base` to an existing local branch. Windows paths in JSON can use forward slashes.
4. Set the executor and verification command. The scaffold shows how to call an installed and authenticated Codex CLI. The executor receives the slice instructions on stdin and runs inside a per-attempt checkout. Fill in the empty verifier command before running, for example ["{python}", "-m", "unittest", "tests.test_manifest"]. The special executable token `{python}` uses the interpreter running the framework.
5. Describe the change in `requirement.md`. List work slices in `plan.json`. Give each slice an ID, a task, exact file or directory scopes, and optional `needs` dependencies by ID. Overlapping scopes need an explicit dependency path.
6. Start the iteration.

   ~~~sh
   python -m delivery_orchestrator run --config project-setup/delivery.json --plan project-setup/plan.json --requirement project-setup/requirement.md --title "Visitor guide" --ui
   ~~~

Use the webpage to follow progress, approve the plan and verified candidate, and retry failed steps. The default local publisher records the approved commit. Its checkout path is available with `status ITERATION_ID`. Keep the same `--state-dir PATH` before the subcommand when reopening an iteration. By default state is stored under `.delivery` in the framework checkout.

### Open a real GitHub pull request

In the configuration, set `"publisher": {"kind": "github", "repository": "OWNER/REPO"}`. Install and authenticate GitHub CLI, and configure Git's HTTPS authentication for that repository. Start from a local base branch that matches the remote. Candidate approval is required for publishing. The publisher creates an iteration-specific branch and prepares a PR for human merge. A retry looks up an existing PR for the same branch, base and approved commit.

Use `workflow.parallelism` to set scheduling capacity. Use `workflow.approvals` to configure plan and candidate review. Add a tool with the [adapter contracts](docs/adapters.md). Commands, plugins and repository tests run with local process privileges subject to the selected tool's own sandbox. Use a trusted local configuration and dependencies.

## Compatibility checks

The workflow tests Windows, macOS (Apple silicon runner), and Linux with Python 3.11 and 3.14. It covers the scaffold, two separate real local Git repositories, the browser HTTP interface, a recoverable failure, and a process restart. Run the same tests locally:

~~~sh
python -m unittest discover -s tests -v
~~~

The framework is a local single-operator application. Real GitHub publishing and real Agent integrations have their own executable, account, and network requirements. The automated suite uses synthetic execution and a simulated GitHub response.
