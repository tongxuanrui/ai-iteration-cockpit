"""No CLI, network or model credentials are needed for these tests."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

from delivery_orchestrator.adapters import load_adapter
from delivery_orchestrator.agent_cli import PROVIDERS, check_result, flags, preset, probe
from delivery_orchestrator.contracts import DeliveryError, SliceRequest


ROOT = Path(__file__).resolve().parents[1]
SUCCESS = {"type": "result", "subtype": "success", "is_error": False, "result": "done"}


class AgentCliTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="agent cli ")))
        self.request = SliceRequest("iteration", "slice", "只改指定文件", "补交发票", ("order.json",),
                                    self.directory, {"project": "api"}, "设计内容", "abc")

    def test_init_presets_in_both_modes_and_default_unchanged(self):
        schema = json.loads((ROOT / "spec/config.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["$defs"]["agent"]["properties"]["provider"]["enum"], list(PROVIDERS))
        for provider in (*PROVIDERS, None):
            for full in (False, True):
                with self.subTest(provider=provider, full=full):
                    target = self.directory / f"{provider}-{full}"
                    args = [sys.executable, "-m", "delivery_orchestrator", "init", str(target)]
                    if full:
                        args.append("--full")
                    if provider:
                        args.extend(["--agent", provider])
                    subprocess.run(args, cwd=ROOT, check=True, capture_output=True, timeout=15)
                    cfg = json.loads((target / "delivery.json").read_text(encoding="utf-8"))
                    self.assertEqual(cfg["schema"], 2 if full else 1)
                    if provider:
                        self.assertEqual(cfg["executor"], preset(provider))
                    else:
                        self.assertEqual(cfg["executor"]["kind"], "command")
                        self.assertEqual(cfg["executor"]["command"][0], "codex")
                    self.assertEqual(cfg["slice_verifier" if full else "verifier"]["command"], [])

    def test_uses_stdin_and_checkout_with_no_shell_interpolation(self):
        fake = self.directory / "sample agent.py"
        fake.write_text("""
import json, sys
from pathlib import Path
prompt = sys.stdin.buffer.read().decode("utf-8")
Path("observed.json").write_text(json.dumps([sys.argv[1:], prompt]))
if sys.argv[1] == "exec":
    print('{"type":"turn.started"}')
    print('{"type":"turn.completed"}')
elif "--policy" in sys.argv:
    policy = Path(sys.argv[sys.argv.index("--policy") + 1])
    Path("observed.toml").write_bytes(policy.read_bytes())
    print('{"type":"tool_use","tool_id":"call"}')
    print('{"type":"tool_result","status":"success","tool_id":"call"}')
    print('{"type":"result","status":"success"}')
else:
    print('{"type":"result","subtype":"success","is_error":false,"result":"ok"}')
