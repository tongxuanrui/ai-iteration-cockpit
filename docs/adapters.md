# Adapter contracts

The framework owns dependency scheduling, source snapshots, slice scope validation, candidate integration, evidence, and approvals. New projects configure those policies in JSON. Project-specific tools enter through three interfaces defined in [contracts.py](../delivery_orchestrator/contracts.py).

| Role | Interface | Contract |
| --- | --- | --- |
| Executor | `execute(SliceRequest) -> None` | Make the requested edits in the attempt workspace. The framework checks the changed paths and creates the slice commit. Raise an exception on failure. |
| Verifier | `verify(Candidate) -> None` | Run the required checks in a fresh checkout of the candidate commit. Return after all checks pass. Raise on failure. The verified commit becomes the subject of approval. |
| Publisher | `publish(Candidate) -> dict[str, str]` | Reconcile an existing result before creating an external change. Use the iteration ID as the stable operation key. Return a receipt with `kind`, `commit`, and optionally `url`. |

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
