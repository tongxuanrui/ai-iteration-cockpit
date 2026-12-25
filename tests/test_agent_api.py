"""Boundaries for agent-supplied plans and edits. No external services required."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

from delivery_orchestrator.adapters import git, load_adapter
from delivery_orchestrator.agent_adp import adp_body, adp_result
from delivery_orchestrator.agent_api import MAX_BYTES, api_template, check_api, response_object
from delivery_orchestrator.agent_http import PRESETS
from delivery_orchestrator.contracts import DeliveryError, SliceRequest
from delivery_orchestrator.pipeline import PipelineEngine
from delivery_orchestrator.pipeline_contracts import parse_pipeline_config, structured
from delivery_orchestrator.store import Store
from delivery_orchestrator.pipeline_tools import run_stage


def tencent_reply(content):
    response = {
        "Role": "assistant", "Status": "success",
        "Messages": [
            {"Type": "thinking", "Contents": [{"Type": "text", "Text": "ignore"}]},
            {"Type": "reply", "Status": "success", "Contents": [{"Type": "text", "Text": content}]},
        ],
    }
    data = json.dumps({"Type": "response.completed", "Response": response})
    return ('event: text.delta\ndata: {"Type":"text.delta","Text":"partial"}\n\n'
            f'event: response.completed\ndata: {data}\n\nevent: done\ndata: [DONE]\n\n').encode()


class AgentApiTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.file = self.root / "app.txt"
        self.file.write_bytes("原始内容".encode())
        (self.root / "other.txt").write_bytes(b"private")
        self.config = dict(kind="agent-api", provider="openai-compatible", model="test-model",
                           endpoint="http://127.0.0.1:1/v1/chat/completions", api_key_env="",
                           files=["app.txt", "new.txt", "other.txt"])
        self.request = SliceRequest("it", "sl", "modify", "confirmed", ("app.txt", "new.txt"),
                                    self.root, {"project": "app"}, "approved design", "abc")
        self.call = self.enterContext(patch("delivery_orchestrator.agent_api.AgentClient.complete"))

    def execute(self):
        load_adapter("executor", self.config).execute(self.request)

    def test_only_explicit_files_inside_scope_are_shared(self):
        self.call.return_value = json.dumps({"files": {"app.txt": "new", "new.txt": "added"}})
        self.execute()
        sent = self.call.call_args.args[0]
        self.assertEqual(json.loads(sent.splitlines()[-1])["files"], {"app.txt": "原始内容", "new.txt": None})
        self.assertIn("approved design", sent)
        for omitted in ("private", "other.txt", self.root.name):
            self.assertNotIn(omitted, sent)
        self.assertEqual(self.file.read_bytes(), b"new")
        self.assertEqual((self.root / "new.txt").read_bytes(), b"added")

    def test_rejects_bad_responses_before_any_change(self):
        for invalid in ({"files": {}}, {"files": {"app.txt": None}}, {"files": {"app.txt": "原始内容"}},
                        {"files": {"app.txt": "changed", "other.txt": "forbidden"}},
                        {"files": {"app.txt": "changed", "../escape": "forbidden"}},
                        {"files": {"app.txt": "changed"}, "command": "ignored"},
                        {"files": {"app.txt": "\0binary"}}, {"files": {"app.txt": "x" * (MAX_BYTES + 1)}}):
            self.call.return_value = json.dumps(invalid)
            with self.assertRaises(DeliveryError):
                self.execute()
            self.assertEqual(self.file.read_bytes(), "原始内容".encode())
        for raw in ('{"k":"a","k":"b"}', '[]', '~~~json\n{}\n~~~', '{"x":NaN}', '{"x":"\\udfff"}'):
            with self.assertRaises(DeliveryError):
                response_object(raw)

    def test_no_request_for_unsafe_files_or_unapproved_tasks(self):
        for files in ([], ["../x"], ["C:/x"], ["dir\\x"], [".GIT/config"], ["file:key"],
                      [".env.local"], ["x.pem"], ["NUL.txt"], ["dir./config"], ["a", "A"], ["other.txt"]):
            self.config["files"] = files
            with self.assertRaises(DeliveryError):
                self.execute()
        self.config["files"] = ["app.txt"]
        for raw in (b"\x00a", b"\xff", b"x" * (MAX_BYTES + 1)):
            self.file.write_bytes(raw)
            with self.assertRaises(DeliveryError):
                self.execute()
        self.call.assert_not_called()

    def test_link_to_unapproved_content_is_never_sent(self):
        self.file.unlink()
        try:
            self.file.hardlink_to(self.root / "other.txt")
        except OSError:
            self.skipTest("Hard links unavailable")
        with self.assertRaises(DeliveryError):
            self.execute()
        self.call.assert_not_called()

    def test_rejects_workspace_change_during_request(self):
        def changed(_):
            self.file.write_bytes(b"concurrent change")
            return '{"files":{"app.txt":"agent"}}'

        self.call.side_effect = changed
        with self.assertRaisesRegex(DeliveryError, "Workspace changed"):
            self.execute()
        self.assertEqual(self.file.read_bytes(), b"concurrent change")

    def test_cannot_use_coding_api_to_verify_approve_or_publish(self):
        for role in ("verifier", "publisher"):
            with self.assertRaises(DeliveryError):
                load_adapter(role, self.config)
        for role in ("build_check", "acceptance", "workflow.patrol", "executor.driver"):
            with self.assertRaises(DeliveryError):
                structured(self.config, role)
            with self.assertRaises(DeliveryError):
                run_stage(self.config, {"phase": role}, self.root)
        with self.assertRaises(DeliveryError):
            load_adapter("executor", {**self.config, "api_key": "private"})
        self.call.assert_not_called()

    def test_check_api_never_uses_project_content_or_credentials_in_a_prompt(self):
        cfg = {**self.config, "api_key_env": "COCKPIT_UNIT_TEST_KEY"}
        with patch.dict(os.environ, COCKPIT_UNIT_TEST_KEY=""):
            with self.assertRaises(DeliveryError):
                check_api(cfg, editing=True, live=False)
        with patch.dict(os.environ, COCKPIT_UNIT_TEST_KEY="sentinel-key"):
            check_api(cfg, editing=True, live=False)
            self.call.assert_not_called()
            self.call.return_value = '{"ready":true}'
            result = check_api(cfg, editing=True, live=True)
            self.assertEqual(result["api_response"], "verified")
            for private in ("sentinel-key", "原始内容", "app.txt", "approved design"):
                self.assertNotIn(private, str(self.call.call_args) + str(result))
            self.call.return_value = '{"ready":"true"}'
            with self.assertRaises(DeliveryError):
                check_api(cfg, editing=True, live=True)

    def test_preset_templates_are_isolated(self):
        for name in PRESETS:
            self.assertEqual(api_template(name, editing=True)["files"], [])
            self.assertNotIn("files", api_template(name, editing=False))

    def test_tencent_snapshot_requires_final_reply_and_stream_end(self):
        request = adp_body("job", "fake")
        self.assertNotEqual(request["ConversationId"], adp_body("job", "fake")["ConversationId"])
        self.assertEqual(request["Contents"], [{"Type": "text", "Text": "job"}])
        valid = tencent_reply("result")
        self.assertEqual(adp_result(valid.replace(b"\n", b"\r\n")), "result")
        for invalid in (valid.split(b"event: done")[0], valid + valid, valid.replace(b"success", b"failed"),
                        valid.replace(b"assistant", b"user"), valid.replace(b"reply", b"thinking"),
                        b'data: {"Type":"error","Error":"secret"}\n\n' + valid, b'data: [DONE]\n\n'):
            with self.assertRaises(DeliveryError) as error:
                adp_result(invalid)
            self.assertNotIn("secret", str(error.exception))


class MultiProviderTests(unittest.TestCase):
    """Real Git + model replies served on loopback. No account or production delivery."""

    def test_qwen_plans_and_adp_edits_then_independent_verification(self):
        events = []

        class Endpoint(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/qwen":
                    prompt = body["messages"][0]["content"]
                    context = json.loads(prompt.rsplit("\n", 1)[1])
                    events.append((self.path, self.headers.get("Authorization"), context))
                    result = {
                        "outline": {"content": "补交发票"},
                        "design": {"content": "由原审批人处理"},
                        "plan": {"plan": {"schema": 2, "slices": [{
                            "id": "route", "task": "Update the routing rule",
                            "targets": [{"repository": "expense", "scopes": ["routing.json"]}],
                        }]}},
                    }[context["phase"]]
                    data = json.dumps({"choices": [{"message": {"content": json.dumps(result)},
                                                    "finish_reason": "stop"}]}).encode()
                elif self.path == "/adp":
                    prompt = body["Contents"][0]["Text"]
                    context = json.loads(prompt.rsplit("\n", 1)[1])
                    events.append((self.path, body["AppKey"], context))
                    answer = {"ready": True} if "test" in context else {"files": {"routing.json": '{"owner":"original"}'}}
                    data = tencent_reply(json.dumps(answer))
                else:
                    return self.send_error(404)
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="api workflow ")))
        self.enterContext(patch.dict(os.environ, {
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_COUNT": "0", "GIT_CONFIG_GLOBAL": str(root / "empty"),
            "DASHSCOPE_API_KEY": "dummy-planner", "TENCENT_ADP_APP_KEY": "dummy-editor",
        }))
        httpd = self.enterContext(HTTPServer(("127.0.0.1", 0), Endpoint))
        thread = Thread(target=httpd.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(httpd.shutdown)
        url = f"http://127.0.0.1:{httpd.server_port}"
        repo = root / "expense"
        repo.mkdir()
        git(repo, "init", "-b", "main")
        (repo / "routing.json").write_bytes(b'{"owner":"any"}')
        git(repo, "add", "routing.json")
        git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "initial")
        setup = root / "setup"
        cli = [sys.executable, "-B", "-m", "delivery_orchestrator"]
        cwd = Path(__file__).resolve().parents[1]
        subprocess.run([*cli, "init", str(setup), "--full", "--planner-api", "qwen",
                        "--agent-api", "tencent-adp"], cwd=cwd, check=True, capture_output=True, timeout=15)
        config = setup / "delivery.json"
        doc = json.loads(config.read_bytes())
        self.assertEqual(doc["workflow"]["delegate"], [])
        self.assertFalse((setup / "plan.example.json").exists())
        doc["repositories"] = {"expense": {"repo": "../expense"}}
        doc["planner"].update(endpoint=url + "/qwen", model="fixture")
        doc["executor"].update(endpoint=url + "/adp", files=["routing.json"])
        doc["slice_verifier"]["command"] = [
            "{python}", "-I", "-c", "from pathlib import Path; import json; "
            "assert json.loads(Path('routing.json').read_bytes()) == {'owner':'original'}",
        ]
        config.write_text(json.dumps(doc), encoding="utf-8")
        check = [*cli, "check-agent-api", "--config", str(config), "--repository", "expense"]
        subprocess.run(check, cwd=cwd, check=True, capture_output=True, timeout=15)
        self.assertFalse(events)
        probe = subprocess.run([*check, "--live"], cwd=cwd, check=True, capture_output=True, timeout=15)
        self.assertEqual(json.loads(probe.stdout)["api_response"], "verified")
        self.assertEqual(events.pop(), ("/adp", "dummy-editor", {"test": True}))
        store = Store(root / "state")
        engine = PipelineEngine(store)
        settings = parse_pipeline_config(doc, config, store.root)
        run = engine.create_full(settings, "报销单补交发票后交给原审批人", "报销审批")
        phases = []
        for _ in range(12):
            state = engine.advance(run)
            phase = state["phase"]
            phases.append(phase)
            if phase == "complete":
                break
            if phase == "test_request":
                candidate = state["candidates"]["expense"]
                sha = candidate["commit"]
                verified = git(Path(candidate["workspace"]), "show", sha + ":routing.json")
                self.assertEqual(json.loads(verified), {"owner": "original"})
                for stage in doc["checks"]:
                    report = {"versions": {"expense": sha}, "status": "passed",
                              "cases": [{"id": "route", "status": "passed"}]}
                    (setup / "evidence" / (stage + ".json")).write_text(json.dumps(report), encoding="utf-8")
            if phase in ("design", "plan"):
                self.assertFalse(any(event[0] == "/adp" for event in events))
            cards = [card for card in state["decisions"].values() if card["status"] == "open"]
            self.assertEqual(len(cards), 1, (phase, state["operation"]))
            card = cards[0]
            engine.answer(run, card["id"], card["subject"], "approve", "Simulated review in an isolated test")
        self.assertEqual(phases, ["design", "plan", "test_request", "test_merge",
                                  "release_request", "release_merge", "production_signoff", "complete"])
        self.assertEqual([e[:2] for e in events], [("/qwen", "Bearer dummy-planner")] * 3 + [("/adp", "dummy-editor")])
        self.assertEqual([e[2]["phase"] for e in events[:-1]], ["outline", "design", "plan"])
        self.assertEqual(events[0][2]["project_files"], {"expense": ["routing.json"]})
        self.assertNotIn("owner", json.dumps(events[:-1]))
        self.assertEqual(events[-1][2]["design"], "由原审批人处理")
        self.assertEqual(events[-1][2]["files"], {"routing.json": '{"owner":"any"}'})
        self.assertNotIn("dummy-", json.dumps(state))
        self.assertEqual(git(repo, "status", "--porcelain"), "")
        self.assertEqual((repo / "routing.json").read_bytes(), b'{"owner":"any"}')
