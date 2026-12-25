"""Versioned delivery policies and structured extension requests."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Protocol

from .contracts import DeliveryError, adapter_config, fingerprint, parse_plan, valid_scope


PHASES = (
    "outline", "design", "plan", "build", "integrate", "test_request", "test_merge",
    "build_check", "deploy_check", "acceptance", "release_request", "release_merge",
    "production_signoff", "complete",
)
CHECKS = ("build_check", "deploy_check", "acceptance")
MANUAL_ONLY = ("production_signoff", "test_merge", "release_merge")
DEFAULT_SOP = [
    {"id": "prepare", "kind": "prepare"},
    {"id": "implement", "kind": "execute"},
    {"id": "self-check", "kind": "verify"},
    {"id": "commit", "kind": "commit"},
]


class StageAdapter(Protocol):
    def run_stage(self, request: dict) -> dict: ...


def key(value, name: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", value):
        raise DeliveryError(f"Invalid {name}: {value!r}")
    return value


def config_object(value, name: str) -> dict:
    if not isinstance(value, dict):
        raise DeliveryError(f"{name} must be an object")
    return value


def branch(value, name: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", value):
        raise DeliveryError(f"{name} must name a local Git branch")
    return value


def structured(value, name: str, *, builtin: str | None = None) -> dict:
    config = adapter_config(value, name)
    allowed = {"command", "plugin"}
    if name == "planner":
        allowed.add("agent-api")
    if builtin:
        allowed.add(builtin)
    if config["kind"] not in allowed:
        raise DeliveryError(f"{name} needs a structured command or plugin")
    return config


def parse_sop(value) -> list[dict]:
    if not isinstance(value, list) or not value:
        raise DeliveryError("slice_sop must be a nonempty array")
    steps = []
    ids = set()
    for item in value:
        config_object(item, "SOP step")
        step_id = key(item.get("id"), "SOP step id")
        kind = item.get("kind")
        if step_id in ids or kind not in ("prepare", "execute", "verify", "check", "manual", "commit"):
            raise DeliveryError(f"Invalid or repeated SOP step {step_id}")
        step = dict(id=step_id, kind=kind)
        if kind == "check":
            step["adapter"] = structured(item.get("adapter"), f"workflow.slice_sop[{len(steps)}].adapter")
        if kind == "manual":
            title = item.get("title", "Review this slice before proceeding")
            if not isinstance(title, str) or not title.strip():
                raise DeliveryError(f"Invalid title for SOP step {step_id}")
            step["title"] = title
        ids.add(step_id)
        steps.append(step)
    kinds = [item["kind"] for item in steps]
    if kinds[0] != "prepare" or kinds[-1] != "commit" or any(
        kinds.count(kind) != 1 for kind in ("prepare", "execute", "verify", "commit")
    ) or kinds.index("execute") > kinds.index("verify"):
        raise DeliveryError("Slice SOP needs one prepare, execute, verify and commit, in that order")
    if "manual" in kinds[:kinds.index("execute")]:
        raise DeliveryError("A manual slice review must follow execution")
    return steps


def local_file(value, name: str, location: Path) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DeliveryError(f"Set a file path for {name}")
    return str((location.parent / Path(value).expanduser()).resolve())


def localize_driver(driver: dict, role: str, location: Path) -> dict:
    if driver["kind"] == "files":
        fields = ("outline", "design", "plan")
        result = {"kind": "files", **{name: local_file(driver.get(name), name, location) for name in fields}}
        if driver.get("questions") is not None:
            result["questions"] = local_file(driver["questions"], "questions", location)
        return result
    if driver["kind"] == "report-file":
        return {"kind": "report-file", "path": local_file(driver.get("path"), role, location)}
    return driver


def parse_pipeline_config(document: dict, location: Path, state_root: Path) -> dict:
    if document.get("schema") != 2:
        raise DeliveryError("Full delivery expects configuration schema 2")
    repositories = config_object(document.get("repositories"), "repositories")
    if not repositories:
        raise DeliveryError("Register at least one repository")
    workflow = config_object(document.get("workflow", {}), "workflow")
    parallel = workflow.get("parallelism", 2)
    if type(parallel) is not int or not 1 <= parallel <= 16:
        raise DeliveryError("workflow.parallelism must be between 1 and 16")
    patrol = workflow.get("patrol")
    if patrol is not None:
        patrol = structured(patrol, "workflow.patrol")
        interval = patrol.get("interval_seconds", 60)
        if type(interval) is not int or not 5 <= interval <= 3600:
            raise DeliveryError("workflow.patrol.interval_seconds must be between 5 and 3600")
    raw_delegation = workflow.get("delegate", [])
    if not isinstance(raw_delegation, list) or any(
        action not in ("freeze_plan", "prepare_test_request", "prepare_release_request") for action in raw_delegation
    ):
        raise DeliveryError("Invalid delegated action")
    checks = config_object(document.get("checks"), "checks")
    normalized = {}
    used_paths = set()
    for repo_id, entry in repositories.items():
        key(repo_id, "repository id")
        config_object(entry, f"repository {repo_id}")
        source = entry.get("repo")
        if not isinstance(source, str) or not source.strip():
            raise DeliveryError(f"Set a local Git checkout for {repo_id}")
        repo = (location.parent / Path(source).expanduser()).resolve()
        if repo in used_paths:
            raise DeliveryError("Each repository registration must point to a distinct checkout")
        if state_root.resolve().is_relative_to(repo):
            raise DeliveryError("Use a state directory outside all registered repositories")
        used_paths.add(repo)
        prefix = f"repositories.{repo_id}."
        base = branch(entry.get("base", "main"), prefix + "base")
        test = branch(entry.get("test_base", base), prefix + "test_base")
        release = branch(entry.get("release_base", base), prefix + "release_base")
        forge = adapter_config(entry.get("forge"), prefix + "forge", "local")
        if forge["kind"] not in ("local", "github", "plugin"):
            raise DeliveryError("Forge must be local, github or plugin")
        if forge["kind"] == "github" and test == release:
            raise DeliveryError("GitHub test and release targets must be distinct branches")
        executor_key = prefix + "executor" if "executor" in entry else "executor"
        verifier_key = prefix + "verifier" if "verifier" in entry else "slice_verifier"
        executor = adapter_config(entry.get("executor", document.get("executor")), executor_key)
        if executor["kind"] == "structured":
            structured(executor.get("driver"), executor_key + ".driver")
        normalized[repo_id] = {
            "repo": str(repo), "base": base, "test_base": test, "release_base": release, "forge": forge,
            "executor": executor,
            "verifier": adapter_config(entry.get("verifier", document.get("slice_verifier")), verifier_key),
        }
    return {
        "repositories": normalized, "parallelism": parallel, "delegate": list(dict.fromkeys(raw_delegation)),
        "planner": localize_driver(structured(document.get("planner"), "planner", builtin="files"), "planner", location),
        "checks": {
            phase: localize_driver(structured(checks.get(phase), f"checks.{phase}", builtin="report-file"), phase, location)
            for phase in CHECKS
        },
        "slice_sop": parse_sop(workflow.get("slice_sop", DEFAULT_SOP)),
        "patrol": patrol,
    }


def parse_delivery_plan(document: dict, repositories: dict) -> list[dict]:
    """Expand a logical slice into work units and reuse the v1 DAG validator."""
    if document.get("schema") != 2 or not isinstance(document.get("slices"), list) or not document["slices"]:
        raise DeliveryError("Expected delivery plan schema 2 with slices")
    logical = {}
    expanded = []
    for entry in document["slices"]:
        config_object(entry, "slice")
        slice_id = key(entry.get("id"), "slice id")
        targets = entry.get("targets")
        needs = entry.get("needs", [])
        risk = entry.get("risk", "normal")
        if slice_id in logical or not isinstance(targets, list) or not targets:
            raise DeliveryError(f"Invalid or duplicated targets for slice {slice_id}")
        if not isinstance(needs, list) or not all(isinstance(dep, str) for dep in needs) or risk not in ("normal", "high"):
            raise DeliveryError(f"Invalid dependencies or risk for {slice_id}")
        logical[slice_id] = []
        used_repositories = set()
        for target in targets:
            config_object(target, f"target on {slice_id}")
            repo = key(target.get("repository"), "target repository")
            scopes = target.get("scopes")
            if repo not in repositories or repo in used_repositories or not isinstance(scopes, list) or not scopes:
                raise DeliveryError(f"Invalid target repository or scopes for {slice_id}")
            if not all(valid_scope(scope) for scope in scopes):
                raise DeliveryError(f"Invalid file scope for {slice_id} in {repo}")
            full_key = f"{slice_id}--{repo}"
            job_id = full_key if len(full_key) <= 40 else full_key[:27] + "-" + fingerprint(full_key)[:12]
            used_repositories.add(repo)
            logical[slice_id].append(job_id)
            expanded.append({
                "id": job_id, "slice": slice_id, "repository": repo, "risk": risk,
                "task": target.get("task", entry.get("task")), "needs": needs, "scopes": scopes,
            })
    jobs = {job["id"]: job for job in expanded}
    validation = []
    for job in expanded:
        missing = set(job["needs"]) - logical.keys()
        if missing:
            raise DeliveryError(f"Unknown dependencies for {job['slice']}: {', '.join(sorted(missing))}")
        dependencies = [unit for dep in job["needs"] for unit in logical[dep]]
        validation.append({
            **job, "needs": dependencies, "scopes": [job["repository"] + "/" + scope for scope in job["scopes"]],
        })
    ordered = parse_plan({"schema": 1, "slices": validation})
    return [{**jobs[item["id"]], "needs": item["needs"]} for item in ordered]


def questions(value) -> list[dict]:
    if not isinstance(value, list):
        raise DeliveryError("An adapter's questions must be an array")
    result = []
    seen = set()
    for item in value:
        config_object(item, "question")
        item_id = key(item.get("id"), "question id")
        title = item.get("title")
        options = item.get("options")
        if item_id in seen or not isinstance(title, str) or not title.strip() or not isinstance(options, dict) or not options:
            raise DeliveryError("Each question needs a unique id, title and options")
        for option, label in options.items():
            key(option, "option")
            if not isinstance(label, str) or not label.strip():
                raise DeliveryError("Each option needs a readable label")
        seen.add(item_id)
        result.append(dict(id=item_id, title=title, options=options))
    return result
