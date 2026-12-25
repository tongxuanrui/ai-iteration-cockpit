"""Local MCP tools for registering an iteration and checking its progress."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
MAX_LINE = 1024 * 1024
MAX_REQUIREMENT = 65536
ID = "^[0-9a-f]{16}$"
TOOLS = [
    {
        "name": "register_iteration",
        "description": "Save a new confirmed requirement in the configured project. "
                       "Do not repeat automatically. A human starts the saved iteration separately.",
        "inputSchema": {
            "type": "object", "additionalProperties": False, "required": ["title", "requirement"],
            "properties": {
                "title": {"type": "string", "minLength": 1, "maxLength": 150},
                "requirement": {"type": "string", "minLength": 1, "maxLength": MAX_REQUIREMENT,
                                "description": "Confirmed requirement text and acceptance criteria."},
            },
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False},
    },
    {
        "name": "iteration_status",
        "description": "Check phase and job counts without advancing the iteration.",
        "inputSchema": {
            "type": "object", "additionalProperties": False, "required": ["id"],
            "properties": {"id": {"type": "string", "pattern": ID}},
        },
        "annotations": {"readOnlyHint": True},
    },
]


def cockpit(settings: argparse.Namespace, *args: str) -> dict:
    # The subprocess isolates plugin output from the MCP transport. Never expose
    # its stderr or a full status document, including when an iteration fails.
    process = subprocess.run(
        [sys.executable, "-B", "-m", "delivery_orchestrator", "--state-dir", str(settings.state_dir), *args],
        cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90,
    )
    # status can return 1 with a valid summary of a failed job.
    if process.returncode != 0 and not (args[0] == "status" and process.returncode == 1):
        raise ValueError
    data = json.loads(process.stdout)
    if not isinstance(data, dict) or set(data) != {"id", "mode", "phase", "paused", "jobs", "operation"}:
        raise ValueError
    return data


def tool_error(message: str) -> dict:
    return {"isError": True, "content": [{"type": "text", "text": message}]}


def call_tool(settings: argparse.Namespace, name: str, args: dict) -> dict:
    try:
        if name == "iteration_status":
            if set(args) != {"id"} or not isinstance(args["id"], str) or not re.fullmatch(ID, args["id"]):
                return tool_error("Provide only the 16-character lowercase hexadecimal iteration id.")
            result = cockpit(settings, "status", args["id"], "--brief")
        else:
            if (set(args) != {"title", "requirement"}
                    or not all(isinstance(x, str) and x.strip() and "\0" not in x for x in args.values())
                    or len(args["title"]) > 150 or len(args["requirement"]) > MAX_REQUIREMENT):
                return tool_error("Provide only a nonempty title and requirement within the advertised limits.")
            with tempfile.TemporaryDirectory(prefix="cockpit-mcp-") as tmp:
                path = Path(tmp) / "requirement.md"
                path.write_text(args["requirement"], encoding="utf-8", newline="")
                plan = ["--plan", str(settings.plan)] if settings.plan else []
                result = cockpit(settings, "run", "--prepare-only", "--config", str(settings.config),
                                 "--requirement", str(path), "--title=" + args["title"], *plan)
    except (OSError, ValueError, subprocess.SubprocessError, RecursionError):
        if name == "iteration_status":
            return tool_error("Cannot read the iteration. Check its id and the configured state directory.")
        return tool_error("Registration could not be confirmed. Check local configuration and state before retrying.")
    return {"content": [{"type": "text", "text": json.dumps(result)}], "isError": False}


def error(request_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


class Session:
    def __init__(self, settings: argparse.Namespace):
        self.settings = settings
        self.initialized = self.ready = False

    def handle(self, msg) -> dict | None:
        if (not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0"
                or not isinstance(msg.get("method"), str)):
            return error(None, -32600, "Invalid request")
        method = msg["method"]
        params = msg.get("params", {})
        if "id" not in msg:
            if method == "notifications/initialized" and self.initialized:
                self.ready = True
            return None  # Notifications must never trigger a tool.
        key = msg["id"]
        if type(key) not in (int, str):
            return error(None, -32600, "Invalid request id")
        if not isinstance(params, dict):
            return error(key, -32602, "Invalid params")
        if method == "ping":
            result = {}
        elif method == "initialize":
            version = params.get("protocolVersion")
            if self.initialized or not isinstance(version, str):
                return error(key, -32602, "Expected a single initialize request with protocolVersion")
            self.initialized = True
            result = {
                "protocolVersion": version if version in VERSIONS else VERSIONS[0],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "ai-iteration-cockpit", "version": "1.0.0"},
            }
        elif not self.ready:
            return error(key, -32600, "Initialize the session first")
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments", {})
            if name not in ("register_iteration", "iteration_status") or not isinstance(args, dict):
                return error(key, -32602, "Unknown tool or invalid arguments")
            result = call_tool(self.settings, name, args)
        else:
            return error(key, -32601, "Method not found")
        return {"jsonrpc": "2.0", "id": key, "result": result}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--state-dir", type=Path, required=True, help="Dedicated state outside the target repository")
    cli.add_argument("--config", type=Path, required=True, help="Trusted delivery.json")
    cli.add_argument("--plan", type=Path, help="Trusted plan.json for schema 1 only")
    settings = cli.parse_args()
    settings.state_dir = settings.state_dir.resolve()
    settings.config = settings.config.resolve(strict=True)
    if settings.plan:
        settings.plan = settings.plan.resolve(strict=True)
    session = Session(settings)
    stream = sys.stdin.buffer
    while line := stream.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE:
            while line and not line.endswith(b"\n"):
                line = stream.readline(MAX_LINE + 1)
            response = error(None, -32600, "Message exceeds 1 MiB")
        else:
            try:
                response = session.handle(json.loads(line.decode("utf-8")))
            except (ValueError, RecursionError):
                response = error(None, -32700, "Parse error")
        if response is not None:
            print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
