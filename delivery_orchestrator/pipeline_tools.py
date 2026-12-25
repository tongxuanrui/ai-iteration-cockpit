"""Adapter exchange and isolated per-repository execution."""
from __future__ import annotations

import json
from pathlib import Path

from .adapters import GitHubPublisher, GitWorkspace, command, git, load_adapter, load_plugin, process
from .contracts import Candidate, DeliveryError, SliceRequest, encode, fingerprint, read_json
from .pipeline_contracts import questions


def result_object(result) -> dict:
    if not isinstance(result, dict):
        raise DeliveryError("An adapter must return a JSON object")
    return result


def run_stage(config: dict, request: dict, directory: Path) -> dict:
    if config["kind"] == "agent-api":
        from .agent_api import plan_with_agent
        return plan_with_agent(config, request)
    if config["kind"] == "plugin":
        return result_object(load_plugin(config, "run_stage").run_stage(request))
    if config["kind"] == "report-file":
        path = Path(config["path"])
        return read_json(path) if path.is_file() else {"status": "waiting", "versions": request["versions"]}
    if config["kind"] == "files":
        phase = request["phase"]
        if phase == "plan":
            return {"plan": read_json(Path(config["plan"]))}
        path = Path(config[phase])
        result = {"content": path.read_text(encoding="utf-8-sig")}
        if phase == "outline" and config.get("questions"):
            result["questions"] = read_json(Path(config["questions"])).get("questions", [])
        return result
    if config["kind"] != "command":
        raise DeliveryError(f"Invalid structured adapter kind: {config['kind']}")
    argv, timeout = command(config)
    try:
        return result_object(json.loads(process(argv, directory, prompt=encode(request), timeout=timeout)))
    except ValueError as exc:
        raise DeliveryError("The adapter did not return valid JSON on stdout") from exc


def check_driver(config: dict) -> None:
    if config["kind"] == "agent-api":
        from .agent_api import api_client
        api_client(config, editing=False)
    elif config["kind"] == "command":
        command(config)
    elif config["kind"] == "plugin":
        load_plugin(config, "run_stage")
    elif config["kind"] == "files":
        for role in ("outline", "design", "plan"):
            if not Path(config[role]).is_file():
                raise DeliveryError(f"Create the configured planner file for {role}")


def active_versions(state: dict) -> dict:
    return {key: candidate["commit"] for key, candidate in state["candidates"].items()}


def design_digest(content: str, requirement_digest: str, revision: int, *, imported: bool = False) -> str:
    # Retain the existing identifiers so saved approvals remain valid across upgrades.
    if imported:
        return fingerprint([content, requirement_digest, revision])
    return fingerprint([content, "design", revision, requirement_digest])


def approved_design(state: dict) -> dict:
    design = state.get("design") or {}
    subject = state["approvals"].get("design_review", {}).get("subject")
    if not design.get("content") or not subject or subject != design.get("digest"):
        raise DeliveryError("The technical design needs approval before execution")
    imported = design.get("source") == "manual import"
    revision = len(state["design_revisions"]) if imported else design["revision"]
    expected = design_digest(design["content"], state["requirement_digest"], revision, imported=imported)
    if expected != subject:
        raise DeliveryError("The technical design changed after approval")
    return design


def request_for(state: dict, phase: str, *, job=None, step=None, **payload) -> dict:
    identity = {"iteration": state["id"], "delivery": state["delivery_id"], "sop": state["delivery_sop"]}
    if job and step:
        identity.update({
            "project": job["repository"], "slice": job["slice"], "unit": job["id"],
            "sop": job["sop_id"], "step": step["id"], "execution": job["execution_id"],
            "branch": f"delivery/{state['id']}/{job['id']}",
        })
        if job.get("commit"):
            identity["commit"] = job["commit"]
    else:
        identity["step"] = phase
    logical = "/".join([state["id"], job["id"], job["execution_id"], step["id"]]) if job and step else f"{state['id']}/{phase}"
    selected = sorted(
        (item for item in state["decisions"].values()
         if item["status"] == "answered" and (not job or (
             item.get("unit") == job["id"] and item.get("execution") == job["execution_id"]
         ))),
        key=lambda item: item["answer"].get("order", 0),
    )
    relevant_answers = {item["question"]: item["answer"] for item in selected}
    history = [{"id": item["id"], "phase": item["owner"], "question": item["question"], **item["answer"]}
               for item in selected]
    return dict(
        schema=2, phase=phase, identity=identity,
        idempotency_key=logical + ("/" + payload["repository"] if "repository" in payload else ""),
        requirement=state["requirement"], answers=relevant_answers, answer_history=history,
        outline=state.get("outline"), design=state.get("design"),
        prior_design=state["design_revisions"][-1] if state["design_revisions"] else None,
        versions=active_versions(state),
        projects={repo: {"baseline": item["base"], "test": item["test"], "release": item["release"]}
                  for repo, item in state["baselines"].items()},
        requests=state["requests"],
        **payload,
    )


