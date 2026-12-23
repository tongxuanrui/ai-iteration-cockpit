import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from delivery_orchestrator.adapters import GitWorkspace, git
from delivery_orchestrator.contracts import DeliveryError
from delivery_orchestrator.pipeline import PipelineEngine, engine_for
from delivery_orchestrator.pipeline_contracts import DEFAULT_SOP, parse_delivery_plan, parse_pipeline_config
from delivery_orchestrator.pipeline_demo import demo_settings
from delivery_orchestrator.pipeline_tools import approved_design, run_stage
from delivery_orchestrator.store import Store


DRIVER = """
import json, pathlib, sys
message = json.load(sys.stdin)
phase = message["phase"]
flags = pathlib.Path(sys.argv[1])
plan = {
    "schema": 2,
    "slices": [
        {"id": "catalog", "task": "Create the catalog", "targets": [{"repository": "data", "scopes": ["catalog.txt"]}]},
        {"id": "connect", "task": "Create the bridge", "needs": ["catalog"],
         "targets": [{"repository": "app", "scopes": ["bridge.txt"]}]},
        {"id": "guide", "task": "Integrate the guide", "needs": ["connect"], "targets": [
            {"repository": "app", "scopes": ["guide.txt"]},
            {"repository": "data", "scopes": ["schema.txt"]},
        ]},
    ],
}
if phase == "outline":
    result = {"content": "Project outline"}
elif phase == "design":
    result = {"content": "Verified guide in two repositories"}
elif phase == "plan":
    result = {"plan": plan}
elif phase == "slice_sop":
    if message["identity"]["slice"] == "catalog" and "locale" not in message["answers"]:
        result = {"status": "waiting", "session": "fixture-session", "questions": [
            {"id": "locale", "title": "Choose the guide language", "options": {"en": "English", "zh": "Chinese"}},
        ]}
    else:
        if message["identity"]["slice"] == "catalog":
            assert message["session"] == "fixture-session"
            assert message["answers"]["locale"]["option"] == "en"
        name = message["scopes"][0]
        here = pathlib.Path.cwd()
        if name == "schema.txt":
            assert (here / "catalog.txt").is_file(), "Transitive same-repo ancestor was lost"
        if name == "guide.txt":
            assert (here / "bridge.txt").is_file()
        (here / name).write_text(name + "\\n", encoding="utf-8")
        result = {"status": "passed", "session": message.get("session")}
elif phase == "build_check":
    result = {"status": "passed" if (flags / "build-ready").exists() else "waiting", "versions": message["versions"]}
elif phase == "patrol":
    result = {"questions": [{"id": "build-message", "title": "Check the external build", "options": {"seen": "Acknowledged"}}]}
elif phase == "deploy_check":
    versions = dict(message["versions"])
    if (flags / "stale-deploy").exists():
        versions["data"] = "wrong-commit"
    result = {"status": "passed", "versions": versions}
else:
    failed = not (flags / "fixed").exists()
    result = {"status": "failed" if failed else "passed", "versions": message["versions"], "cases": [
        {"id": "guide-case", "status": "failed" if failed else "passed"},
    ]}
print(json.dumps(result))
"""


