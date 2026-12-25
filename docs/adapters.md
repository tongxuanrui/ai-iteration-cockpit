# Adapter contracts

The framework owns dependency scheduling, source snapshots, slice scope validation, candidate integration, evidence, and approvals. New projects configure those policies in JSON. Project-specific tools enter through three interfaces defined in [contracts.py](../delivery_orchestrator/contracts.py).

| Role | Interface | Contract |
| --- | --- | --- |
| Executor | `execute(SliceRequest) -> None` | Make the requested edits in the attempt workspace. The framework checks the changed paths and creates the slice commit. Raise an exception on failure. |
| Verifier | `verify(Candidate) -> None` | Run the required checks in a fresh checkout of the candidate commit. Return after all checks pass. Raise on failure. The verified commit becomes the subject of approval. |
| Publisher | `publish(Candidate) -> dict[str, str]` | Reconcile an existing result before creating an external change. Use the iteration ID as the stable operation key. Return a receipt with `kind`, `commit`, and optionally `url`. |

## Choose a coding agent

For hosted agents, enterprise gateways or a model endpoint, see [agent and model APIs](agents.md). To register work from a chat client, see [local MCP](mcp.md).

The cockpit assigns each task to a coding CLI in a temporary Git checkout. It checks the changed paths, runs your verifier and records the exact revision for review. A team using WorkBuddy can register work from the desktop and choose a separate coding agent. If you want Tencent's coding tool to edit files, make sure `codebuddy` is available in the terminal.

