"""Delivery orchestration from requirement snapshot to production sign-off."""
from __future__ import annotations

from time import time
from uuid import uuid4

from .contracts import DeliveryError, fingerprint
from .engine import Engine, transition
from .pipeline_contracts import CHECKS, PHASES, key, parse_delivery_plan, questions
from .store import WorkerBusy
from .pipeline_tools import ProjectWorkspace, active_versions, add_question, check_driver, design_digest, request_for, run_stage


APPROVE = {"approve": "Approve"}
DELEGATION_ROOT = {
    "freeze_plan": "design_review",
    "prepare_test_request": "design_review",
    "prepare_release_request": "test_merge",
}


def decision_needs_note(card: dict, option: str) -> bool:
    return bool(card.get("note_required")) or option in ("revise", "defer", "confirm")


class PipelineEngine(Engine):
    def workspace(self, state: dict):
        return ProjectWorkspace(self.store, self.store.root / state["id"])

    def create_full(self, settings: dict, requirement: str, title: str, *, demo=False) -> str:
        run_id = uuid4().hex[:16]
        if not title.strip() or len(title) > 150 or not requirement.strip():
            raise DeliveryError("Set a title of 1 to 150 characters and a nonempty requirement")
        if demo:
            baselines = {
                repo: {role: fingerprint([repo, role, "demo"]) for role in ("base", "test", "release")}
                for repo in settings["repositories"]
            }
        else:
            for config in [settings["planner"], *settings["checks"].values()]:
                check_driver(config)
            for step in settings["slice_sop"]:
                if step["kind"] == "check":
                    check_driver(step["adapter"])
            if settings.get("patrol"):
                check_driver(settings["patrol"])
            baselines = ProjectWorkspace(self.store, self.store.root / run_id).prepare_repositories(settings)
        state = {
            "pipeline": 2, "id": run_id, "delivery_id": uuid4().hex, "delivery_sop": uuid4().hex,
            "mode": "demo" if demo else "real", "title": title, "paused": False,
            "settings": settings, "requirement": requirement, "requirement_digest": fingerprint(requirement),
            "baselines": baselines, "baseline": fingerprint(baselines),
            "phase": "outline", "operation": {"status": "pending", "attempt": 0},
            "outline": None, "design": None, "design_revisions": [],
            "plan_digest": None, "order": [], "jobs": {}, "decisions": {}, "approvals": {},
            "candidates": {}, "candidate": None, "evidence": None, "stage_evidence": {},
            "requests": {"test": {}, "release": {}}, "merges": {"test": {}, "release": {}},
            "ledger": {}, "receipt": None, "patrol_last": 0, "answer_sequence": 0,
        }
        self.store.create(state)
        return run_id

    @staticmethod
    def next_phase(state: dict) -> None:
        transition(state, PHASES[PHASES.index(state["phase"]) + 1])

    @staticmethod
    def approve_action(state: dict, action: str, subject: str, actor: str, **data) -> None:
        approval = {"id": uuid4().hex, "subject": subject, "actor": actor, **data}
        state["approvals"][action] = approval

    def gate(self, run: dict, action: str, subject: str, title: str, *, options=None, note=False):
        if run["approvals"].get(action, {}).get("subject") == subject:
            return
        root = DELEGATION_ROOT.get(action)
        source = run["approvals"].get(root) if root else None
        if action in run["settings"]["delegate"] and source:
            self.approve_action(run, action, subject, "delegated", authorized_by=source["id"])
            return
        card = add_question(run, dict(id=action.replace("_", "-"), title=title, options=options or APPROVE),
                            run["phase"], subject, action=action)
        run["decisions"][card]["note_required"] = note
        run["operation"]["status"] = "waiting"

    def import_design(self, run_id: str, content: str) -> None:
        if not isinstance(content, str) or not content.strip() or len(content.encode("utf-8")) > 180_000:
            raise DeliveryError("Use a nonempty UTF-8 technical design up to 180 KB")

        def apply(run):
            if run["phase"] != "design" or run["operation"]["status"] == "running":
                raise DeliveryError("A revision can be imported only while the design is editable")
            attempt = run["operation"]["attempt"]
            digest = design_digest(content, run["requirement_digest"], len(run["design_revisions"]) + 1, imported=True)
            artifact = {"content": content, "digest": digest, "revision": attempt, "source": "manual import"}
            run["design"] = artifact
            run["design_revisions"].append(artifact)
            run["approvals"].pop("design_review", None)
            for card in run["decisions"].values():
                if card["owner"] == "design" and card["status"] == "open":
                    card["status"] = "superseded"
            self.gate(run, "design_review", digest, "Approve the imported technical design or request changes",
                      options={"approve": "Approve", "revise": "Request revision"})
        self.store.record(run_id, "design.imported", "Operator imported a new technical design revision", apply)

    def set_paused(self, run_id: str, paused: bool) -> None:
        def apply(run):
            if run["phase"] == "complete":
                raise DeliveryError("This delivery has completed")
            run["paused"] = paused
        self.store.record(run_id, "delivery.paused" if paused else "delivery.resumed", "", apply)

    def approve(self, run_id: str, subject: str) -> None:
        cards = [card for card in self.store.get(run_id)["decisions"].values()
                 if card["status"] == "open" and card["subject"] == subject and "approve" in card["options"]]
        if len(cards) != 1:
            raise DeliveryError("Select a specific decision and answer")
        self.answer(run_id, cards[0]["id"], subject, "approve", "")

    def answer(self, run_id: str, card_id: str, subject: str, option: str, note: str) -> None:
        if not all(isinstance(field, str) for field in (card_id, subject, option, note)) or len(note) > 2000:
            raise DeliveryError("Invalid decision answer")
        def apply(run):
            card = run["decisions"].get(card_id)
            if not card or card["status"] != "open" or card["subject"] != subject or option not in card["options"]:
                raise DeliveryError("The decision or its subject no longer matches")
            if decision_needs_note(card, option) and not note.strip():
                raise DeliveryError("Add a note to record the evidence or reason for this decision")
            unit = card.get("unit")
            if (unit and (run["phase"] != "build" or run["jobs"][unit]["execution_id"] != card.get("execution"))) or (
                not unit and card["owner"] != run["phase"]
            ):
                raise DeliveryError("The decision no longer belongs to the active workflow")
            run["answer_sequence"] = run.get("answer_sequence", 0) + 1
            card.update(status="answered", answer={
                "option": option, "note": note, "actor": "local operator", "order": run["answer_sequence"],
            })
            if unit:
                if option == "retry" and card["question"] == "review":
                    job = run["jobs"][unit]
                    job.update(status="pending", resume=False, restart_requested=True)
                    for other in run["decisions"].values():
                        if other.get("unit") == unit and other["status"] == "open":
                            other["status"] = "superseded"
                return
            action = card.get("action")
            if action == "design_review" and option == "revise":
                run["design"] = None
            elif action and option == "approve":
                self.approve_action(run, action, subject, "local operator", decision=card_id, note=note)
            elif card.get("case"):
                entry = run["ledger"][card["case"]]
                if card.get("case_digest") != entry.get("case_digest"):
                    raise DeliveryError("The acceptance case changed. Review the current report")
                if option == "confirm" and entry.get("reported_status", entry["status"]) == "manual":
                    entry.update(status="passed", resolution=note)
                elif option == "defer":
                    entry.update(status="deferred", resolution=note)
            if not any(item["status"] == "open" and not item.get("unit") and item["owner"] == run["phase"]
                       for item in run["decisions"].values()):
                run["operation"]["status"] = "pending"
        self.store.record(run_id, "decision.answered", f"{card_id}: {option}", apply)

    def start_slice(self, run: dict, key: str) -> None:
        job = run["jobs"][key]
        if job.pop("resume", False) and not job.pop("restart_requested", False):
            job["status"] = "running"
            return
        job.pop("restart_requested", None)
        super().start_slice(run, key)
        for card in run["decisions"].values():
            if card.get("unit") == key and card["status"] == "open":
                card["status"] = "superseded"
        job.update(steps={}, execution_id=uuid4().hex, commit=None, session=None)

    def wake_slices(self, run_id: str) -> None:
        snapshot = self.store.get(run_id)
        ready = [
            key for key, job in snapshot["jobs"].items() if job["status"] == "waiting" and not any(
                card.get("unit") == key and card["status"] == "open" for card in snapshot["decisions"].values()
            )
        ]
        if ready:
            def resume(run):
                for key in ready:
                    job = run["jobs"][key]
                    if job.get("restart_requested"):
                        job.update(status="pending", resume=False)
                    else:
                        job["status"] = "pending"
            self.store.record(run_id, "slices.resumed", ", ".join(ready), resume)

    def advance(self, run_id: str) -> dict:
        with self.store.worker(run_id):
            self.recover(run_id)
            # A tick performs an external probe once. The next tick polls again.
            tried_external = False
            while True:
                state = self.store.get(run_id)
                phase, status = state["phase"], state["operation"]["status"]
                if state["paused"] or phase == "complete" or status in ("failed", "waiting"):
                    return state
                if status == "external":
                    if tried_external:
                        return state
                    tried_external = True
                    if self.patrol(state):
                        return self.store.get(run_id)
                if phase == "build":
                    self.wake_slices(run_id)
                    if not self.build(self.store.get(run_id)):
                        return self.store.get(run_id)
                else:
                    self.operate(state)
                    if self.store.get(run_id)["operation"]["status"] == "external":
                        tried_external = True

    def patrol(self, state: dict) -> bool:
        config = state["settings"].get("patrol")
        now = int(time())
        if not config or now - state.get("patrol_last", 0) < config.get("interval_seconds", 60):
            return False
        phase = state["phase"]
        try:
            report = run_stage(config, request_for(state, "patrol", observed_phase=phase),
                               self.store.root / state["id"])
            observed = questions(report.get("questions", []))
            event, detail = "patrol.checked", phase
        except Exception as exc:
            observed = []
            event, detail = "patrol.failed", type(exc).__name__

        def apply(run):
            run["patrol_last"] = now
            subject = fingerprint([phase, active_versions(run)])
            for item in observed:
                card = add_question(run, item, phase, subject)
                if run["decisions"][card]["status"] == "open":
                    run["operation"]["status"] = "waiting"

        updated = self.store.record(state["id"], event, detail, apply)
        return updated["operation"]["status"] == "waiting"

    def persist_gate(self, state: dict, action: str, subject: str, title: str, **options):
        def apply(run):
            self.gate(run, action, subject, title, **options)
            if run["operation"]["status"] == "running":
                run["operation"]["status"] = "pending"
        return apply, "gate.evaluated", action

    def phase_result(self, state: dict, phase: str, **payload) -> dict:
        if state["mode"] == "demo":
            from .pipeline_demo import demo_stage
            return demo_stage(state, phase)
        config = state["settings"]["checks"][phase] if phase in CHECKS else state["settings"]["planner"]
        if config["kind"] == "agent-api":
            payload["project_files"] = {
                name: repo["executor"]["files"]
                for name, repo in state["settings"]["repositories"].items()
                if repo["executor"]["kind"] == "agent-api"
            }
        return run_stage(config, request_for(state, phase, **payload), self.store.root / state["id"])

    def content_phase(self, state: dict, phase: str, attempt: int):
        if phase == "outline" and state["outline"]:
            return self.next_phase, "outline.answered", state["outline"]["digest"]
        if phase == "design" and state["design"]:
            digest = state["design"]["digest"]
            if state["approvals"].get("design_review", {}).get("subject") == digest:
                return self.next_phase, "design.frozen", digest
            return self.persist_gate(state, "design_review", digest, "Approve the technical design or request changes",
                                     options={"approve": "Approve", "revise": "Request revision"})
        result = self.phase_result(state, phase)
        content = result.get("content")
        if not isinstance(content, str) or not content.strip():
            raise DeliveryError(f"{phase} adapter returned no content")
        items = questions(result.get("questions", []))
        digest = (design_digest(content, state["requirement_digest"], attempt) if phase == "design"
                  else fingerprint([content, phase, attempt, state["requirement_digest"]]))

        def save(run):
            artifact = {"content": content, "digest": digest, "revision": attempt}
            run[phase] = artifact
            if phase == "design":
                run["design_revisions"].append(artifact)
            for question in items:
                add_question(run, question, phase, digest)
            if items:
                run["operation"]["status"] = "waiting"
            elif phase == "outline":
                self.next_phase(run)
            else:
                self.gate(run, "design_review", digest, "Approve the technical design or request changes",
                          options={"approve": "Approve", "revise": "Request revision"})
        return save, phase + ".generated", digest

    def plan_phase(self, state: dict):
        if state["plan_digest"]:
            digest = state["plan_digest"]
            if state["approvals"].get("freeze_plan", {}).get("subject") == digest:
                return self.next_phase, "plan.frozen", digest
            return self.persist_gate(state, "freeze_plan", digest, "Approve the frozen slice plan")
        result = self.phase_result(state, "plan")
        jobs = parse_delivery_plan(result_object(result.get("plan")), state["settings"]["repositories"])
        digest = fingerprint([jobs, state["design"]["digest"], state["baselines"], state["settings"]["slice_sop"]])

        def save(run):
            run["plan_digest"] = digest
            run["order"] = [job["id"] for job in jobs]
            run["jobs"] = {
                job["id"]: {**job, "sop_id": uuid4().hex, "steps": {}, "status": "pending", "attempt": 0}
                for job in jobs
            }
            if any(job["risk"] == "high" for job in jobs):
                self.gate(run, "high_risk_plan", digest, "Review the high-risk slices")
            run["operation"]["status"] = "waiting" if any(
                card["status"] == "open" and card["owner"] == "plan" for card in run["decisions"].values()
            ) else "pending"
        return save, "plan.proposed", digest

    def delivery_requests(self, state: dict, environment: str):
        action = f"prepare_{environment}_request"
        versions = active_versions(state)
        subject = fingerprint([environment, versions, state["baselines"]])
        if environment == "release" and (
            state["stage_evidence"].get("acceptance", {}).get("versions") != versions
            or any(entry["status"] != "passed" for entry in state["ledger"].values())
        ):
            raise DeliveryError("Release requires verified acceptance and an empty blocking ledger")
        if state["approvals"].get(action, {}).get("subject") != subject:
            return self.persist_gate(state, action, subject, f"Approve preparation of the {environment} change requests")
        workspace = self.workspace(state)
        for repo, commit in versions.items():
            if repo in state["requests"][environment]:
                continue
            if self.store.get(state["id"])["paused"]:
                return self.pending, "delivery.yielded", environment
            result = workspace.forge(state, repo, environment)
            reference = result.get("reference") or result.get("url")
            if result.get("status") != "ready" or result.get("commit") != commit or not isinstance(reference, str):
                raise DeliveryError(f"Invalid {environment} request receipt for {repo}")
            self.store.record(
                state["id"], "change-request.prepared", f"{environment}/{repo}: {commit}",
                lambda run: run["requests"][environment].update({repo: result}),
            )
        return self.next_phase, "change-requests.ready", environment

    def observe_merges(self, state: dict, environment: str):
        versions = active_versions(state)
        subject = fingerprint([versions, state["requests"][environment]])
        action = f"{environment}_merge"
        local = any(state["settings"]["repositories"][repo]["forge"]["kind"] == "local" for repo in versions)
        if local and state["approvals"].get(action, {}).get("subject") != subject:
            return self.persist_gate(state, action, subject, f"Confirm the {environment} change requests were merged")
        workspace = self.workspace(state)
        waiting = False
        for repo, commit in versions.items():
            if repo in state["merges"][environment]:
                continue
            if self.store.get(state["id"])["paused"]:
                return self.pending, "delivery.yielded", environment
            result = workspace.forge(state, repo, environment, observe=True)
            if result.get("commit") != commit:
                raise DeliveryError(f"Merge observation for {repo} did not match the candidate")
            if result.get("status") == "waiting":
                waiting = True
                continue
            if result.get("status") != "merged":
                raise DeliveryError(f"No valid {environment} merge observation for {repo}")
            self.store.record(
                state["id"], "change-request.merged", f"{environment}/{repo}: {commit}",
                lambda run: run["merges"][environment].update({repo: result}),
            )
        if waiting:
            return self.external, "merge.waiting", environment
        return self.next_phase, "merges.confirmed", environment

    @staticmethod
    def pending(run: dict):
        run["operation"]["status"] = "pending"

    @staticmethod
    def external(run: dict):
        run["operation"]["status"] = "external"

    def verify_delivery(self, state: dict, phase: str, attempt: int):
        result = self.phase_result(state, phase, merges=state["merges"])
        status = result.get("status")
        versions = active_versions(state)
        if status not in ("waiting", "failed", "passed") or result.get("versions") != versions:
            raise DeliveryError(f"{phase} must report waiting, failed or passed for the exact candidate commits")
        if status == "waiting":
            return self.external, "check.waiting", phase
        if phase != "acceptance":
            if status != "passed":
                raise DeliveryError(f"{phase} failed")
            def passed(run):
                run["stage_evidence"][phase] = {"versions": versions, "report": result.get("evidence", {})}
                self.next_phase(run)
            return passed, "check.passed", phase
        return self.acceptance(state, result, attempt, versions)

    def acceptance(self, state: dict, report: dict, attempt: int, versions: dict):
        cases = report.get("cases")
        if not isinstance(cases, list) or not cases:
            raise DeliveryError("Acceptance must report at least one case")
        observed = {}
        for item in cases:
            item = result_object(item)
            case = key(item.get("id"), "acceptance case")
            if case in observed or item.get("status") not in ("passed", "failed", "manual"):
                raise DeliveryError("Invalid or repeated acceptance case")
            observed[case] = item
        previous = state["ledger"]
        if set(previous) - observed.keys():
            raise DeliveryError("An existing acceptance case disappeared from the report")
        if report["status"] == "failed" and not any(item["status"] == "failed" for item in observed.values()):
            raise DeliveryError("The failed acceptance report supplies no blocking case")
        digest = fingerprint([versions, attempt, observed])

        def save(run):
            for case, item in observed.items():
                prior = run["ledger"].get(case, {})
                # The attempt and other cases may change without invalidating this particular check.
                case_digest = fingerprint([versions, item])
                same_case = prior.get("case_digest") == case_digest
                if (same_case and item["status"] == "manual" and prior.get("reported_status") == "manual"
                        and prior.get("status") == "passed" and prior.get("resolution")):
                    continue
                entry = {**item, "reported_status": item["status"], "case_digest": case_digest}
                entry.pop("resolution", None)  # Only the operator can supply a resolution.
                run["ledger"][case] = entry
                if same_case and prior.get("status") == "deferred" and item["status"] != "passed":
                    entry.update(status="deferred", resolution=prior.get("resolution"))
                if item["status"] != "passed":
                    choices = {"retry": "Retry verification", "defer": "Record for follow-up"}
                    if item["status"] == "manual":
                        choices["confirm"] = "Confirm manual evidence"
                    card = add_question(run, dict(id=case, title=f"Resolve acceptance case {case}", options=choices),
                                        "acceptance", digest, action="acceptance_case")
                    run["decisions"][card].update(case=case, case_digest=case_digest)
                    if prior.get("resolution") and not same_case:
                        run["decisions"][card]["review_changed"] = True
            if any(case["status"] != "passed" for case in run["ledger"].values()):
                run["operation"]["status"] = "waiting"
            else:
                run["stage_evidence"]["acceptance"] = {"versions": versions, "report": report.get("evidence", {})}
                run["evidence"] = {"commit": fingerprint(versions), "result": "passed", "attempt": attempt}
                self.next_phase(run)
        return save, "acceptance.reported", digest

    def effect(self, state: dict, phase: str, attempt: int):
        if phase in ("outline", "design"):
            return self.content_phase(state, phase, attempt)
        if phase == "plan":
            return self.plan_phase(state)
        if phase == "integrate":
            candidates = self.workspace(state).integrate(state, attempt)
            versions = {repo: item["commit"] for repo, item in candidates.items()}

            def save(run):
                run["candidates"] = candidates
                run["candidate"] = {"commit": fingerprint(versions)}
                self.next_phase(run)
            return save, "candidates.integrated", fingerprint(versions)
        if phase in ("test_request", "release_request"):
            return self.delivery_requests(state, phase.split("_")[0])
        if phase in ("test_merge", "release_merge"):
            return self.observe_merges(state, phase.split("_")[0])
        if phase in CHECKS:
            return self.verify_delivery(state, phase, attempt)
        if phase == "production_signoff":
            subject = fingerprint([active_versions(state), state["merges"]["release"]])
            if state["approvals"].get(phase, {}).get("subject") != subject:
                return self.persist_gate(state, phase, subject, "Sign off production verification", note=True)

            def complete(run):
                run["receipt"] = {"kind": "simulated" if run["mode"] == "demo" else "verified_delivery",
                                  "commit": fingerprint(active_versions(run)), "versions": active_versions(run)}
                self.next_phase(run)
            return complete, "delivery.ready", subject
        raise DeliveryError(f"Unknown delivery phase {phase}")


def result_object(value) -> dict:
    if not isinstance(value, dict):
        raise DeliveryError("An adapter must return a JSON object")
    return value


def advance_or_view(engine: Engine, run_id: str) -> dict:
    try:
        return engine.advance(run_id)
    except WorkerBusy:
        return engine.store.get(run_id)


def engine_for(store, run_id: str):
    return PipelineEngine(store) if store.get(run_id).get("pipeline") == 2 else Engine(store)