class PipelineTest(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix="full delivery ")
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        env = patch.dict(os.environ, {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.root / "empty.gitconfig"),
            "GIT_CONFIG_COUNT": "0",
        })
        env.start()
        self.addCleanup(env.stop)
        self.store = Store(self.root / "state")
        self.engine = PipelineEngine(self.store)

    def open_cards(self, run):
        return [card for card in self.store.get(run)["decisions"].values() if card["status"] == "open"]

    def answer(self, run, question, option, note=""):
        card = next(card for card in self.open_cards(run) if card["question"] == question)
        self.engine.answer(run, card["id"], card["subject"], option, note)

    def test_offline_full_demo_persists_human_decisions(self):
        run = self.engine.create_full(demo_settings(True), "Demo requirement", "Full demo", demo=True)
        self.assertEqual(self.engine.advance(run)["phase"], "outline")
        card = self.open_cards(run)[0]
        with self.assertRaises(DeliveryError):
            self.engine.answer(run, card["id"], "stale", "supervisor-review", "")
        self.answer(run, "variance-policy", "supervisor-review")
        self.engine.set_paused(run, True)
        self.assertEqual(self.engine.advance(run)["phase"], "outline")
        self.engine = engine_for(Store(self.store.root), run)
        self.engine.set_paused(run, False)
        self.assertEqual(self.engine.advance(run)["phase"], "design")
        self.assertIn("Only a supervisor", self.store.get(run)["design"]["content"])
        self.answer(run, "design-review", "revise", "Please detail the rollout")
        self.engine.advance(run)
        self.assertEqual(len(self.store.get(run)["design_revisions"]), 2)
        replaced = self.open_cards(run)[0]
        self.engine.import_design(run, "# Revised working draft")
        with self.assertRaises(DeliveryError):
            self.engine.answer(run, replaced["id"], replaced["subject"], "approve", "")
        self.assertEqual(len(self.store.get(run)["design_revisions"]), 3)
        self.answer(run, "design-review", "approve")
        for _ in range(2):
            state = self.engine.advance(run)
            self.assertEqual(state["phase"], "build")
            for card in self.open_cards(run):
                self.engine.answer(run, card["id"], card["subject"], "approve", "")
        self.assertEqual(self.engine.advance(run)["phase"], "test_merge")
        self.answer(run, "test-merge", "approve")
        self.assertEqual(self.engine.advance(run)["phase"], "acceptance")
        self.answer(run, "variance-audit-review", "confirm", "Stock count disposition checked in the fixture")
        self.answer(run, "duplicate-count-submit", "retry")
        self.assertEqual(self.engine.advance(run)["phase"], "release_merge")
        self.answer(run, "release-merge", "approve")
        self.assertEqual(self.engine.advance(run)["phase"], "production_signoff")
        with self.assertRaises(DeliveryError):
            self.answer(run, "production-signoff", "approve")
        self.answer(run, "production-signoff", "approve", "Observed in the simulated production stage")
        final = self.engine.advance(run)
        self.assertEqual(final["phase"], "complete")
        self.assertEqual(set(final["receipt"]["versions"]), {"warehouse-service", "warehouse-console"})
        self.assertEqual(final["approvals"]["freeze_plan"]["authorized_by"], final["approvals"]["design_review"]["id"])

    def prepare_git(self, name):
        source = self.root / name
        source.mkdir()
        git(source, "init", "-b", "main")
        git(source, "config", "user.name", "Fixture")
        git(source, "config", "user.email", "fixture@example.invalid")
        (source / "README.md").write_text("neutral fixture")
        git(source, "add", "-A")
        git(source, "commit", "-m", "baseline")
        git(source, "branch", "staging")
        return source, git(source, "rev-parse", "HEAD")

    def run_reviewed_change(self, *, verify_first, revise=False,
                            verify_script="assert int(Path('limit.txt').read_text()) > 0"):
        repo, _ = self.prepare_git("app")
        (self.root / "outline").write_text("Review a limit change")
        (self.root / "design").write_text("LIMIT=100" if revise else "LIMIT=200")
        (self.root / "plan").write_text(json.dumps({"schema": 2, "slices": [
            {"id": "limit", "task": "Use the approved limit", "targets": [
                {"repository": "app", "scopes": ["limit.txt"]}]},
        ]}))
        def command(script, *arguments):
            return {"kind": "command", "command": ["{python}", "-c", "from pathlib import Path; " + script, *arguments]}

        review = {"id": "first-review", "kind": "manual"}
        check = {"id": "rewrite", "kind": "check", "adapter": command(
            """Path("limit.txt").write_text("300"); print('{"status":"passed"}')""")}
        verify = {"id": "verify", "kind": "verify"}
        middle = [verify, review, check] if verify_first else [review, check, verify]
        settings = parse_pipeline_config({
            "schema": 2, "repositories": {"app": {"repo": str(repo), "test_base": "staging"}},
            "planner": {"kind": "files", "outline": "outline", "design": "design", "plan": "plan"},
            "executor": command(
                "import sys; sys.stdin.reconfigure(encoding='utf-8'); prompt = sys.stdin.read(); "
                "Path(sys.argv[1]).write_text(prompt, encoding='utf-8'); "
                "Path('limit.txt').write_text(prompt.split('LIMIT=')[1].splitlines()[0])",
                str(self.root / "prompt"),
            ),
            "slice_verifier": command(verify_script),
            "checks": {k: {"kind": "report-file", "path": k} for k in ("build_check", "deploy_check", "acceptance")},
            "workflow": {"delegate": ["freeze_plan", "prepare_test_request"], "slice_sop": [
                {"id": "prepare", "kind": "prepare"}, {"id": "implement", "kind": "execute"},
                *middle, {"id": "commit", "kind": "commit"}]},
        }, self.root / "delivery.json", self.store.root)
        run = self.engine.create_full(settings, "Set the limit", "Limit change")
        self.assertEqual(self.engine.advance(run)["phase"], "design")
        if revise:
            self.engine.import_design(run, "每日限额\nLIMIT=200")
        self.answer(run, "design-review", "approve")
        job = self.engine.advance(run)["jobs"]["limit--app"]
        self.assertEqual((Path(job["workspace"]) / "limit.txt").read_text(), "200")
        self.answer(run, "review", "approve")
        return run, self.engine.advance(run)

    def test_command_receives_only_the_approved_revision(self):
        run, state = self.run_reviewed_change(verify_first=False, revise=True)
        prompt = (self.root / "prompt").read_text(encoding="utf-8")
        self.assertIn("每日限额\nLIMIT=200", prompt)
        self.assertIn(state["approvals"]["design_review"]["subject"], prompt)
        self.assertNotIn("LIMIT=100", prompt)
        self.assertNotIn("200", state["requirement"])
        self.assertNotIn("200", state["jobs"]["limit--app"]["task"])
        state["design"]["content"] = "LIMIT=999"
        with self.assertRaisesRegex(DeliveryError, "changed after approval"):
            approved_design(state)
        state["approvals"].pop("design_review")
        with self.assertRaisesRegex(DeliveryError, "needs approval"):
            approved_design(state)

    def test_write_after_approval_before_verification_requires_a_new_review(self):
        run, state = self.run_reviewed_change(verify_first=False)
        self.assertEqual(state["phase"], "build")
        job = state["jobs"]["limit--app"]
        self.assertEqual(job["status"], "waiting")
        self.assertIsNone(job["commit"])
        self.assertFalse(state["candidates"])
        self.assertEqual((Path(job["workspace"]) / "limit.txt").read_text(), "300")
        card, = self.open_cards(run)
        old = job["steps"]["first-review"]["subject"]
        self.assertTrue(card["review_changed"])
        self.assertNotEqual(old, card["subject"])
        self.engine = engine_for(Store(self.store.root), run)
        with self.assertRaises(DeliveryError):
            self.engine.answer(run, card["id"], old, "approve", "")
        self.answer(run, "review", "approve")
        final = self.engine.advance(run)
        self.assertEqual(final["phase"], "test_merge")
        self.assertEqual(final["jobs"]["limit--app"]["steps"]["first-review"]["subject"], card["subject"])
        self.assertEqual(git(Path(final["candidates"]["app"]["workspace"]), "show", "HEAD:limit.txt"), "300")

    def test_write_during_verification_blocks_commit_even_if_verifier_succeeds(self):
        _, state = self.run_reviewed_change(
            verify_first=False, verify_script="Path('limit.txt').write_text('400')"
        )
        job = state["jobs"]["limit--app"]
        self.assertEqual(job["status"], "failed")
        self.assertIn("Slice verifier changed the proposed diff", job["error"])
        self.assertNotIn("verify", job["steps"])
        self.assertIsNone(job["commit"])
        self.assertFalse(state["candidates"])

    def test_write_after_verification_blocks_even_an_approved_slice(self):
        _, state = self.run_reviewed_change(verify_first=True)
        job = state["jobs"]["limit--app"]
        self.assertEqual(job["status"], "failed")
        self.assertIn("changed after successful verification", job["error"])
        self.assertFalse(state["candidates"])

    def test_unexpected_change_during_commit_cannot_reach_integration(self):
        run, _ = self.run_reviewed_change(verify_first=False)
        self.answer(run, "review", "approve")
        original = GitWorkspace.commit

        def changed(job, start):
            (Path(job["workspace"]) / "limit.txt").write_text("400")
            return original(job, start)

        with patch.object(GitWorkspace, "commit", side_effect=changed):
            state = self.engine.advance(run)
        job = state["jobs"]["limit--app"]
        self.assertIn("Committed tree differs", job["error"])
        self.assertIsNone(job["commit"])
        self.assertFalse(state["candidates"])

    def test_manual_confirmation_is_bound_to_case_definition_and_commits(self):
        run = self.engine.create_full(demo_settings(False), "Acceptance", "Case identity", demo=True)
        versions = {"app": "a", "data": "b"}
        case = {"id": "ui", "status": "manual", "definition_version": 1,
                "description": "Check user display", "criteria": ["Visible in English"]}

        def report(attempt, current, commits):
            result = {"status": "passed", "cases": [current, {"id": "sync", "status": "passed"}]}
            save, event, digest = self.engine.acceptance(self.store.get(run), result, attempt, commits)
            return self.store.record(run, event, digest, save)

        self.store.record(run, "fixture", "", lambda state: state.update(phase="acceptance"))
        state = report(1, case, versions)
        for attempt, (field, value) in enumerate([
            ("description", "Check manager approval"),
            ("criteria", ["Manager must approve"]),
            ("definition_version", 2),
            ("commits", {"app": "a", "data": "new"}),
        ], 2):
            with self.subTest(field=field):
                before, = self.open_cards(run)
                self.answer(run, "ui", "confirm", "Checked prior criteria")
                if field == "commits":
                    versions = value
                else:
                    case = {**case, field: value}
                state = report(attempt, case, versions)
                self.assertEqual(state["phase"], "acceptance")
                self.assertEqual(state["ledger"]["ui"]["status"], "manual")
                self.assertNotIn("resolution", state["ledger"]["ui"])
                self.assertNotIn("acceptance", state["stage_evidence"])
                after, = self.open_cards(run)
                self.assertTrue(after["review_changed"])
                self.assertNotEqual(before["case_digest"], after["case_digest"])
                self.assertNotEqual(before["id"], after["id"])
        self.answer(run, "ui", "confirm", "Checked manager approval")
        passed = report(6, dict(reversed(list(case.items()))), versions)
        self.assertEqual(passed["phase"], "release_request")
        self.assertEqual(passed["ledger"]["ui"]["resolution"], "Checked manager approval")
        self.assertEqual(self.open_cards(run), [])

    def test_planner_question_cannot_hide_the_design_approval(self):
        run = self.engine.create_full(demo_settings(False), "Example", "Question", demo=True)
        self.engine.advance(run)
        self.answer(run, "variance-policy", "supervisor-review")
        result = {"content": "Fallback design", "questions": [
            {"id": "design-review", "title": "Use fallback?", "options": {"yes": "Yes", "no": "No"}},
        ]}
        with patch.object(self.engine, "phase_result", return_value=result):
            self.engine.advance(run)
        self.answer(run, "design-review", "yes")
        state = self.engine.advance(run)
        self.assertNotIn("design_review", state["approvals"])
        gate, = self.open_cards(run)
        self.assertEqual(gate["action"], "design_review")
        self.answer(run, "design-review", "approve")
        self.assertNotEqual(self.engine.advance(run)["phase"], "design")

    def test_restart_requests_fresh_answers_but_resume_keeps_the_session(self):
        repo, _ = self.prepare_git("data")
        driver = self.root / "driver.py"
        driver.write_text(DRIVER.replace('{"plan": plan}', '{"plan": {"schema": 2, "slices": plan["slices"][:1]}}'),
                          encoding="utf-8")
        adapter = {"kind": "command", "command": ["{python}", str(driver), str(self.root)]}
        settings = parse_pipeline_config({
            "schema": 2, "repositories": {"data": {"repo": str(repo), "test_base": "staging"}},
            "planner": adapter, "executor": {"kind": "structured", "driver": adapter},
            "slice_verifier": {"kind": "command", "command": [
                "{python}", "-c", "from pathlib import Path; assert Path('catalog.txt').is_file()",
            ]},
            "checks": {name: adapter for name in ("build_check", "deploy_check", "acceptance")},
            "workflow": {"delegate": ["freeze_plan", "prepare_test_request"], "slice_sop": [
                *DEFAULT_SOP[:-1], {"id": "review", "kind": "manual"}, DEFAULT_SOP[-1],
            ]},
        }, self.root / "delivery.json", self.store.root)
        run = self.engine.create_full(settings, "Catalog", "Review catalog")
        self.engine.advance(run)
        self.answer(run, "design-review", "approve")
        self.engine.advance(run)
        first, = self.open_cards(run)
        self.answer(run, "locale", "en")
        self.engine.advance(run)
        self.answer(run, "review", "retry")
        state = self.engine.advance(run)
        second, = self.open_cards(run)
        self.assertEqual(second["question"], "locale")
        self.assertNotEqual(first["execution"], second["execution"])
        self.assertEqual(state["decisions"][first["id"]]["answer"]["option"], "en")
        self.answer(run, "locale", "en")
        self.engine.advance(run)
        self.answer(run, "review", "approve")
        self.assertEqual(self.engine.advance(run)["phase"], "test_merge")

    def test_two_real_repositories_with_structured_adapters_and_version_gates(self):
        fixtures = {repo: self.prepare_git(repo) for repo in ("app", "data")}
        driver = self.root / "driver.py"
        driver.write_text(DRIVER, encoding="utf-8")
        adapter = {"kind": "command", "command": ["{python}", str(driver), str(self.root)]}
        settings = parse_pipeline_config({
            "schema": 2,
            "repositories": {repo: {"repo": str(path), "test_base": "staging"} for repo, (path, _) in fixtures.items()},
            "planner": adapter,
            "executor": {"kind": "structured", "driver": adapter},
            "slice_verifier": {"kind": "command", "command": [
                sys.executable, "-c", "from pathlib import Path; assert list(Path('.').glob('*.txt'))",
            ]},
            "checks": {name: adapter for name in ("build_check", "deploy_check", "acceptance")},
            "workflow": {
                "delegate": ["freeze_plan", "prepare_test_request", "prepare_release_request"], "patrol": adapter,
            },
        }, self.root / "delivery.json", self.store.root)
        run = self.engine.create_full(settings, "Build the fictional guide", "Two real local repositories")
        self.assertEqual(self.engine.advance(run)["phase"], "design")
        self.answer(run, "design-review", "approve")
        self.assertEqual(self.engine.advance(run)["phase"], "build")
        waiting = self.store.get(run)
        job = waiting["jobs"]["catalog--data"]
        self.assertEqual(job["status"], "waiting")
        self.assertEqual(job["session"], "fixture-session")
        self.answer(run, "locale", "en")
        self.engine = engine_for(Store(self.store.root), run)
        integrated = self.engine.advance(run)
        self.assertEqual(integrated["phase"], "test_merge", integrated["operation"])
        completed_job = integrated["jobs"]["catalog--data"]
        self.assertEqual(completed_job["execution_id"], job["execution_id"])
        self.assertEqual(completed_job["steps"]["commit"]["identity"]["commit"], completed_job["commit"])
        self.answer(run, "test-merge", "approve")
        self.assertEqual(self.engine.advance(run)["operation"]["status"], "external")
        self.assertEqual(self.engine.advance(run)["operation"]["status"], "waiting")
        self.answer(run, "build-message", "seen")
        (self.root / "build-ready").touch()
        (self.root / "stale-deploy").touch()
        blocked = self.engine.advance(run)
        self.assertEqual(blocked["phase"], "deploy_check")
        self.assertIn("exact candidate", blocked["operation"]["error"])
        (self.root / "stale-deploy").unlink()
        self.engine.retry(run)
        self.assertEqual(self.engine.advance(run)["phase"], "acceptance")
        self.answer(run, "guide-case", "defer", "Waiting for the acceptance fixture to pass")
        deferred = self.engine.advance(run)
        self.assertEqual(deferred["ledger"]["guide-case"]["status"], "deferred")
        self.assertEqual(deferred["requests"]["release"], {})
        (self.root / "fixed").touch()
        self.answer(run, "guide-case", "retry")
        self.assertEqual(self.engine.advance(run)["phase"], "release_merge")
        self.answer(run, "release-merge", "approve")
        self.engine.advance(run)
        self.answer(run, "production-signoff", "approve", "Validated release in the local fixture")
        final = self.engine.advance(run)
        self.assertEqual(final["phase"], "complete")
        for repo, (source, baseline) in fixtures.items():
            sha = final["candidates"][repo]["commit"]
            path = Path(final["candidates"][repo]["workspace"])
            self.assertEqual(git(path, "rev-parse", "HEAD"), sha)
            self.assertEqual(final["stage_evidence"]["acceptance"]["versions"][repo], sha)
            self.assertEqual(git(source, "rev-parse", "HEAD"), baseline)
            self.assertEqual(git(source, "status", "--porcelain"), "")

    def test_full_scaffold_runs_a_file_planner_and_waits_for_real_evidence(self):
        setup = self.root / "scaffold"
        cli = [sys.executable, "-m", "delivery_orchestrator", "--state-dir", str(self.store.root)]
        result = subprocess.run(cli + ["init", str(setup), "--full"], capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((setup / "outline.md").is_file())
        config_file = setup / "delivery.json"
        config = json.loads(config_file.read_text(encoding="utf-8"))
        for repo in config["repositories"]:
            config["repositories"][repo]["repo"] = str(self.prepare_git(repo)[0])
        config["executor"] = {"kind": "command", "command": ["{python}", "-c", "pass"]}
        config["slice_verifier"] = {"kind": "command", "command": ["{python}", "-c", "pass"]}
        config_file.write_text(json.dumps(config), encoding="utf-8")
        result = subprocess.run(cli + ["run", "--config", str(config_file), "--requirement", str(setup / "requirement.md"),
                                       "--title", "Review from local files"], capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        state = json.loads(result.stdout)
        self.assertEqual(state["phase"], "design")
        self.assertIn("Technical design", state["design"]["content"])
        effective = self.store.get(state["id"])["settings"]["checks"]["build_check"]
        evidence = {"status": "passed", "versions": {"app": "candidate"}}
        initial = run_stage(effective, evidence, setup)
        self.assertEqual(initial["status"], "waiting")
        (setup / "evidence" / "build_check.json").write_text(json.dumps(evidence), encoding="utf-8")
        self.assertEqual(run_stage(effective, evidence, setup), evidence)

    def test_invalid_cross_repository_plan(self):
        plan = {"schema": 2, "slices": [
            {"id": "loop", "task": "Invalid", "needs": ["loop"],
             "targets": [{"repository": "app", "scopes": ["src"]}]},
        ]}
        with self.assertRaisesRegex(DeliveryError, "cycle"):
            parse_delivery_plan(plan, {"app": {}})
