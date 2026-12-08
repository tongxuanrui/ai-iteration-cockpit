import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path
from urllib import error, request

from delivery_orchestrator.adapters import GitHubPublisher, command, git
from delivery_orchestrator.contracts import Candidate, DeliveryError, parse_config, parse_plan
from delivery_orchestrator.store import Store


ROOT = Path(__file__).resolve().parents[1]
PLAN = {
    "schema": 1,
    "slices": [
        {"id": "left", "task": "Alpha", "scopes": ["left.txt"]},
        {"id": "right", "task": "Beta", "scopes": ["right.txt"]},
        {"id": "sum", "task": "Read both inputs", "scopes": ["sum.txt"], "needs": ["left", "right"]},
    ],
}
WRITER = r"""
import pathlib, sys
prompt = sys.stdin.read()
scope = prompt.splitlines()[1].split(': ', 1)[1]
path = pathlib.Path(scope)
if path.name == 'sum.txt':
    path.write_text(pathlib.Path('left.txt').read_text() + pathlib.Path('right.txt').read_text())
else:
    path.write_text(path.stem + '\n')
"""


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix="delivery fixture ")
        self.addCleanup(area.cleanup)
        self.path = Path(area.name)
        self.state = self.path / "state"
        # Isolate fixtures from the user's Git identity, hooks, and inherited config.
        env = patch.dict(
            os.environ,
            {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": str(self.path / "empty.gitconfig"),
                "GIT_CONFIG_COUNT": "0",
            },
        )
        env.start()
        self.addCleanup(env.stop)

    def args(self, *argv):
        return [sys.executable, "-m", "delivery_orchestrator", "--state-dir", str(self.state), *argv]

    def cli(self, *argv, code=0):
        proc = subprocess.run(self.args(*argv), cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stdout

    def state_for(self, *argv, code=0):
        return json.loads(self.cli(*argv, code=code))

    def create_repository(self, path, files):
        path.mkdir(parents=True)
        git(path, "init", "-b", "main")
        git(path, "config", "user.name", "Fixture")
        git(path, "config", "user.email", "fixture@example.invalid")
        for name, content in files.items():
            (path / name).write_text(content, encoding="utf-8")
        git(path, "add", "-A")
        git(path, "commit", "-m", "Fixture baseline")
        return git(path, "rev-parse", "HEAD")

    def run_fixture(self, repo, config, plan=PLAN):
        config_path = self.path / "delivery.json"
        plan_path = self.path / "plan.json"
        requirement = self.path / "requirement.md"
        config_path.write_text(json.dumps({"schema": 1, "repo": str(repo), **config}), encoding="utf-8")
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        requirement.write_text("Expose a fictional visitor guide.", encoding="utf-8")
        return self.state_for(
            "run", "--config", str(config_path), "--plan", str(plan_path),
            "--requirement", str(requirement), "--title", "Test delivery",
        )

    @unittest.skipUnless(os.name == "nt", "Windows npm launchers")
    def test_resolves_npm_codex_without_launching_a_shell(self):
        node = self.path / "node.exe"
        shim = self.path / "codex.cmd"
        entry = self.path / "node_modules" / "@openai" / "codex" / "bin" / "codex.js"
        entry.parent.mkdir(parents=True)
        for path in (node, shim, entry):
            path.touch()
        args = ["codex", "exec", "--sandbox", "workspace-write", "-"]
        with patch.dict(os.environ, {"PATH": str(self.path), "PATHEXT": ".CMD;.EXE"}):
            self.assertEqual(command({"command": args})[0], [str(node), str(entry), *args[1:]])
            native = self.path / "codex.exe"
            native.touch()
            self.assertEqual(command({"command": args})[0], [str(native), *args[1:]])

    def test_scaffold_and_real_git_with_two_project_policies(self):
        setup = self.path / "setup"
        self.cli("init", str(setup))
        original = (setup / "delivery.json").read_bytes()
        self.cli("init", str(setup), code=1)
        self.assertEqual((setup / "delivery.json").read_bytes(), original)
        for index in range(2):
            with self.subTest(project=index):
                verifier = (
                    "from pathlib import Path; assert Path('sum.txt').read_text() == 'left\\nright\\n'"
                    if index == 0
                    else "from pathlib import Path; assert Path('right.txt').is_file() and Path('sum.txt').stat().st_size > 0"
                )
                repo = self.path / f"仓库 {index}"
                baseline = self.create_repository(repo, {
                    "check.py": verifier,
                    ".gitignore": "__pycache__/\n",
                })
                state = self.run_fixture(repo, {
                    "workflow": {"approvals": ["plan", "candidate"] if index == 0 else ["candidate"]},
                    "executor": {"kind": "command", "command": ["{python}", "-c", WRITER]},
                    "verifier": {"kind": "command", "command": ["{python}", "check.py"] if index == 0
                                 else ["{python}", "-B", "check.py"]},
                })
                if index == 0:
                    self.assertEqual(state["phase"], "plan_review")
                    self.cli("approve", state["id"], "old digest", code=1)
                    state = self.state_for("approve", state["id"], state["plan_digest"])
                self.assertEqual(state["phase"], "candidate_review", state)
                self.assertEqual(state["evidence"]["commit"], state["candidate"]["commit"])
                state = self.state_for("approve", state["id"], state["candidate"]["commit"])
                self.assertEqual(state["phase"], "complete", state)
                self.assertEqual(state["receipt"]["commit"], state["candidate"]["commit"])
                self.assertEqual(git(repo, "rev-parse", "HEAD"), baseline)
                self.assertEqual(git(repo, "status", "--porcelain"), "")

    def test_modified_candidate_is_not_delivered(self):
        repo = self.path / "project"
        self.create_repository(repo, {"marker": "baseline"})
        state = self.run_fixture(repo, {
            "workflow": {"approvals": ["candidate"]},
            "executor": {"kind": "command", "command": ["{python}", "-c", WRITER]},
            "verifier": {"kind": "command", "command": ["{python}", "-c", "pass"]},
        })
        workspace = Path(state["candidate"]["workspace"])
        (workspace / "sum.txt").write_text("edited after verification")
        state = self.state_for("approve", state["id"], state["candidate"]["commit"], code=1)
        self.assertEqual(state["phase"], "publish")
        self.assertEqual(state["operation"]["status"], "failed")
        self.assertIsNone(state["receipt"])

    def test_restart_marks_an_interrupted_slice_for_retry(self):
        state = self.state_for("demo")
        store = Store(self.state)

        def interrupt(run):
            run["phase"] = "build"
            run["jobs"]["count-rules"].update(status="running", attempt=1)

        store.record(state["id"], "test.interrupt", "Interrupted execution fixture", interrupt)
        failed = self.state_for("advance", state["id"], code=1)
        self.assertIn("Interrupted", failed["jobs"]["count-rules"]["error"])
        resumed = self.state_for("retry", state["id"])
        self.assertEqual(resumed["phase"], "candidate_review", resumed)
        self.assertEqual(resumed["jobs"]["count-rules"]["attempt"], 2)

    def test_plan_rejects_cycles_and_independent_scope_conflicts(self):
        cycle = {"schema": 1, "slices": [
            {"id": "one", "task": "Task", "scopes": ["src"], "needs": ["one"]},
        ]}
        overlap = {"schema": 1, "slices": [
            {"id": "one", "task": "Task", "scopes": ["src"]},
            {"id": "two", "task": "Other", "scopes": ["src/a.py"]},
        ]}
        for plan in (cycle, overlap):
            with self.assertRaises(DeliveryError):
                parse_plan(plan)
        with self.assertRaises(DeliveryError):
            parse_config(
                {"schema": 1, "repo": ".", "workflow": {"approvals": []}, "publisher": {"kind": "github"}},
                self.path / "delivery.json",
            )

    def test_browser_api_retry_and_process_restart(self):
        state = self.state_for("demo", "--fail-first")
        run_id = state["id"]

        def start():
            proc = subprocess.Popen(
                self.args("serve", run_id, "--no-browser"), cwd=ROOT, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            )
            self.addCleanup(stop, proc)
            self.assertEqual(proc.stdout.readline().strip(), f"Iteration {run_id}")
            url = proc.stdout.readline().strip()
            self.assertTrue(url.startswith("http://127.0.0.1:"), url)
            return proc, url

        def stop(proc):
            if proc.poll() is None:
                proc.terminate()
            if not proc.stdout.closed:
                proc.communicate(timeout=10)

        def read(url, endpoint="api/state"):
            with request.urlopen(url + endpoint, timeout=5) as response:
                return response.read()

        def action(url, name, *, subject="", headers=True):
            payload = json.dumps({"subject": subject}).encode()
            token = json.loads(read(url))["csrf"]
            req = request.Request(url + "api/" + name, data=payload, headers={
                "Content-Type": "application/json",
                **({"Origin": url.rstrip("/"), "X-Delivery-Token": token} if headers else {}),
            })
            with request.urlopen(req, timeout=5) as response:
                self.assertEqual(response.status, 202)

        def wait_for(url, condition):
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                state = json.loads(read(url))["state"]
                if condition(state):
                    return state
                time.sleep(0.05)
            self.fail(f"State did not advance: {state}")

        first, url = start()
        self.assertIn(b"Candidate evidence", read(url, ""))
        self.assertIn(b"/api/state", read(url, "app.js"))
        with self.assertRaises(error.HTTPError) as denied:
            action(url, "approve", subject=state["plan_digest"], headers=False)
        self.assertEqual(denied.exception.code, 403)
        denied.exception.close()
        action(url, "approve", subject=state["plan_digest"])
        failed = wait_for(url, lambda item: item["operation"]["status"] == "failed")
        self.assertIsNone(failed["evidence"])
        action(url, "retry")
        waiting = wait_for(url, lambda item: item["phase"] == "candidate_review")
        stop(first)

        _, url = start()
        self.assertEqual(json.loads(read(url))["state"]["candidate"], waiting["candidate"])
        action(url, "approve", subject=waiting["candidate"]["commit"])
        completed = wait_for(url, lambda item: item["phase"] == "complete")
        self.assertEqual(completed["receipt"]["commit"], waiting["candidate"]["commit"])
        events = json.loads(read(url))["events"]
        self.assertEqual(sum(event["kind"] == "delivery.ready" for event in events), 1)
        self.assertEqual(sum(event["kind"] == "slices.started" for event in events), 2)

    def test_github_creates_an_iteration_branch_and_pr_for_verified_commit(self):
        candidate = Candidate("fixture", self.path, "main", "baseline", "verified", "Demo")
        with patch("delivery_orchestrator.adapters.shutil.which", return_value="gh"):
            publisher = GitHubPublisher({"repository": "test-owner/test-project"})

        pr_url = "https://github.com/test-owner/test-project/pull/1"
        with (
            patch("delivery_orchestrator.adapters.git", side_effect=[
                "baseline\trefs/heads/main", "",
            ]) as external_git,
            patch("delivery_orchestrator.adapters.process", side_effect=[
                pr_url, json.dumps([{"url": pr_url, "headRefOid": "verified", "isCrossRepository": False}]),
            ]) as gh,
        ):
            self.assertEqual(publisher.publish(candidate)["url"], pr_url)
            self.assertEqual(external_git.call_args.args[-1], "verified:refs/heads/delivery/fixture")
            self.assertEqual(gh.call_args_list[0].args[0][1:3], ["pr", "create"])
            self.assertEqual(gh.call_args_list[1].args[0][1:3], ["pr", "list"])

        with (
            patch("delivery_orchestrator.adapters.git", return_value="moved\trefs/heads/main") as external_git,
            patch("delivery_orchestrator.adapters.process") as gh,
        ):
            with self.assertRaisesRegex(DeliveryError, "remote base changed"):
                publisher.publish(candidate)
            self.assertEqual(external_git.call_count, 1)
            gh.assert_not_called()

    def test_github_reconciles_existing_approved_pr_before_recreating(self):
        candidate = Candidate("fixture", self.path, "main", "baseline", "verified", "Demo")
        with patch("delivery_orchestrator.adapters.shutil.which", return_value="gh"):
            publisher = GitHubPublisher({"repository": "test-owner/test-project"})
        with (
            patch("delivery_orchestrator.adapters.git", return_value=(
                "baseline\trefs/heads/main\nverified\trefs/heads/delivery/fixture"
            )) as external_git,
            patch("delivery_orchestrator.adapters.process", return_value=json.dumps([{
                "url": "https://github.com/test-owner/test-project/pull/1",
                "headRefOid": "verified", "isCrossRepository": False,
            }])) as gh,
        ):
            self.assertEqual(publisher.publish(candidate)["commit"], "verified")
            self.assertEqual(external_git.call_count, 1)
            self.assertEqual(gh.call_args.args[0][1:3], ["pr", "list"])
