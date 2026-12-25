"""Decision form transport and dashboard evidence states."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from urllib import error, request


ROOT = Path(__file__).resolve().parents[1]


class DashboardTests(unittest.TestCase):
    def test_decision_accepts_full_unicode_note_but_rejects_oversize(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        proc = self.enterContext(subprocess.Popen(
            [sys.executable, "-B", "-m", "delivery_orchestrator", "--state-dir", directory,
             "demo", "--full", "--ui", "--no-browser"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        ))
        self.addCleanup(proc.terminate)
        self.assertTrue(proc.stdout.readline().startswith("Iteration "))
        url = proc.stdout.readline().strip()
        self.assertTrue(url.startswith("http://127.0.0.1:"), url)
        opener = request.build_opener(request.ProxyHandler({}))

        def snapshot():
            with opener.open(url + "api/state", timeout=5) as response:
                return json.load(response)

        deadline = time.monotonic() + 10
        while not (data := snapshot())["state"]["decisions"]:
            if time.monotonic() > deadline:
                self.fail("The demo did not request an operator decision")
            time.sleep(0.05)
        card = next(iter(data["state"]["decisions"].values()))

        def answer(note):
            body = {"card": card["id"], "subject": card["subject"],
                    "option": next(iter(card["options"])), "note": note}
            req = request.Request(url + "api/answer", data=json.dumps(body, ensure_ascii=False).encode(),
                                  headers={"Content-Type": "application/json", "Origin": url.rstrip("/"),
                                           "X-Delivery-Token": data["csrf"]})
            try:
                with opener.open(req, timeout=5) as response:
                    return response.status
            except error.HTTPError as exc:
                exc.close()
                return exc.code

        self.assertEqual(answer("x" * 33_000), 400)
        self.assertEqual(answer("核" * 2001), 409)
        self.assertEqual(snapshot()["state"]["decisions"][card["id"]]["status"], "open")
        note = "现场复核" * 500
        self.assertEqual(answer(note), 202)
        self.assertEqual(snapshot()["state"]["decisions"][card["id"]]["answer"]["note"], note)

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional for dashboard rendering tests")
    def test_evidence_states_are_distinct_before_signoff(self):
        script = (ROOT / "delivery_orchestrator/ui/pipeline.js").read_text(encoding="utf-8")
        checks = """
const assert = require('assert').strict;
const copy = key => key;
let language = "en";
const state = { phase: "acceptance", operation: {status: "waiting"}, stage_evidence: {},
                ledger: {a: {status: "manual"}, b: {status: "failed"}} };
const label = () => evidenceStatus(state, "acceptance");
assert.equal(label(), "failed · Awaiting manual check");
language = "zh";
assert.equal(label(), "failed · 待人工核验");
state.ledger.b.status = "passed";
assert.equal(label(), "待人工核验");
state.ledger.a.status = "deferred";
assert.equal(label(), "已延后");
state.operation.status = "external";
assert.equal(label(), "等待外部证据");
state.operation.status = "running";
assert.equal(label(), "running");
state.operation.status = "failed";
assert.equal(label(), "failed");
state.stage_evidence.acceptance = {versions: {}};
state.phase = "release_request";
assert.equal(label(), "已通过");
"""
        subprocess.run(["node", "-"], input=(script + checks).encode(), check=True, timeout=10)
