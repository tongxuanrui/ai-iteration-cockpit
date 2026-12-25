from __future__ import annotations

import json
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .contracts import DeliveryError
from .engine import Engine
from .pipeline import PipelineEngine, advance_or_view, decision_needs_note


ASSETS = Path(__file__).with_name("ui")
# Byte limits on the JSON envelope. The engine separately limits a decision
# note to 2,000 characters, each of which can take up to 12 bytes when escaped.
REQUEST_LIMITS = {"/api/import-design": 1_200_000, "/api/answer": 32 * 1024}


def view(engine: Engine, run_id: str, token: str) -> dict:
    state, events = engine.store.view(run_id)
    state.pop("settings")
    state.pop("requirement")
    for card in state.get("decisions", {}).values():
        if card["status"] == "open":
            card["note_options"] = [key for key in card["options"] if decision_needs_note(card, key)]
    for job in state["jobs"].values():
        job.pop("workspace", None)
    if state["candidate"]:
        state["candidate"].pop("workspace", None)
    for candidate in state.get("candidates", {}).values():
        candidate.pop("workspace", None)
    return {"state": state, "events": events, "csrf": token}


def serve(engine: Engine, run_id: str, port: int, *, open_browser: bool = True) -> None:
    engine.store.get(run_id)
    token = secrets.token_urlsafe(32)
    pending, stop = threading.Event(), threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, code: int, payload: bytes, content_type: str, *, filename: str | None = None):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(payload)

        def json(self, code: int, payload: dict):
            self.reply(code, json.dumps(payload).encode(), "application/json")

        def valid_host(self) -> bool:
            if self.headers.get("Host") == address:
                return True
            self.json(403, {"error": "Use the local URL printed by the server"})
            return False

        def do_GET(self):
            if not self.valid_host():
                return
            if self.path == "/api/state":
                self.json(200, view(engine, run_id, token))
                return
            artifacts = {"/api/artifacts/outline": "outline", "/api/artifacts/design": "design"}
            if self.path in artifacts:
                key = artifacts[self.path]
                artifact = engine.store.get(run_id).get(key)
                if not artifact:
                    self.json(404, {"error": "Artifact is not available"})
                else:
                    self.reply(200, artifact["content"].encode("utf-8"), "text/markdown; charset=utf-8",
                               filename=f"{key}-{run_id}.md")
                return
            assets = {
                "/": ("index.html", "text/html; charset=utf-8"),
                "/style.css": ("style.css", "text/css; charset=utf-8"),
                "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                "/pipeline.js": ("pipeline.js", "text/javascript; charset=utf-8"),
            }
            if self.path in assets:
                name, media = assets[self.path]
                self.reply(200, (ASSETS / name).read_bytes(), media)
            else:
                self.json(404, {"error": "Unknown route"})

        def do_POST(self):
            if not self.valid_host():
                return
            if self.path not in ("/api/approve", "/api/retry", "/api/answer", "/api/pause", "/api/resume", "/api/import-design"):
                self.json(404, {"error": "Unknown action"})
                return
            if self.headers.get("Origin") != f"http://{address}" or not secrets.compare_digest(
                self.headers.get("X-Delivery-Token", ""), token
            ):
                self.json(403, {"error": "Open and use the local page to apply an action"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                maximum = REQUEST_LIMITS.get(self.path, 4096)
                if not 0 < size <= maximum:
                    raise ValueError
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError
            except (ValueError, UnicodeError):
                self.json(400, {"error": "Invalid request"})
                return
            try:
                if self.path == "/api/approve":
                    engine.approve(run_id, data.get("subject"))
                elif self.path == "/api/retry":
                    engine.retry(run_id)
                elif not isinstance(engine, PipelineEngine):
                    raise DeliveryError("This action requires a full delivery iteration")
                elif self.path == "/api/import-design":
                    engine.import_design(run_id, data.get("content"))
                elif self.path == "/api/answer":
                    engine.answer(run_id, data.get("card"), data.get("subject"), data.get("option"), data.get("note", ""))
                else:
                    engine.set_paused(run_id, self.path == "/api/pause")
            except DeliveryError as exc:
                self.json(409, {"error": str(exc)})
                return
            pending.set()
            self.json(202, {"accepted": True})

    def work():
        while not stop.is_set():
            signaled = pending.wait(timeout=10)
            pending.clear()
            if stop.is_set():
                break
            try:
                if not signaled:
                    state = engine.store.get(run_id)
                    if not isinstance(engine, PipelineEngine) or state["paused"] or state["phase"] == "complete" or (
                        state["operation"]["status"] in ("waiting", "failed")
                    ):
                        continue
                advance_or_view(engine, run_id)
            except DeliveryError as exc:
                print(f"Worker: {exc}", file=sys.stderr)

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as httpd:
        address = f"127.0.0.1:{httpd.server_port}"
        url = f"http://{address}/"
        print(url, flush=True)
        threading.Thread(target=work, name="delivery-worker", daemon=True).start()
        pending.set()
        if open_browser:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        finally:
            stop.set()
            pending.set()