""", encoding="utf-8")
        for provider in PROVIDERS:
            with self.subTest(provider=provider):
                config = {**preset(provider), "launcher": ["{python}", str(fake)]}
                load_adapter("executor", config).execute(self.request)
                args, prompt = json.loads((self.directory / "observed.json").read_text())
                for expected in ("只改指定文件", "补交发票", "order.json", "设计内容", "abc", '"project": "api"'):
                    self.assertIn(expected, prompt)
                    self.assertNotIn(expected, " ".join(args))
                if provider == "codex":
                    self.assertEqual(args, ["exec", "--sandbox", "workspace-write", "--ephemeral", "--json", "-"])
                elif provider in ("qwen", "gemini"):
                    self.assertNotIn("--skip-trust", args)
                    self.assertNotIn("yolo", args)
                    self.assertEqual(args[args.index("--output-format") + 1], "stream-json")
                    mode = args[args.index("--approval-mode") + 1]
                    if provider == "qwen":
                        self.assertEqual(mode, "auto-edit")
                        self.assertIn("run_shell_command", args[args.index("--exclude-tools") + 1].split(","))
                    else:
                        self.assertEqual(mode, "auto_edit")
                        self.assertFalse(Path(args[args.index("--policy") + 1]).exists())
                        policy = tomllib.loads((self.directory / "observed.toml").read_text())
                        self.assertEqual(policy["rule"][0]["decision"], "deny")
                        self.assertIn("run_shell_command", policy["rule"][0]["toolName"])
                else:
                    self.assertIn("--strict-mcp-config", args)
                    self.assertEqual(args[args.index("--tools") + 1], "Read,Glob,Grep,Edit,Write")
                    self.assertNotIn("--dangerously-skip-permissions", args)
                    self.assertEqual(args[args.index("--output-format") + 1], "json")

    def test_qwen_and_gemini_require_clean_streams_and_final_success(self):
        qwen_tool = {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "call", "is_error": True}
        ]}}
        for provider, success, failed in [
            ("qwen", {**SUCCESS, "terminal_reason": "completed"}, qwen_tool),
            ("gemini", {"type": "result", "status": "success"}, {"type": "tool_result", "status": "error"}),
        ]:
            final = json.dumps(success)
            check_result(provider, '{"type":"init"}\n\n' + final + '\n')
            if provider == "qwen":
                tool = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "call"}]}}
                reply = {"type": "user", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": "call", "is_error": False}
                ]}}
            else:
                tool = {"type": "tool_use", "tool_id": "call"}
                reply = {"type": "tool_result", "tool_id": "call", "status": "success"}
            check_result(provider, json.dumps(tool) + '\n' + json.dumps(reply) + '\n' + final)
            with self.assertRaisesRegex(DeliveryError, "unfinished"):
                check_result(provider, json.dumps(tool) + '\n' + final)
            for data in (final + '\n' + final, '{"type":"init"}', '{"type":"error"}\n' + final,
                         json.dumps(failed) + '\n' + final, '{"type":"result"}\n' + final,
                         json.dumps({**success, "error": "private"}), 'private\n' + final):
                with self.assertRaises(DeliveryError) as err:
                    check_result(provider, data)
                self.assertNotIn("private", str(err.exception))
        for reason in ("cancelled", "max_turns"):
            with self.assertRaises(DeliveryError):
                check_result("qwen", json.dumps({**SUCCESS, "terminal_reason": reason}))

    def test_gemini_errors_identify_untrusted_directory_and_runtime_crash(self):
        executor = load_adapter("executor", {**preset("gemini"), "launcher": ["{python}"]})
        for code, hint in ((55, "folder trust"), (3221226505, "Node.js version")):
            with patch("delivery_orchestrator.agent_cli.process",
                       side_effect=DeliveryError(f"node.exe exited with code {code}")):
                with self.assertRaisesRegex(DeliveryError, hint):
                    executor.execute(self.request)

    def test_tencent_transcript_requires_completed_tool_calls(self):
        edit = {"type": "function_call_result", "name": "Edit", "status": "completed"}
        check_result("codebuddy", json.dumps([edit, SUCCESS]))
        for invalid in ([{**edit, "status": "incomplete"}, SUCCESS], [edit], [SUCCESS, SUCCESS],
                        [None, SUCCESS], [], [{"type": "error"}, SUCCESS], [edit, {**SUCCESS, "is_error": True}]):
            with self.assertRaises(DeliveryError):
                check_result("codebuddy", json.dumps(invalid))

    def test_incomplete_and_failed_responses_do_not_disclose_transcript(self):
        for provider in ("claude", "codebuddy"):
            for result in (None, {}, {**SUCCESS, "is_error": 0}, {**SUCCESS, "subtype": "error_max_turns"},
                           {**SUCCESS, "permission_denials": ["private"]}, {**SUCCESS, "errors": ["private"]}):
                with self.assertRaises(DeliveryError) as err:
                    check_result(provider, json.dumps(result))
                self.assertNotIn("private", str(err.exception))
        for provider in PROVIDERS:
            for result in ("", "private", "[]", '{"type":"result"'):
                with self.assertRaises(DeliveryError) as err:
                    check_result(provider, result)
                self.assertNotIn("private", str(err.exception))
        for output in ('{"type":"turn.started"}', '{"type":"turn.failed"}\n{"type":"turn.completed"}',
                       '{"type":"turn.completed"}\n{"type":"error"}', '{"type":"turn.completed","error":"private"}'):
            with self.assertRaises(DeliveryError):
                check_result("codex", output)

    def test_failed_patch_cannot_be_hidden_by_a_completed_turn(self):
        for status in ("failed", "declined"):
            event = {"type": "item.completed", "item": {"type": "file_change", "status": status}}
            with self.assertRaisesRegex(DeliveryError, "workspace permissions"):
                check_result("codex", json.dumps(event) + '\n{"type":"turn.completed"}')

    def test_exit_code_and_timeout_override_success_output(self):
        cfg = {**preset("codebuddy"), "launcher": ["{python}", "-c", "pass"], "timeout_seconds": 7}
        exe = load_adapter("executor", cfg)
        denied = subprocess.CompletedProcess([], 2, stdout=json.dumps(SUCCESS), stderr="private")
        with patch("delivery_orchestrator.adapters.subprocess.run", return_value=denied) as run:
            with self.assertRaisesRegex(DeliveryError, "exited with code 2") as err:
                exe.execute(self.request)
            self.assertNotIn("private", str(err.exception))
            self.assertEqual(run.call_args.kwargs["timeout"], 7)
            run.side_effect = subprocess.TimeoutExpired(["tool"], 7)
            with self.assertRaisesRegex(DeliveryError, "timed out"):
                exe.execute(self.request)

    def test_rejects_unknown_agent_or_options_and_other_roles(self):
        for update in ({"provider": "unknown"}, {"provider": []}, {"timeout_seconds": False},
                       {"launcher": []}, {"launcher": "shell string"}, {"command": ["extra"]}):
            with self.assertRaises(DeliveryError):
                load_adapter("executor", {**preset("codebuddy"), **update})
        for role in ("publisher", "verifier"):
            with self.assertRaises(DeliveryError):
                load_adapter(role, preset("codebuddy"))

    def test_probe_only_checks_version_and_flags(self):
        with patch("delivery_orchestrator.agent_cli.default_launcher", return_value=["{python}"]), \
             patch("delivery_orchestrator.agent_cli.process") as process:
            process.side_effect = ["2.0", " ".join(flags("codebuddy"))]
            result = probe("codebuddy")
            self.assertFalse(result["model_run"])
            self.assertEqual(result["authentication"], "not checked")
            self.assertEqual([c.args[0][-1] for c in process.call_args_list], ["--version", "--help"])
            process.side_effect = ["2.0", "--help"]
            with self.assertRaisesRegex(DeliveryError, "--tools"):
                probe("codebuddy")

    @unittest.skipUnless(os.name == "nt", "Windows npm installation")
    def test_windows_local_npm_entry_without_batch_shell(self):
        modules = self.directory / "node_modules"
        location = modules / ".bin"
        location.mkdir(parents=True)
        node = location / "node.exe"
        node.touch()
        with patch.dict(os.environ, {"PATH": str(location), "PATHEXT": ".CMD;.EXE"}):
            for provider, path in (
                ("codebuddy", "@tencent-ai/codebuddy-code/bin/codebuddy"),
                ("qwen", "@qwen-code/qwen-code/cli-entry.js"),
                ("gemini", "@google/gemini-cli/bundle/gemini.js"),
            ):
                (location / f"{provider}.cmd").touch()
                entry = modules / path
                entry.parent.mkdir(parents=True)
                entry.touch()
                self.assertEqual(load_adapter("executor", preset(provider)).launcher, [str(node), str(entry)])
