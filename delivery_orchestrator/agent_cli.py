"""Non-interactive coding CLIs. The cockpit still owns testing and commits."""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from .adapters import CommandExecutor, command, process
from .contracts import DeliveryError, SliceRequest


# Windows npm creates batch shims. Resolve known package entries without a shell.
NPM_ENTRIES = {
    "codebuddy": ("@tencent-ai/codebuddy-code/bin/codebuddy",),
    "claude": ("@anthropic-ai/claude-code/bin/claude.exe", "@anthropic-ai/claude-code/cli.js"),
    "codex": ("@openai/codex/bin/codex.js",),
    "qwen": ("@qwen-code/qwen-code/cli-entry.js", "@qwen-code/qwen-code/cli.js"),
    "gemini": ("@google/gemini-cli/bundle/gemini.js", "@google/gemini-cli/dist/index.js"),
}
PROVIDERS = tuple(NPM_ENTRIES)
FILE_TOOLS = "Read,Glob,Grep,Edit,Write"
GEMINI_POLICY = """[[rule]]
toolName = ["run_shell_command", "web_fetch", "google_web_search", "invoke_agent", "mcp_*"]
decision = "deny"
priority = 999
"""


def preset(provider: str) -> dict:
    return {"kind": "agent", "provider": provider, "timeout_seconds": 900}


def default_launcher(provider: str) -> list[str]:
    if os.name == "nt" and not shutil.which(provider + ".exe"):
        shim = shutil.which(provider + ".cmd")
        if shim:
            root = Path(shim).absolute().parent
            packages = root.parent if root.name == ".bin" else root / "node_modules"
            for name in NPM_ENTRIES[provider]:
                entry = packages / name
                if entry.is_file():
                    if entry.suffix == ".exe":
                        return [str(entry)]
                    node = root / "node.exe"
                    return [str(node) if node.is_file() else "node.exe", str(entry)]
    return [provider]


def flags(provider: str) -> list[str]:
    if provider == "codex":
        return ["exec", "--sandbox", "workspace-write", "--ephemeral", "--json", "-"]
    if provider in ("qwen", "gemini"):
        options = ["--output-format", "stream-json", "--extensions", "none",
                   "--allowed-mcp-server-names", "none"]
        if provider == "qwen":
            # Some Qwen built-ins are registered even with a core tool list.
            return [*options, "--approval-mode", "auto-edit",
                    "--core-tools", "read_file,edit,write_file,list_directory,glob,grep_search",
                    "--exclude-tools", "skill,tool_call,tool_search,run_shell_command,agent,enter_worktree,"
                    "exit_worktree,get_goal,list_agents,prune_tool_result,record_artifact,report_findings,"
                    "send_message,task_stop,update_goal"]
        # Gemini appends this fixed prompt to the task provided on stdin.
        return [*options, "--approval-mode", "auto_edit", "--prompt",
                "Use the file editing tool and leave changes for review."]
    # Restrict the available tools as well as the pre-approved ones. Never
    # grant shell execution just to run tests: the verifier does that separately.
    return [
        "-p", "--input-format", "text", "--output-format", "json",
        "--tools", FILE_TOOLS, "--allowedTools", FILE_TOOLS,
        "--permission-mode", "acceptEdits" if provider == "codebuddy" else "dontAsk",
        "--strict-mcp-config",
        "--setting-sources", "user", "--no-session-persistence",
    ]


def successful_result(result: dict) -> bool:
    return (result.get("type") == "result" and result.get("subtype") == "success"
            and result.get("is_error") is False and not result.get("permission_denials")
            and not result.get("error") and not result.get("errors"))


def check_stream(provider: str, output: str) -> None:
    """Reject failed tools even when the final summary claims success."""
    done = False
    pending: set[str] = set()
    for line in output.splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if done or not isinstance(event, dict) or not isinstance(event.get("type"), str):
            raise DeliveryError(f"Invalid {provider} event stream")
        kind = event["type"]
        if kind == "error" or event.get("error") or event.get("is_error") or event.get("errors"):
            raise DeliveryError(f"{provider} reported an error")
        if provider == "gemini":
            blocks = [event]
            if kind == "tool_result" and event.get("status") != "success":
                raise DeliveryError("gemini could not complete a tool call")
            done = kind == "result" and event.get("status") == "success"
        else:
            message = event.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            blocks = content if isinstance(content, list) else []
            done = successful_result(event) and event.get("terminal_reason", "completed") == "completed"
        for block in blocks:
            if not isinstance(block, dict) or block.get("type") not in ("tool_use", "tool_result"):
                continue
            start = block["type"] == "tool_use"
            key = "tool_id" if provider == "gemini" else ("id" if start else "tool_use_id")
            tool_id = block.get(key)
            if not isinstance(tool_id, str) or not tool_id or block.get("is_error"):
                raise DeliveryError(f"{provider} reported an invalid or failed tool call")
            if start:
                pending.add(tool_id)
            else:
                pending.discard(tool_id)
        if kind == "result" and not done:
            raise DeliveryError(f"{provider} did not complete the task")
    if pending:
        raise DeliveryError(f"{provider} left a tool call unfinished")
    if not done:
        raise DeliveryError(f"{provider} did not return a final result. Check CLI login and permissions.")


