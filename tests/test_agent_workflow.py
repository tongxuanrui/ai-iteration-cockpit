import json
import os
import tempfile
import unittest
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from delivery_orchestrator.adapters import git
from delivery_orchestrator.pipeline import PipelineEngine
from delivery_orchestrator.pipeline_contracts import CHECKS, parse_pipeline_config
from delivery_orchestrator.store import Store


MOCK_CLI = """
import json, sys
from pathlib import Path

provider, mode = sys.argv[1:3]
sys.stdin.reconfigure(encoding="utf-8")
prompt = sys.stdin.read()
assert "Approved technical design (" in prompt and "分别生成仓库标记" in prompt
project = Path("README.md").read_text()
scope = prompt.split("Allowed repository paths: ", 1)[1].splitlines()[0]
assert scope == project + ".txt"
assert json.loads(prompt.split("Execution identity:", 1)[1])["project"] == project
Path(scope).write_text(provider)
if mode == "outside":
    Path("unapproved.txt").write_text(provider)
print(json.dumps({"type": "result", "subtype": "success", "is_error": mode == "error", "result": "done"}))
"""


class AgentWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="agent workflow ")))
        self.enterContext(patch.dict(os.environ, {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.root / "empty.gitconfig"),
            "GIT_CONFIG_COUNT": "0",
        }))
        for name in ("app", "data"):
            repo = self.root / name
            repo.mkdir()
            git(repo, "init", "-b", "main")
            (repo / "README.md").write_text(name)
            git(repo, "add", "README.md")
            git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-m", "base")
        (self.root / "cli.py").write_text(MOCK_CLI, encoding="utf-8")
        (self.root / "outline").write_text("Write project markers")
        (self.root / "design").write_text("分别生成仓库标记", encoding="utf-8")
        (self.root / "plan").write_text(json.dumps({"schema": 2, "slices": [
            {"id": "marker", "task": "Write the provider name", "targets": [
                {"repository": "app", "scopes": ["app.txt"]},
                {"repository": "data", "scopes": ["data.txt"]},
            ]},
        ]}))

    def test_chat_registration_and_status_do_not_start_work_or_echo_input(self):
        root = Path(__file__).resolve().parents[1]
        for full in (False, True):
            setup = self.root / ("full" if full else "basic")
            cli = [sys.executable, "-m", "delivery_orchestrator", "--state-dir", str(setup / "state")]

            def invoke(*args):
                return subprocess.run([*cli, *args], cwd=root, check=True, capture_output=True,
                                      timeout=25).stdout

            invoke("init", str(setup), *(["--full"] if full else []))
            config = setup / "delivery.json"
            doc = json.loads(config.read_bytes())
            marker = setup / "started"
            sentinel = {"kind": "command", "command": [
                "{python}", "-c", f"from pathlib import Path; Path({str(marker)!r}).touch()",
            ]}
            doc["executor"] = sentinel
            doc["slice_verifier" if full else "verifier"] = sentinel
            plan = []
            if full:
                doc["repositories"] = {"app": {"repo": "../app"}}
            else:
                doc["repo"] = "../app"
                doc["workflow"]["approvals"] = []
                plan = ["--plan", str(setup / "plan.json")]
            config.write_text(json.dumps(doc), encoding="utf-8")
            requirement = setup / "requirement.md"
            requirement.write_text("Private requirement", encoding="utf-8")
            response = invoke("run", "--prepare-only", "--config", str(config), *plan,
                              "--requirement", str(requirement), "--title", "Private title")
            registered = json.loads(response)
            self.assertEqual(set(registered), {"id", "mode", "phase", "operation", "paused", "jobs"})
            self.assertEqual(registered["phase"], "outline" if full else "build")
            self.assertEqual(registered["jobs"], {} if full else {"pending": 1})
            self.assertNotIn(b"Private", response)
            self.assertEqual(json.loads(invoke("status", registered["id"], "--brief")), registered)
            self.assertFalse(marker.exists())

    def run_workflow(self, data_mode="success"):
        def agent(provider, mode="success"):
            return {
                "kind": "agent", "provider": provider, "timeout_seconds": 60,
                "launcher": ["{python}", str(self.root / "cli.py"), provider, mode],
            }

        store = Store(self.root / "state")
        settings = parse_pipeline_config({
            "schema": 2,
            "repositories": {"app": {"repo": "app"}, "data": {"repo": "data", "executor": agent("claude", data_mode)}},
            "executor": agent("codebuddy"),
            "planner": {"kind": "files", "outline": "outline", "design": "design", "plan": "plan"},
            "slice_verifier": {"kind": "command", "command": [
                "{python}", "-c", "from pathlib import Path; project = Path('README.md').read_text(); "
                "assert Path(project + '.txt').read_text() == {'app': 'codebuddy', 'data': 'claude'}[project]",
            ]},
            "checks": {stage: {"kind": "report-file", "path": stage} for stage in CHECKS},
            "workflow": {"delegate": ["freeze_plan", "prepare_test_request"]},
        }, self.root / "delivery.json", store.root)
        engine = PipelineEngine(store)
        run = engine.create_full(settings, "Add markers", "Two coding agents")
        review = engine.advance(run)
        self.assertEqual(review["phase"], "design")
        engine.approve(run, review["design"]["digest"])
        return engine.advance(run)

    def test_default_and_overridden_agents_reach_test_merge(self):
        state = self.run_workflow()
        self.assertEqual(state["phase"], "test_merge", state["jobs"])
        for project, provider in (("app", "codebuddy"), ("data", "claude")):
            job = state["jobs"]["marker--" + project]
            self.assertEqual(job["steps"]["self-check"]["status"], "passed")
            candidate = state["candidates"][project]
            self.assertEqual(state["requests"]["test"][project]["commit"], candidate["commit"])
            self.assertEqual(git(Path(candidate["workspace"]), "show", candidate["commit"] + ":" + project + ".txt"), provider)
            self.assertEqual(git(self.root / project, "status", "--porcelain"), "")

    def test_zero_exit_with_agent_error_blocks_both_candidates(self):
        state = self.run_workflow("error")
        self.assertEqual(state["jobs"]["marker--app"]["status"], "done")
        job = state["jobs"]["marker--data"]
        self.assertEqual((Path(job["workspace"]) / "data.txt").read_text(), "claude")
        self.assertEqual(job["status"], "failed")
        self.assertNotIn("implement", job["steps"])
        self.assertIsNone(job["commit"])
        self.assertFalse(state["candidates"])
        self.assertFalse(state["requests"]["test"])

    def test_successful_agent_cannot_commit_outside_approved_scope(self):
        state = self.run_workflow("outside")
        job = state["jobs"]["marker--data"]
        self.assertEqual(job["status"], "failed")
        self.assertIn("outside the approved slice scope", job["error"])
        self.assertIsNone(job["commit"])
        self.assertFalse(state["candidates"])
