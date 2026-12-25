import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from delivery_orchestrator.adapters import GitWorkspace, git
from delivery_orchestrator.contracts import DeliveryError, parse_config
from delivery_orchestrator.pipeline_contracts import parse_pipeline_config
from delivery_orchestrator.pipeline_scaffold import scaffold_full
from delivery_orchestrator.pipeline_tools import ProjectWorkspace
from delivery_orchestrator.store import Store


class ConfigGuidanceTest(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix="config guidance ")
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.location = self.root / "setup" / "delivery.json"
        self.state = self.root / "state"
        self.command = {"kind": "command", "command": ["{python}", "-m", "unittest"]}
        self.full = scaffold_full()["delivery.json"]

    def test_empty_verifier_identifies_the_template_field_before_loading_tools(self):
        basic = {"schema": 1, "repo": "../app", "executor": {"kind": "command", "command": ["missing-tool"]},
                 "verifier": {"kind": "command", "command": []}}
        with self.assertRaisesRegex(DeliveryError, r"verifier\.command.*unittest"):
            parse_config(basic, self.location)
        with self.assertRaisesRegex(DeliveryError, r"slice_verifier\.command.*unittest"):
            parse_pipeline_config(self.full, self.location, self.state)

    def test_only_effective_commands_are_checked_and_arguments_stay_private(self):
        self.full["repositories"] = {"app": {"repo": "../app", "verifier": self.command}}
        parse_pipeline_config(self.full, self.location, self.state)
        for field in ("executor", "verifier"):
            with self.subTest(field=field):
                repo = self.full["repositories"]["app"]
                repo[field] = {"kind": "command", "command": ["private-argument", ""]}
                with self.assertRaises(DeliveryError) as failure:
                    parse_pipeline_config(self.full, self.location, self.state)
                self.assertIn(f"repositories.app.{field}.command", str(failure.exception))
                self.assertNotIn("private-argument", str(failure.exception))
                repo[field] = self.command

    def test_all_local_branches_are_checked_before_any_clone(self):
        env = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_COUNT": "0",
               "GIT_CONFIG_GLOBAL": str(self.root / "empty.gitconfig")}
        self.full.update(executor=self.command, slice_verifier=self.command)
        workspace = ProjectWorkspace(Store(self.state), self.state / "iteration")
        with patch.dict(os.environ, env):
            for name, entry in self.full["repositories"].items():
                repo = self.root / name
                repo.mkdir()
                git(repo, "init", "-b", "main")
                git(repo, "config", "user.name", "Fixture")
                git(repo, "config", "user.email", "fixture@example.invalid")
                git(repo, "commit", "--allow-empty", "-m", "Baseline")
                entry.update(repo=f"../{name}", test_base="main")
            data = self.root / "data"
            git(data, "update-ref", "refs/remotes/origin/staging", "HEAD")
            git(data, "branch", "staging/child")
            for field in ("base", "test_base", "release_base"):
                with self.subTest(field=field):
                    entry = self.full["repositories"]["data"]
                    entry[field] = "staging"
                    settings = parse_pipeline_config(self.full, self.location, self.state)
                    with patch.object(GitWorkspace, "clone") as clone, self.assertRaises(DeliveryError) as failure:
                        workspace.prepare_repositories(settings)
                    clone.assert_not_called()
                    message = str(failure.exception)
                    self.assertIn(f"repositories.data.{field}", message)
                    self.assertIn("staging", message)
                    self.assertIn("git branch --list", message)
                    self.assertNotIn(str(self.root), message)
                    entry[field] = "main"

    def test_git_read_errors_are_not_reported_as_missing_branches(self):
        with patch("delivery_orchestrator.adapters.git", side_effect=DeliveryError("Cannot start git")):
            with self.assertRaisesRegex(DeliveryError, "^Cannot start git$"):
                GitWorkspace(self.state).setup({"repo": str(self.root), "base": "main"})


if __name__ == "__main__":
    unittest.main()
