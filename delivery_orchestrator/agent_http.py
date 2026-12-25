"""Single-turn text API clients. Never follow redirects or log request/response data."""
from __future__ import annotations

from http.client import HTTPConnection, HTTPException, HTTPSConnection
import json
import os
import re
from time import monotonic
from urllib.parse import urlsplit
from uuid import uuid4

from .agent_adp import adp_body, adp_result
from .contracts import DeliveryError


MAX_RESPONSE_BYTES = 2 * 1024 * 1024


def _preset(endpoint: str, env: str, protocol: str = "openai") -> dict:
    # Models, regions, workspaces and app IDs depend on the account.
    return {"protocol": protocol, "endpoint": endpoint, "api_key_env": env, "model": ""}


PRESETS = {
    "qwen": _preset("", "DASHSCOPE_API_KEY"),
    "bailian-app": _preset("", "DASHSCOPE_API_KEY", "bailian-app"),
    "hunyuan": _preset("https://api.hunyuan.cloud.tencent.com/v1/chat/completions", "HUNYUAN_API_KEY"),
    "tokenhub": _preset("https://tokenhub.tencentmaas.com/v1/chat/completions", "TOKENHUB_API_KEY"),
    "tencent-adp": _preset("https://wss.lke.cloud.tencent.com/adp/v2/chat", "TENCENT_ADP_APP_KEY", "tencent-adp"),
    "deepseek": _preset("https://api.deepseek.com/chat/completions", "DEEPSEEK_API_KEY"),
    "moonshot": _preset("https://api.moonshot.cn/v1/chat/completions", "MOONSHOT_API_KEY"),
    "zhipu": _preset("https://open.bigmodel.cn/api/paas/v4/chat/completions", "ZHIPU_API_KEY"),
    "doubao": _preset("https://ark.cn-beijing.volces.com/api/v3/chat/completions", "ARK_API_KEY"),
    "siliconflow": _preset("https://api.siliconflow.cn/v1/chat/completions", "SILICONFLOW_API_KEY"),
    "openai": _preset("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY"),
    "anthropic": _preset("https://api.anthropic.com/v1/messages", "ANTHROPIC_API_KEY", "anthropic"),
    "gemini": _preset("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY"),
    "dify": _preset("https://api.dify.ai/v1/chat-messages", "DIFY_API_KEY", "dify"),
    "dify-workflow": _preset("https://api.dify.ai/v1/workflows/run", "DIFY_API_KEY", "dify-workflow"),
    "coze-workflow": _preset("", "COZE_API_TOKEN", "coze-workflow"),
    "webhook": _preset("", "AGENT_API_KEY", "webhook"),
    "ollama": _preset("http://127.0.0.1:11434/v1/chat/completions", ""),
    "openai-compatible": _preset("", "AGENT_API_KEY"),
}
PROTOCOLS = tuple(dict.fromkeys(p["protocol"] for p in PRESETS.values()))


def _address(endpoint: str, authenticated: bool):
    # Explicit hosts and origin-form paths only. No credentials or tokens in query strings.
    try:
        if not isinstance(endpoint, str) or not re.fullmatch(r"[\x21-\x7e]+", endpoint):
            raise ValueError
        parts = urlsplit(endpoint)
        host = parts.hostname
        if (not host or parts.scheme not in {"https", "http"} or parts.port == 0
                or not re.fullmatch(r"(?:[a-zA-Z0-9._-]+|\[[0-9a-fA-F:]+\])(?::[0-9]+)?", parts.netloc)
                or not parts.path.startswith("/") or parts.path.startswith("//")
                or any(ch in endpoint for ch in "?#\\{}")):
            raise ValueError
    except ValueError:
        raise DeliveryError("Set a full agent endpoint URL with a path and no user info, query or fragment") from None
    if host not in {"localhost", "127.0.0.1", "::1"}:
        if parts.scheme != "https":
            raise DeliveryError("Remote agent endpoints require HTTPS")
        if not authenticated:
            raise DeliveryError("Set api_key_env for a remote agent")
    return parts


def _output(protocol: str, raw: bytes) -> str:
    if protocol == "tencent-adp":
        return adp_result(raw)
    try:
        result = json.loads(raw.decode("utf-8-sig"))
        if result.get("error") or result.get("code") or result.get("type") == "error":
            raise ValueError
        if protocol == "openai":
            choice, = result["choices"]
            message = choice["message"]
            if (choice.get("finish_reason", "stop") != "stop" or message.get("refusal")
                    or message.get("tool_calls") or message.get("function_call")
                    or message.get("role", "assistant") != "assistant"):
                raise ValueError
            text = message["content"]
        elif protocol == "anthropic":
            if result["stop_reason"] != "end_turn" or result.get("role", "assistant") != "assistant":
                raise ValueError
            text = "".join(block["text"] for block in result["content"] if block["type"] == "text")
        elif protocol == "dify":
            if result.get("event", "message") != "message":
                raise ValueError
            text = result["answer"]
        elif protocol == "dify-workflow":
            if result["data"]["status"] != "succeeded" or result["data"].get("error"):
                raise ValueError
            text = result["data"]["outputs"]["output"]
        elif protocol == "coze-workflow":
            if type(result["code"]) is not int or result["code"] != 0 or result.get("interrupt_data"):
                raise ValueError
            text = json.loads(result["data"])["output"]
        elif protocol == "webhook":
            if result["status"] != "completed":
                raise ValueError
            text = result["output"]
        else:  # DashScope application
            if result["output"].get("finish_reason", "stop") != "stop":
                raise ValueError
            text = result["output"]["text"]
        if isinstance(text, str) and text.strip():
            return text
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        pass
    raise DeliveryError("Agent API did not return a complete successful text reply")


