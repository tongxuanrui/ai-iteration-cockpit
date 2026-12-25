"""The tutorial must exercise the approved files, even if a local test copy changes."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "return-intake"
spec = importlib.util.spec_from_file_location("return_intake_adapter", EXAMPLE / "adapter.py")
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


class IntakeTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {
            "GIT_CONFIG_GLOBAL": str(root / "empty.gitconfig"), "GIT_CONFIG_COUNT": "0", "GIT_CONFIG_NOSYSTEM": "1",
        }))
        self.app = root / "candidate"
        self.app.mkdir()
        self.staging = root / "test-environment"
        for name in (*adapter.EDITABLE, "scenario.py"):
            (self.app / name).write_bytes(b"version = 1\n")
        (self.app / "test_returns.py").write_bytes(
            b"import unittest\nclass Sample(unittest.TestCase):\n    def test_sample(self):\n        pass\n"
        )
        for args in [
            ["init", "-q"], ["add", "."],
            ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture"],
        ]:
            adapter.git(*args, cwd=self.app)
        self.head = adapter.git("rev-parse", "HEAD", cwd=self.app)
        original = subprocess.check_output

        def status(argv, **kwargs):
            if "delivery_orchestrator" in argv:
                return json.dumps({"candidates": {"app": {"workspace": str(self.app)}}})
            return original(argv, **kwargs)

        self.enterContext(patch.object(subprocess, "check_output", side_effect=status))
        self.enterContext(patch.object(adapter, "CASES", {"sample": "Sample.test_sample"}))

    def check(self, phase):
        return adapter.check_candidate({
            "phase": phase, "identity": {"iteration": "local"}, "versions": {"app": self.head},
        }, self.app.parent, self.staging)

    def test_test_copy_must_match_commit_even_when_marker_is_correct(self):
        self.check("deploy_check")
        self.assertEqual(self.check("acceptance")["status"], "passed")
        for name in ("receipts.py", "matching.py", "test_returns.py", "scenario.py"):
            with self.subTest(file=name):
                self.check("deploy_check")
                with (self.staging / name).open("ab") as stream:
                    stream.write(b"version = 2\n")
                with self.assertRaisesRegex(ValueError, name):
                    self.check("acceptance")

    def test_dirty_candidate_cannot_be_deployed_as_the_reviewed_revision(self):
        (self.app / "receipts.py").write_bytes(b"version = 2\n")
        with self.assertRaisesRegex(ValueError, "receipts.py"):
            self.check("deploy_check")
        self.assertFalse((self.staging / "candidate.txt").exists())