def add_question(run: dict, question: dict, owner: str, subject: str, *, action=None, unit=None) -> str:
    key = [run["id"], owner, unit, question["id"], subject]
    if action:
        key.append(action)  # A planner question and a workflow gate can share a name.
    card_id = fingerprint(key)[:20]
    if card_id not in run["decisions"]:
        run["decisions"][card_id] = {
            "id": card_id, "question": question["id"], "title": question["title"],
            "options": question["options"], "owner": owner, "subject": subject, "status": "open",
            "action": action, "unit": unit,
        }
    return card_id


class ProjectWorkspace:
    def __init__(self, store, root: Path):
        self.store = store
        self.root = root

    def git_workspace(self, repo: str) -> GitWorkspace:
        return GitWorkspace(self.root / "repositories" / repo)

    def git_state(self, state: dict, repo: str) -> dict:
        return {
            **state, "settings": state["settings"]["repositories"][repo],
            "baseline": state["baselines"][repo]["base"],
            "order": [unit for unit in state["order"] if state["jobs"][unit]["repository"] == repo],
        }

    def prepare_repositories(self, settings: dict) -> dict:
        all_baselines = {}
        for repo_id, repo in settings["repositories"].items():
            executor = repo["executor"]
            if executor["kind"] == "structured":
                check_driver(executor["driver"])
            else:
                load_adapter("executor", executor)
            load_adapter("verifier", repo["verifier"])
            if repo["forge"]["kind"] == "github":
                GitHubPublisher(repo["forge"])
            elif repo["forge"]["kind"] == "plugin":
                check_driver(repo["forge"])
            GitWorkspace.check_branches(repo, f"repositories.{repo_id}.")

        # Check every repository before cloning any. Freeze the actual commits as before.
        for repo_id, repo in settings["repositories"].items():
            target = Path(repo["repo"])
            baseline = self.git_workspace(repo_id).snapshot(repo)
            refs = {"base": baseline}
            for destination in ("test", "release"):
                ref = repo[f"{destination}_base"]
                refs[destination] = git(target, "rev-parse", "--verify", f"refs/heads/{ref}^{{commit}}")
            all_baselines[repo_id] = refs
        return all_baselines

    def same_repository_ancestors(self, state: dict, unit: dict) -> list[str]:
        ancestry = set()
        work = list(unit["needs"])
        while work:
            key = work.pop()
            if key not in ancestry:
                ancestry.add(key)
                work.extend(state["jobs"][key]["needs"])
        return [
            key for key in state["order"]
            if key in ancestry and state["jobs"][key]["repository"] == unit["repository"]
        ]

    def checkpoint(self, state: dict, job: dict, step: dict, **data) -> dict:
        identity = request_for(state, "slice_sop", job=job, step=step)["identity"]
        if data.get("commit"):
            identity["commit"] = data["commit"]

        def save(run):
            current = run["jobs"][job["id"]]
            current.update(data)
            current["steps"][step["id"]] = {"identity": identity, "status": "passed", **data.get("step_evidence", {})}
            current.pop("step_evidence", None)

        updated = self.store.record(state["id"], "sop.step.passed", encode(identity), save)
        return updated["jobs"][job["id"]]

    def step_questions(self, state: dict, job: dict, step: dict, found: list[dict], subject: str) -> bool:
        card_ids = [
            fingerprint([state["id"], step["id"], job["id"], question["id"], subject])[:20]
            for question in found
        ]
        current = self.store.get(state["id"])["decisions"]
        if all(current.get(card, {}).get("status") == "answered" for card in card_ids):
            return False

        def save(run):
            for question in found:
                card = add_question(run, question, step["id"], subject, unit=job["id"])
                run["decisions"][card]["execution"] = job["execution_id"]
                if step["kind"] == "manual" and step["id"] in job["steps"]:
                    run["decisions"][card]["review_changed"] = True

        self.store.record(state["id"], "decision.requested", f"{job['id']}/{step['id']}", save)
        return True

    @staticmethod
    def diff_digest(path: Path, start: str) -> str:
        git(path, "add", "-A", "--")
        # Bind the exact Git tree to its baseline, independent of diff rendering or text encoding.
        return fingerprint([start, git(path, "write-tree")])

    def review_step(self, state: dict, job: dict, step: dict, diff: str) -> bool:
        subject = fingerprint([job["execution_id"], diff])
        prior = job["steps"].get(step["id"])
        if prior and prior.get("subject") == subject:
            return True
        title = step["title"]
        if prior:
            title = f"Changes since approval. Review again. {title}"
        question = dict(id="review", title=title, options={"approve": "Approve", "retry": "Restart slice"})
        if self.step_questions(state, job, step, [question], subject):
            return False
        self.checkpoint(state, job, step, step_evidence={"subject": subject})
        return True

    def execute(self, state: dict, job: dict) -> dict:
        repo = job["repository"]
        path = Path(job["workspace"])
        workspace = self.git_workspace(repo)
        simulated = state["mode"] == "demo"
        for step in state["settings"]["slice_sop"]:
            latest = self.store.get(state["id"])
            job = latest["jobs"][job["id"]]
            if step["id"] in job["steps"]:
                continue
            if latest["paused"]:
                return {"status": "pending", "resume": True, "message": "Paused before the next SOP step"}
            kind = step["kind"]
            identity = request_for(latest, "slice_sop", job=job, step=step)["identity"]
            self.store.record(state["id"], "sop.step.started", encode(identity), lambda run: None)
            if kind == "prepare":
                if simulated:
                    start = state["baselines"][repo]["base"]
                else:
                    local = {**job, "needs": self.same_repository_ancestors(state, job)}
                    start = workspace.prepare(self.git_state(state, repo), local)
                    git(path, "update-ref", f"refs/heads/{identity['branch']}", "HEAD")
                self.checkpoint(state, job, step, start_commit=start)
            elif kind == "execute":
                session = None
                if not simulated:
                    design = approved_design(latest)
                    executor = state["settings"]["repositories"][repo]["executor"]
                    if executor["kind"] == "structured":
                        outcome = run_stage(executor["driver"], request_for(
                            latest, "slice_sop", job=job, step=step, workspace=str(path), task=job["task"],
                            scopes=job["scopes"], session=job.get("session"),
                        ), path)
                        session = outcome.get("session", job.get("session"))
                        if session is not None and (not isinstance(session, str) or len(session) > 512):
                            raise DeliveryError("Executor returned an invalid session reference")
                        asked = questions(outcome.get("questions", []))
                        if asked and self.step_questions(state, job, step, asked, job["execution_id"]):
                            return {"status": "waiting", "resume": True, "session": session, "message": "Executor needs a decision"}
                        if outcome.get("status") != "passed":
                            raise DeliveryError("Executor could not complete this SOP step")
                    else:
                        req = SliceRequest(
                            state["id"], job["id"], job["task"], state["requirement"],
                            tuple(job["scopes"]), path, identity,
                            approved_design=design["content"], design_digest=design["digest"],
                        )
                        load_adapter("executor", executor).execute(req)
                self.checkpoint(state, job, step, session=session)
            elif kind == "verify":
                if simulated:
                    verified = fingerprint([job["execution_id"], "verified"])
                else:
                    verified = self.diff_digest(path, job["start_commit"])
                    candidate = Candidate(state["id"], path, "", job["start_commit"], job["start_commit"], state["title"])
                    load_adapter("verifier", state["settings"]["repositories"][repo]["verifier"]).verify(candidate)
                    if self.diff_digest(path, job["start_commit"]) != verified:
                        raise DeliveryError("Slice verifier changed the proposed diff")
                self.checkpoint(state, job, step, verified_diff=verified, step_evidence={"diff": verified})
            elif kind == "manual":
                diff = "simulated" if simulated else self.diff_digest(path, job["start_commit"])
                if not self.review_step(state, job, step, diff):
                    return {"status": "waiting", "resume": True, "message": f"Review {step['id']}"}
            elif kind == "check":
                outcome = run_stage(step["adapter"], request_for(
                    latest, "slice_sop", job=job, step=step, workspace=str(path),
                ), path)
                asked = questions(outcome.get("questions", []))
                if asked and self.step_questions(state, job, step, asked, job["execution_id"]):
                    return {"status": "waiting", "resume": True, "message": f"Decision requested by {step['id']}"}
                if outcome.get("status") != "passed":
                    raise DeliveryError(f"SOP check {step['id']} did not pass")
                self.checkpoint(state, job, step, step_evidence={"report": outcome.get("evidence", {})})
            else:
                if simulated:
                    result = {"commit": fingerprint([job["id"], job["task"], job["start_commit"]]), "files": 1}
                else:
                    diff = self.diff_digest(path, job["start_commit"])
                    if diff != job["verified_diff"]:
                        raise DeliveryError("Slice changed after successful verification")
                    for review in state["settings"]["slice_sop"]:
                        if review["kind"] == "manual" and not self.review_step(state, job, review, diff):
                            return {"status": "waiting", "resume": True, "message": f"Repeat review {review['id']}"}
                    result = workspace.commit(job, job["start_commit"])
                    tree = git(path, "rev-parse", result["commit"] + "^{tree}")
                    if fingerprint([job["start_commit"], tree]) != diff:
                        raise DeliveryError("Committed tree differs from the verified slice")
                    git(path, "update-ref", f"refs/heads/{identity['branch']}", result["commit"])
                self.checkpoint(state, job, step, **result, step_evidence={"commit": result["commit"]})
                return result
        if job.get("commit"):
            return {"commit": job["commit"], "files": job["files"]}
        raise DeliveryError("SOP reached the end without commit evidence")

    def integrate(self, state: dict, attempt: int) -> dict:
        result = {}
        for repo in state["settings"]["repositories"]:
            local = self.git_state(state, repo)
            if not local["order"]:
                continue
            path = self.root / "integrations" / repo / str(attempt)
            sha = (fingerprint([state["jobs"][key]["commit"] for key in local["order"]])
                   if state["mode"] == "demo" else self.git_workspace(repo).integrate(local, path))
            result[repo] = {"commit": sha, "workspace": str(path)}
        return result

    def forge(self, state: dict, repo: str, environment: str, *, observe=False) -> dict:
        settings = state["settings"]["repositories"][repo]
        policy = settings["forge"]
        item = state["candidates"][repo]
        phase = f"{environment}_{'merge' if observe else 'request'}"
        candidate = Candidate(
            f"{state['id']}-{environment}", Path(item["workspace"]), settings[f"{environment}_base"],
            state["baselines"][repo][environment], item["commit"], state["title"],
        )
        if policy["kind"] == "local":
            return {"status": "merged" if observe else "ready", "kind": "local",
                    "commit": candidate.commit, "reference": f"{repo}/{candidate.iteration_id}"}
        if policy["kind"] == "plugin":
            return run_stage(policy, request_for(
                state, phase, repository=repo, candidate={
                    "workspace": str(candidate.workspace), "branch": candidate.base,
                    "baseline": candidate.baseline, "commit": candidate.commit,
                },
            ), candidate.workspace)

        publisher = GitHubPublisher(policy)
        if not observe:
            local = self.git_state(state, repo)
            local["settings"] = {**settings, "publisher": {"kind": "github", "repository": publisher.repo}}
            result = self.git_workspace(repo).publish(local, candidate)
            return {**result, "status": "ready"}
        receipt = state["requests"][environment][repo]
        if receipt.get("kind") != "github" or receipt.get("commit") != candidate.commit:
            raise DeliveryError(f"The {environment} request for {repo} does not match the candidate")
        return publisher.observe(candidate, receipt.get("url"))