class AgentClient:
    def __init__(self, config: dict):
        self.provider = config.get("provider")
        if not isinstance(self.provider, str) or self.provider not in PRESETS:
            raise DeliveryError("Choose a supported agent API provider")
        defaults = PRESETS[self.provider]
        self.protocol = config.get("protocol", defaults["protocol"])
        if self.protocol not in PROTOCOLS:
            raise DeliveryError("Unsupported agent API protocol")
        self.workflow_id = config.get("workflow_id")
        if self.protocol == "coze-workflow":
            if not isinstance(self.workflow_id, str) or not re.fullmatch(r"[0-9]{1,64}", self.workflow_id):
                raise DeliveryError("Set workflow_id to the published Coze workflow ID as a string")
        elif "workflow_id" in config:
            raise DeliveryError("workflow_id applies only to the Coze workflow protocol")
        self.model = config.get("model", defaults["model"])
        if not isinstance(self.model, str) or (self.protocol in {"openai", "anthropic"} and not self.model.strip()):
            raise DeliveryError("Set the model ID or deployment name for this agent API")
        self.timeout_seconds = config.get("timeout_seconds", 180)
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 900:
            raise DeliveryError("Agent API timeout_seconds must be between 1 and 900")
        self.api_key_env = config.get("api_key_env", defaults["api_key_env"])
        if (not isinstance(self.api_key_env, str)
                or self.api_key_env and not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", self.api_key_env)):
            raise DeliveryError("Set api_key_env to the name of an environment variable")
        self.endpoint = config.get("endpoint", defaults["endpoint"])
        self._url = _address(self.endpoint, bool(self.api_key_env))

    def _request(self, prompt: str, secret: str) -> tuple[dict, dict]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.protocol == "tencent-adp":
            headers["Accept"] = "text/event-stream"
            return headers, adp_body(prompt, secret)
        messages = [{"role": "user", "content": prompt}]
        if self.protocol == "anthropic":
            headers["anthropic-version"] = "2023-06-01"
            if secret:
                headers["x-api-key"] = secret
            return headers, {"model": self.model, "messages": messages, "max_tokens": 8192}
        if secret:
            headers["Authorization"] = "Bearer " + secret
        if self.protocol == "dify":
            body = {"inputs": {}, "query": prompt, "response_mode": "blocking", "user": uuid4().hex}
        elif self.protocol == "dify-workflow":
            body = {"inputs": {"input": prompt}, "response_mode": "blocking", "user": uuid4().hex}
        elif self.protocol == "coze-workflow":
            body = {"workflow_id": self.workflow_id, "parameters": {"input": prompt}, "is_async": False}
        elif self.protocol == "webhook":
            body = {"input": prompt}
        elif self.protocol == "bailian-app":
            body = {"input": {"prompt": prompt}, "parameters": {}, "debug": {}}
        else:
            body = {"model": self.model, "messages": messages, "stream": False}
        return headers, body

    def complete(self, prompt: str) -> str:
        secret = os.environ.get(self.api_key_env, "") if self.api_key_env else ""
        if self.api_key_env and not re.fullmatch(r"[\x21-\x7e]+", secret):
            raise DeliveryError("Set the API key in the environment variable named by api_key_env")
        headers, body = self._request(prompt, secret)
        url = self._url
        cls = HTTPSConnection if url.scheme == "https" else HTTPConnection
        # Connect directly, without redirects or proxy settings inherited from the user's shell.
        conn = cls(url.hostname, url.port, timeout=self.timeout_seconds)
        deadline = monotonic() + self.timeout_seconds
        try:
            data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
            conn.request("POST", url.path, body=data, headers=headers)
            with conn.getresponse() as reply:
                if reply.status != 200:
                    raise DeliveryError(f"Agent API returned HTTP {reply.status}. Check endpoint, access and quota.")
                if reply.length is not None and reply.length > MAX_RESPONSE_BYTES:
                    raise DeliveryError("Agent API reply too large")
                raw = bytearray()
                while True:
                    part = reply.read1(min(65536, MAX_RESPONSE_BYTES + 1 - len(raw)))
                    if monotonic() > deadline:
                        raise TimeoutError
                    if not part:
                        if reply.length:
                            raise DeliveryError("Agent API reply was truncated")
                        break
                    raw.extend(part)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise DeliveryError("Agent API reply too large")
            return _output(self.protocol, bytes(raw))
        except TimeoutError:
            raise DeliveryError("Agent API request timed out") from None
        except (HTTPException, OSError, ValueError, RecursionError, TypeError):
            raise DeliveryError("Agent API request failed. Check the endpoint and connection.") from None
        finally:
            conn.close()