| Coding tool | Provider | Result checked |
| --- | --- | --- |
| [Tencent WorkBuddy Code CLI](https://www.codebuddy.cn/docs/cli/installation) | `codebuddy` | JSON result and file operation statuses when supplied |
| [Claude Code](https://code.claude.com/docs/en/cli-reference) | `claude` | Final JSON result and permission denials |
| [Codex CLI](https://developers.openai.com/codex/noninteractive) | `codex` | Final completion event and failed file changes |
| [Qwen Code](https://qwenlm.github.io/qwen-code-docs/en/users/features/headless/) | `qwen` | Non-interactive result and tool status |
| [Gemini CLI](https://geminicli.com/docs/cli/headless/) | `gemini` | Non-interactive task result |

Gemini CLI may reject execution in an untrusted directory. Review its [folder trust settings](https://geminicli.com/docs/cli/trusted-folders/) for the dedicated checkout. Run `python examples/check_agent.py gemini --work-parent TRUSTED_DIRECTORY` in an approved location. Avoid trusting the entire temporary directory.

### Start from WorkBuddy desktop

After setting up a project, zip the `iteration-cockpit` folder containing [SKILL.md](../integrations/workbuddy/iteration-cockpit/SKILL.md). Follow [Tencent's skill import instructions](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) to upload it. Select the cockpit source root as the working directory and allow local Python commands. Only use trusted checkouts, plugins and configuration.

> Register the expense change in team-setup. Use delivery.json, plan.json and requirement.md from that folder. Title it “Route resubmissions to the original reviewer”. Store progress in ../team-state and give me the iteration ID.

The skill uses `run --prepare-only` to load the configuration, prepare the repositories and save the iteration without advancing it. Run the suggested `serve` command to begin the configured workflow and handle approvals in your browser. You can ask WorkBuddy for progress using the same state directory and iteration ID. The skill uses `status ID --brief` to return a summary without task content. You can also use the CLI presets below independently of the desktop skill.

### Try a small expense routing change

From the cockpit root, use Python 3.11+, Git and one of the installed CLIs. Substitute the provider from the table for `codebuddy` in the following three commands to switch tools.

1. Check the local version and help output. A result of `"flags": "present"` leaves authentication and model access untested.

~~~sh
python -m delivery_orchestrator check-agent codebuddy
~~~

2. Sign in through the CLI and run an optional exercise. It uses your configured model and may incur charges.

~~~sh
python examples/check_agent.py codebuddy
~~~

The [exercise](../examples/check_agent.py) creates a temporary Git project and requests two changes in `routing.json`. Resubmitted expenses go back to their original reviewer and duplicate submissions are ignored. The script simulates approvals, verifies the file and commit, and checks the local delivery receipt. Look for both `"local_delivery": true` and `"source_unchanged": true`. The project is removed afterwards. No remote PR is created. Use your own business tests for a real project.

3. Generate the basic workflow in a new directory.

~~~sh
python -m delivery_orchestrator init team-setup --agent codebuddy
~~~

Set the repository path, base branch and `verifier.command` in `team-setup/delivery.json`. Add the confirmed requirement to `requirement.md` and specify tasks, allowed paths and dependencies in `plan.json`. Follow [basic verification](../README.en.md#start-with-basic-verification) with `team-setup` as the configuration directory.

For design review, multiple repositories or staged acceptance, use `python -m delivery_orchestrator init team-full --full --agent codebuddy`. Follow the [full guide](full-delivery.md#configure-a-delivery) to configure repositories, planning, `slice_verifier.command` and evidence sources. The agent preset configures only the executor. The default planner reads files. Connect a model-backed planner separately to generate designs.

### Change an existing executor

Keep your existing verification and delivery settings. Replace only the `executor` section in `delivery.json`.

~~~json
{
  "executor": {
    "kind": "agent",
    "provider": "codebuddy",
    "timeout_seconds": 900
  }
}
~~~

In a full workflow you can keep `codebuddy` as the default and set `"executor": {"kind": "agent", "provider": "claude"}` under an existing `repositories.web`. Start a new iteration after changing the configuration. Existing iterations keep their original settings. There is no automatic fallback to another provider.

- **Installation** — The executor searches PATH, including common Windows npm installations. For a custom installation set `"launcher": ["C:/tools/agent.exe"]` or list Node and its entry script using absolute paths. Preset flags are appended automatically. The probe and sample use PATH only.
- **Data** — The CLI receives the requirement, task, approved paths and any approved design. Check that the tool may process this material. Manage credentials in the CLI. Keep secrets out of project settings and requirements. The scope check before commit does not isolate a tool from the host.
- **Permissions** — The Tencent and Claude presets limit built-in tools to file search, reading and editing and use strict MCP configuration. Codex uses `workspace-write`. Timeouts, failed responses, missing changes and out-of-scope changes block the task. If Codex cannot write on Windows, check workspace and sandbox permissions with a disposable project first.
- **Other tools** — For clients accepting tasks over standard input, use the command adapter below. For questions and resumed sessions see [structured adapters](full-delivery.md#extend-the-workflow).

## Command adapter

Set `kind` to `command` and specify an argument array. The executable is resolved from PATH or an absolute path. It receives arguments directly. On Windows, use a native executable or run an explicit Python or Node wrapper. `{python}` selects the current Python interpreter. A nonzero exit code or timeout blocks the iteration.

Executors receive the task, the allowed paths, and the requirement context as UTF-8 stdin. Verifiers run in the candidate checkout with no stdin. Treat executor and verifier commands as trusted configuration.

In a full workflow, the prompt also includes the approved technical design and its digest. Python executor plugins can read `request.approved_design` and `request.design_digest`. Both fields are `None` in the basic workflow. Each repository's executor receives the full design, so omit credentials and restrict edits to the assigned paths.

### Connect GitHub Copilot CLI

[Install and authenticate GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/install-copilot-cli) in the terminal where you run the cockpit. Save the wrapper below as `copilot_executor.py` and set `executor` in `delivery.json`. Use absolute paths to the wrapper and executable, including `copilot.exe` on Windows. The wrapper reads a slice task from stdin and starts Copilot in its checkout. This example enables reading and editing files. The cockpit's verifier still runs your project tests.

~~~python
import subprocess
import sys

sys.stdin.reconfigure(encoding="utf-8")
prompt = sys.stdin.read()
if not prompt.strip():
    raise SystemExit("Missing task from the cockpit")
result = subprocess.run(
    [
        sys.argv[1], "--prompt", prompt,
        "--available-tools=view,apply_patch,edit,str_replace_editor,create",
        "--allow-tool=write", "--deny-tool=shell", "--disable-builtin-mcps",
        "--no-custom-instructions", "--no-auto-update", "--no-ask-user", "--no-color",
    ],
    stdin=subprocess.DEVNULL,
)
raise SystemExit(result.returncode)
~~~

~~~json
{
  "executor": {
    "kind": "command",
    "command": ["{python}", "<absolute path to copilot_executor.py>", "<absolute path to copilot>"],
    "timeout_seconds": 900
  }
}
~~~

## Python plugin

Put an importable Python module on the Python path. Configure the relevant role:

~~~json
{
  "kind": "plugin",
  "factory": "my_team_tools:create_verifier",
  "options": {"expected_file": "dist/manifest.json"}
}
~~~

The factory takes the options object and returns the implementation. For example:

~~~python
from delivery_orchestrator.contracts import Candidate, DeliveryError

class ManifestVerifier:
    def __init__(self, expected_file: str):
        self.expected_file = expected_file

    def verify(self, candidate: Candidate) -> None:
        if not (candidate.workspace / self.expected_file).is_file():
            raise DeliveryError("Expected manifest is missing")

def create_verifier(options):
    return ManifestVerifier(options["expected_file"])
~~~

Use `DeliveryError` for an operator-facing error. Keep credentials in the tool's credential store or environment. Configuration and plan are recorded when an iteration is created. The plugin module is loaded from the current Python environment, so pin its version there.

## State and recovery

An iteration ID identifies the frozen plan. Each retry gets its own attempt number and working directory. State changes and activity events are stored in one SQLite transaction. The worker lock makes each iteration single-writer for execution. A restart restores completed steps and pending approvals. An interrupted external step waits for a retry, at which point the adapter reconciles the prior attempt using the stable operation key.

The basic workflow handles one repository per iteration. Git workspaces are isolated per attempt. The executor is responsible for its own process sandbox.

For the GitHub publisher, ready means a single matching PR is open or merged. A retry checks the repository, source and target branches, and candidate commit even if the delivery branch has already been deleted. A PR closed without merging blocks handoff. To continue with it, reopen the original PR in GitHub and retry. Resolve any branch or commit mismatch first, or start a new iteration on the updated base. The publisher never reopens or merges PRs on its own.
