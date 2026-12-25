"""Opt-in live CLI test. Creates and approves only its own disposable local project."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
VERIFY = """import json
from pathlib import Path
actual = json.loads(Path("routing.json").read_text(encoding="utf-8"))
if actual != {"resubmit": "original_reviewer", "duplicate": "ignore"}:
    raise SystemExit("The two routing rules do not match")
"""


def run(provider: str, directory: Path) -> None:
    source = directory / "expense"
    source.mkdir()
    setup = directory / "setup"
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="0",
               GIT_CONFIG_GLOBAL=str(directory / "empty.gitconfig"), PYTHONUTF8="1")

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=source, env=env, encoding="utf-8").strip()

    def cockpit(*args: str) -> dict:
        p = subprocess.run([sys.executable, "-B", "-m", "delivery_orchestrator",
                            "--state-dir", str(directory / "state"), *args],
                           cwd=ROOT, env=env, stdout=subprocess.PIPE, encoding="utf-8")
        if args[0] == "init" or not p.stdout.strip():
            p.check_returncode()
            return {}
        result = json.loads(p.stdout)
        if p.returncode:
            failed = [job["error"] for job in result["jobs"].values() if job.get("error")]
            raise SystemExit(f"{provider} stopped in {result['phase']}: "
                             f"{failed or result['operation'].get('error')}")
        return result

    git("init", "-b", "main")
    original = '{"resubmit":"unassigned","duplicate":"create"}\n'
    (source / "routing.json").write_text(original, encoding="utf-8")
    git("add", "routing.json")
    git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-m", "Baseline")
    baseline = git("rev-parse", "HEAD")

    cockpit("init", str(setup), "--agent", provider)
    config = setup / "delivery.json"
    plan = setup / "plan.json"
    requirement = setup / "requirement.md"
    settings = json.loads(config.read_text(encoding="utf-8"))
    settings["repo"] = str(source)
    settings["executor"]["timeout_seconds"] = 180
    settings["verifier"]["command"] = ["{python}", "-I", "-c", VERIFY]
    config.write_text(json.dumps(settings), encoding="utf-8")
    requirement.write_text("报销单补交发票后回到原审批人。重复提交不能再生成待办。", encoding="utf-8")
    task = ('Edit only routing.json. Set resubmit to "original_reviewer" and duplicate to "ignore". '
            'Use the file editing tool. Do not run tests or commit. No extra keys or files.')
    plan.write_text(json.dumps({"schema": 1, "slices": [
        {"id": "rules", "task": task, "scopes": ["routing.json"]},
    ]}), encoding="utf-8")

    result = cockpit("run", "--title", "Expense routing", "--config", str(config),
                     "--plan", str(plan), "--requirement", str(requirement))
    if result["phase"] != "plan_review":
        raise SystemExit("Expected plan approval")
    iteration = result["id"]
    result = cockpit("approve", iteration, result["plan_digest"])
    if result["phase"] != "candidate_review":
        raise SystemExit("Expected candidate approval")
    commit = result["candidate"]["commit"]
    if result["evidence"]["commit"] != commit or commit == baseline:
        raise SystemExit("Verification does not match a new commit")
    result = cockpit("approve", iteration, commit)
    if (result["phase"] != "complete" or result["receipt"] != {"kind": "local", "commit": commit}
            or git("rev-parse", "HEAD") != baseline or git("status", "--porcelain")):
        raise SystemExit("Local handoff or source checkout check failed")
    print(json.dumps({"provider": provider, "verified_commit": commit, "source_unchanged": True,
                      "local_delivery": True, "approvals": "simulated"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=["codebuddy", "claude", "codex", "qwen", "gemini"])
    parser.add_argument("--work-parent", type=Path, help="Create the test under a dedicated trusted directory")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="cockpit-live-", dir=args.work_parent) as temp:
        run(args.provider, Path(temp).resolve())