def check_result(provider: str, output: str) -> None:
    """A CLI may exit zero after an error or an incomplete turn."""
    try:
        if provider in ("qwen", "gemini"):
            return check_stream(provider, output)
        if provider == "codex":
            last = None
            for line in output.splitlines():
                if not line.strip():
                    continue
                event = json.loads(line)
                if not isinstance(event, dict) or not isinstance(event.get("type"), str):
                    raise DeliveryError("Invalid codex event")
                last = event.get("type")
                if last in {"turn.failed", "error"} or event.get("error"):
                    raise DeliveryError("codex reported a failed turn")
                item = event.get("item")
                if (isinstance(item, dict) and item.get("type") == "file_change"
                        and item.get("status") in {"failed", "declined"}):
                    raise DeliveryError("codex could not apply a file change. Check workspace permissions.")
            if last == "turn.completed":
                return
        else:
            result = json.loads(output)
            # WorkBuddy Code CLI 2.191 may emit a transcript followed by a
            # success envelope even when a tool could not apply its edit.
            if provider == "codebuddy" and isinstance(result, list) and result:
                for event in result[:-1]:
                    if not isinstance(event, dict) or event.get("type") == "result":
                        raise DeliveryError("codebuddy returned an ambiguous transcript")
                    if event.get("type") == "error" or event.get("is_error") or event.get("error"):
                        raise DeliveryError("codebuddy reported an error")
                    if event.get("type") == "function_call_result" and event.get("status") != "completed":
                        raise DeliveryError("codebuddy could not complete a tool call. Check edit permissions.")
                result = result[-1]
            if isinstance(result, dict) and successful_result(result):
                return
    except (ValueError, RecursionError):
        pass
    # Raw tool output may contain source, prompts, or credentials.
    raise DeliveryError(f"{provider} did not return a successful final result. Check CLI version, login and permissions.")


class AgentExecutor:
    def __init__(self, config: dict):
        if set(config) - {"kind", "provider", "launcher", "timeout_seconds"}:
            raise DeliveryError("Unknown agent option. Use provider, launcher or timeout_seconds.")
        self.provider = config.get("provider")
        if self.provider not in PROVIDERS:
            raise DeliveryError(f"Choose an agent provider: {', '.join(PROVIDERS)}")
        launcher = config["launcher"] if "launcher" in config else default_launcher(self.provider)
        self.launcher, self.timeout = command({
            "command": launcher, "timeout_seconds": config.get("timeout_seconds", 900),
        })

    def execute(self, request: SliceRequest) -> None:
        argv = [*self.launcher, *flags(self.provider)]
        prompt = CommandExecutor.prompt_for(request)
        try:
            if self.provider == "gemini":
                with tempfile.TemporaryDirectory(prefix="cockpit-policy-") as temp:
                    policy = Path(temp) / "files.toml"
                    policy.write_text(GEMINI_POLICY, encoding="utf-8")
                    output = process([*argv, "--policy", str(policy)], request.workspace,
                                     prompt=prompt, timeout=self.timeout)
            else:
                output = process(argv, request.workspace, prompt=prompt, timeout=self.timeout)
        except DeliveryError as exc:
            if self.provider == "gemini" and "exited with code 55" in str(exc):
                raise DeliveryError("Check Gemini CLI folder trust for the dedicated checkout directory.") from exc
            if self.provider == "gemini" and "node.exe exited with code 3221226505" in str(exc):
                raise DeliveryError("Gemini CLI crashed on Windows. Check the Node.js version and retry.") from exc
            raise DeliveryError(f"{self.provider}: {exc}. Check CLI login and permissions.") from exc
        check_result(self.provider, output)


def probe(provider: str) -> dict:
    """Check local CLI options only. No model call, project data or login check."""

    executor = AgentExecutor(preset(provider))
    with tempfile.TemporaryDirectory(prefix="cockpit-probe-") as temp:
        cwd = Path(temp)
        prefix = executor.launcher
        version = process([*prefix, "--version"], cwd, timeout=30).strip()
        help_cmd = [*prefix, "exec"] if provider == "codex" else prefix
        help_text = process([*help_cmd, "--help"], cwd, timeout=30)
    declared = set(re.findall(r"--[a-zA-Z0-9-]+", help_text))
    required = [arg for arg in flags(provider) if arg.startswith("--")]
    if provider == "gemini":
        required.append("--policy")
    missing = [arg for arg in required if arg not in declared]
    if not version or missing:
        raise DeliveryError(f"{provider} CLI version or flags unavailable: {', '.join(missing)}")
    return {"provider": provider, "version": version.splitlines()[0], "flags": "present",
            "authentication": "not checked", "model_run": False}
