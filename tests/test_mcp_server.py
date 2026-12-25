"""Exercise the MCP transport against the real cockpit CLI without model calls."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from delivery_orchestrator.adapters import git
from delivery_orchestrator.mcp_server import MAX_LINE, Session
from delivery_orchestrator.store import Store


ROOT = Path(__file__).resolve().parents[1]


def request(method, params=None, key=1):
    msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if key is not None:
        msg["id"] = key
    return msg


INIT = request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                              "clientInfo": {"name": "fixture", "version": "1"}})
READY = request("notifications/initialized", key=None)


class MCPTests(unittest.TestCase):
    def test_protocol_and_argument_boundaries(self):
        session = Session(None)
        self.assertIn("error", session.handle(request("tools/list")))
        self.assertEqual(session.handle(INIT)["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(session.handle(request("ping"))["result"], {})
        self.assertIn("error", session.handle(request("tools/list")))
        self.assertIsNone(session.handle(READY))
        tools = session.handle(request("tools/list"))["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["register_iteration", "iteration_status"])
        args = {"title": "private", "requirement": "private"}
        with patch("delivery_orchestrator.mcp_server.cockpit") as cli:
            for name, values in (
                ("register_iteration", {**args, "config": "private.json"}),
                ("register_iteration", {**args, "title": "x" * 151}),
                ("register_iteration", {**args, "requirement": " "}),
                ("register_iteration", {**args, "requirement": "x" * 65537}),
                ("iteration_status", {"id": "--ui"}),
                ("iteration_status", {"id": "a" * 16, "state_dir": "private"}),
            ):
                reply = session.handle(request("tools/call", {"name": name, "arguments": values}))
                self.assertTrue(reply["result"]["isError"])
                self.assertNotIn("private", str(reply))
            for name in ("approve", "run", "serve", "publish"):
                reply = session.handle(request("tools/call", {"name": name, "arguments": args}))
                self.assertEqual(reply["error"]["code"], -32602)
            notify = request("tools/call", {"name": "register_iteration", "arguments": args}, None)
            self.assertIsNone(session.handle(notify))
            cli.assert_not_called()

    def test_stdio_register_and_status_in_temporary_repository(self):
        with tempfile.TemporaryDirectory(prefix="mcp fixture ") as directory:
            root = Path(directory)
            state_dir, repo, marker = root / "state", root / "repo", root / "tool-ran"
            self.enterContext(patch.dict(os.environ, {
                "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": str(root / "empty"), "GIT_CONFIG_COUNT": "0",
            }))
            repo.mkdir()
            git(repo, "init", "-b", "main")
            git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                "commit", "--allow-empty", "-m", "base")
            sentinel = {"kind": "command", "command": [
                "{python}", "-c", f"from pathlib import Path; Path({str(marker)!r}).touch()",
            ]}
            (root / "delivery.json").write_text(json.dumps({
                "schema": 1, "repo": "repo", "executor": sentinel, "verifier": sentinel,
            }), encoding="utf-8")
            (root / "plan.json").write_text(json.dumps({
                "schema": 1, "slices": [{"id": "first", "task": "private task", "scopes": ["src"]}],
            }), encoding="utf-8")

            def invoke(name, args):
                messages = (INIT, READY, request("tools/call", {"name": name, "arguments": args}, "tool"))
                wire = b"invalid\n" + b"x" * (MAX_LINE + 1) + b"\n"
                wire += b"".join((json.dumps(m, ensure_ascii=False) + "\n").encode() for m in messages)
                p = subprocess.run([sys.executable, str(ROOT / "delivery_orchestrator/mcp_server.py"),
                                    "--state-dir", "state", "--config", "delivery.json", "--plan", "plan.json"],
                                   cwd=root, input=wire, capture_output=True, timeout=30, check=True)
                parse, large, init, response = [json.loads(line) for line in p.stdout.splitlines()]
                self.assertEqual(parse["error"]["code"], -32700)
                self.assertEqual(large["error"]["code"], -32600)
                self.assertEqual(init["result"]["capabilities"], {"tools": {}})
                self.assertEqual(response["id"], "tool")
                self.assertNotIn("private", str(response))
                self.assertNotIn("mcp fixture", str(response))
                return response["result"]

            args = {"title": "--ui", "requirement": "已确认\nprivate requirement"}
            saved = invoke("register_iteration", args)
            self.assertFalse(saved["isError"], saved)
            brief = json.loads(saved["content"][0]["text"])
            self.assertEqual(brief["phase"], "plan_review")
            self.assertEqual(brief["jobs"], {"pending": 1})
            self.assertEqual(invoke("iteration_status", {"id": brief["id"]}), saved)
            self.assertTrue(invoke("iteration_status", {"id": "0" * 16})["isError"])
            stored = Store(state_dir).get(brief["id"])
            self.assertEqual(stored["requirement"], args["requirement"])
            self.assertEqual(stored["title"], "--ui")
            self.assertFalse(marker.exists())
            self.assertEqual(git(repo, "status", "--porcelain"), "")
