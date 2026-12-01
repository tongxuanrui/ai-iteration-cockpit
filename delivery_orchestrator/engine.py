from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from uuid import uuid4

from .adapters import DemoWorkspace, GitWorkspace, load_adapter
from .contracts import Candidate, DeliveryError, fingerprint
from .store import Store


def new_operation() -> dict:
    return {"status": "pending", "attempt": 0}


def transition(state: dict, phase: str) -> None:
    state["phase"] = phase
    state["operation"] = new_operation()


def reason(exc: Exception) -> str:
    return str(exc) if isinstance(exc, DeliveryError) else type(exc).__name__


class Engine:
    def __init__(self, store: Store):
        self.store = store

    def workspace(self, state: dict):
        if state["mode"] == "demo":
            return DemoWorkspace()
        return GitWorkspace(self.store.root / state["id"])

    def create(self, settings: dict, plan: list[dict], requirement: str, title: str, *, demo=False) -> str:
        run_id = uuid4().hex[:16]
        if not title.strip() or len(title) > 150:
            raise DeliveryError("The iteration title must contain 1 to 150 characters")
        if demo:
            baseline = fingerprint("demo baseline")
        else:
            source = Path(settings["repo"])
            if self.store.root.is_relative_to(source):
                raise DeliveryError("Use a state directory outside the source repository")
            for role in ("executor", "verifier", "publisher"):
                try:
                    load_adapter(role, settings[role])
                except DeliveryError as exc:
                    raise DeliveryError(f"Invalid {role} configuration. {exc}") from exc
            baseline = GitWorkspace(self.store.root / run_id).setup(settings)
        state = {
            "id": run_id, "title": title, "mode": "demo" if demo else "real",
            "phase": "plan_review" if "plan" in settings["approvals"] else "build",
            "baseline": baseline, "requirement": requirement, "settings": settings,
            "plan_digest": fingerprint([settings, requirement, plan, baseline]),
            "order": [part["id"] for part in plan],
            "jobs": {part["id"]: {**part, "status": "pending", "attempt": 0} for part in plan},
            "operation": new_operation(), "approvals": {}, "candidate": None,
            "evidence": None, "receipt": None,
        }
        self.store.create(state)
        return run_id

    def approve(self, run_id: str, subject: str) -> None:
        def apply(state):
            if state["phase"] == "plan_review" and subject == state["plan_digest"]:
                kind, next_phase = "plan", "build"
            elif (
                state["phase"] == "candidate_review"
                and state["evidence"]["commit"] == state["candidate"]["commit"] == subject
            ):
                kind, next_phase = "candidate", "publish"
            else:
                raise DeliveryError("The approval no longer matches the current plan or verified candidate")
            state["approvals"][kind] = {"subject": subject, "actor": "local operator"}
            transition(state, next_phase)

        self.store.record(run_id, "approval.granted", subject, apply)

    def retry(self, run_id: str) -> None:
        def reset(state):
            failed = [job for job in state["jobs"].values() if job["status"] == "failed"]
            if state["phase"] == "build" and failed:
                for job in failed:
                    job.update(status="pending", error=None)
            elif state["operation"]["status"] == "failed":
                state["operation"].update(status="pending", error=None)
            else:
                raise DeliveryError("There is no failed step to retry")

        self.store.record(run_id, "retry.requested", "Retry requested by the local operator", reset)

    def recover(self, run_id: str) -> None:
        state = self.store.get(run_id)
        if state["operation"]["status"] != "running" and all(
            job["status"] != "running" for job in state["jobs"].values()
        ):
            return

        def apply(current):
            for job in current["jobs"].values():
                if job["status"] == "running":
                    job.update(status="failed", error="Interrupted. Retry to start in a fresh checkout")
            if current["operation"]["status"] == "running":
                current["operation"].update(status="failed", error="Interrupted. Retry to reconcile and continue")

        self.store.record(run_id, "worker.interrupted", "Unfinished work is waiting for an operator", apply)

    def advance(self, run_id: str) -> dict:
        with self.store.worker(run_id):
            self.recover(run_id)
            while True:
                state = self.store.get(run_id)
                phase = state["phase"]
                if phase in ("plan_review", "candidate_review", "complete"):
                    return state
                if state["operation"]["status"] == "failed":
                    return state
                if phase == "build":
                    if not self.build(state):
                        return self.store.get(run_id)
                else:
                    self.operate(state)

    def build(self, state: dict) -> bool:
        jobs = state["jobs"]
        run_id = state["id"]
        if any(job["status"] == "failed" for job in jobs.values()):
            return False
        if all(job["status"] == "done" for job in jobs.values()):
            self.store.record(run_id, "slices.complete", "All required slices are ready", lambda run: transition(run, "integrate"))
            return True

        ready = [
            job["id"] for job in jobs.values()
            if job["status"] == "pending" and all(jobs[key]["status"] == "done" for key in job["needs"])
        ][:state["settings"]["parallelism"]]
        if not ready:
            if any(job["status"] == "waiting" for job in jobs.values()):
                return False
            raise DeliveryError("No slice can advance from the recorded state")

        def begin(run):
            for key in ready:
                self.start_slice(run, key)

        running = self.store.record(run_id, "slices.started", ", ".join(ready), begin)
        workspace = self.workspace(running)
        with ThreadPoolExecutor(max_workers=len(ready)) as pool:
            futures = {pool.submit(workspace.execute, running, running["jobs"][key]): key for key in ready}
            for future in as_completed(futures):
                key = futures[future]
                try:
                    result = future.result()
                except Exception as exc:
                    detail = reason(exc)
                    result = {"status": "failed", "error": detail}
                else:
                    detail = result.get("commit") or result.get("message", "Execution paused")
                    result.setdefault("status", "done")
                    result["error"] = None
                self.store.record(
                    run_id, f"slice.{result['status']}", f"{key}: {detail}",
                    lambda run: run["jobs"][key].update(result),
                )
        return True

    def start_slice(self, run: dict, key: str) -> None:
        job = run["jobs"][key]
        attempt = job["attempt"] + 1
        path = self.store.root / run["id"] / "slices" / key / str(attempt)
        job.update(status="running", attempt=attempt, workspace=str(path))

    def operate(self, state: dict) -> None:
        run_id, phase = state["id"], state["phase"]
        attempt = state["operation"]["attempt"] + 1
        state = self.store.record(
            run_id, f"{phase}.started", f"Attempt {attempt}",
            lambda run: run["operation"].update(status="running", attempt=attempt),
        )
        try:
            change, event, detail = self.effect(state, phase, attempt)
        except Exception as exc:
            detail = reason(exc)
            self.store.record(
                run_id, f"{phase}.failed", detail,
                lambda run: run["operation"].update(status="failed", error=detail),
            )
        else:
            self.store.record(run_id, event, detail, change)

    def effect(self, state: dict, phase: str, attempt: int):
        workspace = self.workspace(state)
        path = self.store.root / state["id"] / phase / str(attempt)
        if phase == "integrate":
            sha = workspace.integrate(state, path)

            def integrate(run):
                run["candidate"] = {"workspace": str(path), "commit": sha}
                transition(run, "verify")

            return integrate, "candidate.created", sha

        candidate = Candidate(
            state["id"], Path(state["candidate"]["workspace"]), state["settings"].get("base", "main"),
            state["baseline"], state["candidate"]["commit"], state["title"],
        )
        if phase == "verify":
            workspace.verify(state, candidate, path)

            def verify(run):
                run["evidence"] = {"commit": candidate.commit, "attempt": attempt, "result": "passed"}
                transition(run, "candidate_review" if "candidate" in run["settings"]["approvals"] else "publish")

            return verify, "verification.passed", candidate.commit

        if phase != "publish":
            raise DeliveryError(f"Unknown workflow phase: {phase}")
        if state["evidence"]["commit"] != candidate.commit:
            raise DeliveryError("Verification does not match the candidate commit")
        if "candidate" in state["settings"]["approvals"] and state["approvals"].get("candidate", {}).get("subject") != candidate.commit:
            raise DeliveryError("Approval does not match the candidate commit")
        receipt = workspace.publish(state, candidate)
        if (
            not isinstance(receipt, dict)
            or not isinstance(receipt.get("kind"), str)
            or receipt.get("commit") != candidate.commit
        ):
            raise DeliveryError("The publisher did not return a receipt for the approved commit")

        def publish(run):
            run["receipt"] = receipt
            transition(run, "complete")

        return publish, "delivery.ready", str(receipt.get("url", candidate.commit))
