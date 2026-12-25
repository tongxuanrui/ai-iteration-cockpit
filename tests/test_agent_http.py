"""Loopback-only tests for API transport. No vendor accounts or model traffic."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import unittest
from unittest.mock import patch

from delivery_orchestrator.agent_http import AgentClient, PRESETS
from delivery_orchestrator.contracts import DeliveryError


OUTPUT = '{"content":"通过"}'
SUCCESS = {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": OUTPUT}}]}
ANSWERS = {
    "openai": SUCCESS,
    "dify": {"event": "message", "answer": OUTPUT},
    "dify-workflow": {"data": {"status": "succeeded", "outputs": {"output": OUTPUT}}},
    "coze-workflow": {"code": 0, "data": json.dumps({"output": OUTPUT})},
    "webhook": {"status": "completed", "output": OUTPUT},
    "bailian-app": {"output": {"text": OUTPUT, "finish_reason": "stop"}},
    "anthropic": {"stop_reason": "end_turn", "content": [
        {"type": "thinking", "thinking": "internal"}, {"type": "text", "text": OUTPUT},
    ]},
}


class AgentHttpTests(unittest.TestCase):
    def setUp(self):
        self.seen = []
        self.response = SUCCESS
        self.status = 200
        self.length = None
        self.omit_length = False
        case = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                case.seen.append((self.path, self.headers, body))
                payload = case.response
                if not isinstance(payload, bytes):
                    payload = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(case.status)
                self.send_header("Content-Type", "application/json")
                if not case.omit_length:
                    self.send_header("Content-Length", str(case.length or len(payload)))
                if case.status == 307:
                    self.send_header("Location", case.endpoint + "/redirected")
                self.end_headers()
                self.wfile.write(payload)

        server = self.enterContext(ThreadingHTTPServer(("127.0.0.1", 0), Handler))
        self.endpoint = f"http://127.0.0.1:{server.server_port}/chat"
        worker = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        self.enterContext(patch.dict(os.environ, {"COCKPIT_TEST_TOKEN": "local-only"}))

    def client(self, **overrides):
        return AgentClient({"kind": "agent-api", "provider": "openai-compatible", "endpoint": self.endpoint,
                            "api_key_env": "COCKPIT_TEST_TOKEN", "model": "test-id", **overrides})

    def test_every_chat_preset_sends_a_single_user_message_and_expected_auth(self):
        for provider, preset in PRESETS.items():
            if preset["protocol"] == "tencent-adp":
                continue  # SSE is tested separately.
            with self.subTest(provider=provider):
                protocol = preset["protocol"]
                self.response = ANSWERS[protocol]
                options = {"workflow_id": "233"} if protocol == "coze-workflow" else {}
                client = self.client(provider=provider, model="test-id" if protocol in {"openai", "anthropic"} else "",
                                     **options)
                self.assertEqual(client.complete("测试需求"), OUTPUT)
                path, headers, body = self.seen[-1]
                self.assertEqual(path, "/chat")
                self.assertEqual(headers["Content-Type"], "application/json")
                self.assertNotIn("local-only", str(body))
                if protocol == "anthropic":
                    self.assertEqual(headers["x-api-key"], "local-only")
                    self.assertEqual(headers["anthropic-version"], "2023-06-01")
                    self.assertNotIn("Authorization", headers)
                    self.assertGreater(body["max_tokens"], 0)
                else:
                    self.assertEqual(headers["Authorization"], "Bearer local-only")
                if protocol == "dify":
                    self.assertEqual(body["query"], "测试需求")
                    self.assertEqual(body["response_mode"], "blocking")
                    self.assertTrue(body["user"])
                elif protocol == "bailian-app":
                    self.assertEqual(body["input"], {"prompt": "测试需求"})
                elif protocol == "dify-workflow":
                    self.assertEqual(body["inputs"], {"input": "测试需求"})
                    self.assertEqual(body["response_mode"], "blocking")
                elif protocol == "coze-workflow":
                    self.assertEqual(body, {"workflow_id": "233", "parameters": {"input": "测试需求"}, "is_async": False})
                elif protocol == "webhook":
                    self.assertEqual(body, {"input": "测试需求"})
                else:
                    self.assertEqual(body["messages"], [{"role": "user", "content": "测试需求"}])
                    self.assertEqual(body["model"], "test-id")

    def test_preset_address_defaults_and_protocol_override(self):
        for name, preset in PRESETS.items():
            if preset["endpoint"]:
                client = AgentClient({"provider": name, "model": "test"})
                self.assertEqual(client.endpoint, preset["endpoint"])
        client = self.client(provider="ollama", api_key_env="")
        self.assertEqual(client.complete("prompt"), OUTPUT)
        self.assertNotIn("Authorization", self.seen[-1][1])
        self.response = ANSWERS["dify"]
        other = self.client(protocol="dify")
        other.complete("first")
        other.complete("second")
        self.assertNotEqual(self.seen[-1][2]["user"], self.seen[-2][2]["user"])

    def test_invalid_settings_do_not_connect_or_echo_secrets(self):
        for bad in ({"provider": "other"}, {"provider": []}, {"protocol": "other"}, {"api_key_env": "bad-key"},
                    {"timeout_seconds": 901}, {"timeout_seconds": True}, {"timeout_seconds": 0},
                    {"model": " "}, {"model": None}, {"endpoint": "https://api.example.org/v1", "api_key_env": ""}):
            with self.assertRaises(DeliveryError):
                self.client(**bad)
        for address in ("", "http://example.org/chat", "http://localhost.example.org/chat",
                        "http://localhost@remote.example/chat", "http://[::1]remote.example/chat",
                        "https://remote.example:999999/chat", "file:///application",
                        "https://app.example/path?token=secret", "https://user:secret@example.org/chat",
                        "https://app.example/path#secret", "https://app.example/foo\nsecret",
                        "https://{workspace}.example.org/chat", "https://example.org//path", []):
            with self.assertRaises(DeliveryError) as error:
                self.client(endpoint=address)
            self.assertNotIn("secret", str(error.exception))
        self.assertEqual(self.seen, [])

    def test_keys_are_resolved_only_at_call_time(self):
        client = self.client()
        for value in ("", " ", "local-only\r\nother"):
            with patch.dict(os.environ, {"COCKPIT_TEST_TOKEN": value}), self.assertRaises(DeliveryError):
                client.complete("test")
        self.assertFalse(self.seen)
        client.complete("test")
        self.assertEqual(self.seen[0][1]["Authorization"], "Bearer local-only")

    def test_redirects_and_error_pages_are_not_followed_or_disclosed(self):
        self.response = b"local-only sensitive"
        for index, code in enumerate((307, 401, 429, 500), 1):
            self.status = code
            with self.assertRaisesRegex(DeliveryError, str(code)) as err:
                self.client().complete("sensitive")
            self.assertNotIn("sensitive", str(err.exception))
            self.assertNotIn("local-only", str(err.exception))
            self.assertEqual(len(self.seen), index)

    def test_error_or_partial_answer_cannot_hide_behind_a_200_response(self):
        for protocol, response in (
            ("openai", b"local-only"), ("openai", b"\xff"), ("openai", []),
            ("openai", {**SUCCESS, "error": "local-only"}),
            ("openai", {"choices": [*SUCCESS["choices"], *SUCCESS["choices"]]}),
            ("openai", {"choices": [{"finish_reason": "length", "message": {"content": OUTPUT}}]}),
            ("openai", {"choices": [{"message": {"content": OUTPUT, "tool_calls": [1]}}]}),
            ("openai", {"choices": [{"message": {"content": "", "reasoning_content": OUTPUT}}]}),
            ("anthropic", {**ANSWERS["anthropic"], "stop_reason": "max_tokens"}),
            ("dify", {"event": "workflow_paused", "answer": OUTPUT}),
            ("dify-workflow", {"data": {"status": "paused", "outputs": {"output": OUTPUT}}}),
            ("webhook", {"status": "running", "output": OUTPUT}),
            ("bailian-app", {"code": "InvalidApiKey", "message": "local-only"}),
            ("bailian-app", {"output": {"finish_reason": "length", "text": OUTPUT}}),
        ):
            self.response = response
            with self.assertRaises(DeliveryError) as error:
                self.client(protocol=protocol).complete("test")
            self.assertNotIn("local-only", str(error.exception))

    def test_coze_requires_id_and_final_answer(self):
        with self.assertRaises(DeliveryError):
            self.client(provider="coze-workflow")
        for changes in ({"interrupt_data": {"event_id": "wait"}}, {"data": "garbage"}, {"code": 1}):
            self.response = {**ANSWERS["coze-workflow"], **changes}
            with self.assertRaises(DeliveryError):
                self.client(provider="coze-workflow", workflow_id="123").complete("test")

    def test_timeout_truncation_and_size_limits(self):
        with patch("delivery_orchestrator.agent_http.HTTPConnection.request", side_effect=TimeoutError("private")):
            with self.assertRaisesRegex(DeliveryError, "timed out"):
                self.client().complete("test")
        self.length = 1024
        with self.assertRaisesRegex(DeliveryError, "truncated"):
            self.client().complete("test")
        self.length = None
        with patch("delivery_orchestrator.agent_http.MAX_RESPONSE_BYTES", 8):
            for omit in (True, False):
                self.omit_length = omit
                with self.assertRaisesRegex(DeliveryError, "too large"):
                    self.client().complete("test")
