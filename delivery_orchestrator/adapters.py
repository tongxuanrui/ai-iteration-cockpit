from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .contracts import Candidate, DeliveryError, SliceRequest, command_arguments, fingerprint, in_scope


def process(argv: list[str], directory: Path, *, prompt=None, timeout=600) -> str:
    try:
        result = subprocess.run(
            argv, cwd=directory, input=prompt, stdin=None if prompt is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
            errors="replace", timeout=timeout, check=False,
        )
    except OSError as exc:
        raise DeliveryError(f"Cannot start {Path(argv[0]).name}: {exc.strerror or type(exc).__name__}") from exc
    except subprocess.TimeoutExpired as exc:
        raise DeliveryError(f"{Path(argv[0]).name} timed out after {timeout} seconds") from exc
    if result.returncode:
        raise DeliveryError(f"{Path(argv[0]).name} exited with code {result.returncode}")
    return result.stdout


def git(path: Path, *args: str) -> str:
    try:
        return process(["git", "-c", "core.quotepath=false", *args], path).rstrip("\r\n")
    except DeliveryError as exc:
        raise DeliveryError(f"Git {args[0]}: {exc}") from exc


def command(config: dict) -> tuple[list[str], int]:
    argv = command_arguments(config)
    timeout = config.get("timeout_seconds", 600)
    if type(timeout) is not int or not 1 <= timeout <= 86400:
        raise DeliveryError("timeout_seconds must be between 1 and 86400")
    tool = sys.executable if argv[0] == "{python}" else shutil.which(argv[0])
    if os.name == "nt" and not Path(argv[0]).suffix and (not tool or Path(tool).suffix.lower() != ".exe"):
        shim = Path(tool) if tool else None
        tool = shutil.which(argv[0] + ".exe")
        if not tool and shim and shim.name.lower() == "codex.cmd":
            entry = shim.parent / "node_modules" / "@openai" / "codex" / "bin" / "codex.js"
            node = shim.with_name("node.exe")
            node_executable = str(node) if node.is_file() else shutil.which("node.exe")
            if node_executable and entry.is_file():
                return [str(Path(node_executable).absolute()), str(entry.absolute()), *argv[1:]], timeout
    if not tool or (os.name == "nt" and Path(tool).suffix.lower() != ".exe"):
        raise DeliveryError(f"Use an executable available on this system: {argv[0]}")
    return [str(Path(tool).absolute()), *argv[1:]], timeout


class CommandExecutor:
    def __init__(self, config: dict):
        self.argv, self.timeout = command(config)

    @staticmethod
    def prompt_for(request: SliceRequest) -> str:
        prompt = (
            f"Iteration {request.iteration_id}, slice {request.slice_id}\n"
            f"Allowed repository paths: {', '.join(request.scopes)}\n"
            "Make changes only in this checkout. Leave the changes for the orchestrator to commit.\n"
            f"Slice task:\n{request.task}\n\n"
            f"Requirement context (includes other slices):\n{request.requirement}\n"
        )
        if request.approved_design is not None:
            prompt += (
                f"\nApproved technical design ({request.design_digest}):\n{request.approved_design}\n"
                "Apply this design only to the assigned slice and allowed paths.\n"
            )
        if request.identity:
            prompt += "\nExecution identity:\n" + json.dumps(request.identity, ensure_ascii=False)
        return prompt

    def execute(self, request: SliceRequest) -> None:
        process(self.argv, request.workspace, prompt=self.prompt_for(request), timeout=self.timeout)


class CommandVerifier:
    def __init__(self, config: dict):
        self.argv, self.timeout = command(config)

    def verify(self, candidate: Candidate) -> None:
        process(self.argv, candidate.workspace, timeout=self.timeout)


class LocalPublisher:
    def publish(self, candidate: Candidate) -> dict[str, str]:
        return {"kind": "local", "commit": candidate.commit}


class GitHubPublisher:
    PR_FIELDS = "url,state,baseRefName,headRefName,headRefOid,isCrossRepository,mergeCommit"

    def __init__(self, config: dict):
        self.repo = config.get("repository", "")
        if not isinstance(self.repo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", self.repo):
            raise DeliveryError("Set publisher.repository to the GitHub owner/repo")
        if not shutil.which("gh"):
            raise DeliveryError("Install and authenticate GitHub CLI before enabling the GitHub publisher")
        self.remote = f"https://github.com/{self.repo}.git"

    def publish(self, candidate: Candidate) -> dict[str, str]:
        path = candidate.workspace
        branch = f"delivery/{candidate.iteration_id}"
        head_ref = f"refs/heads/{branch}"
        base_ref = f"refs/heads/{candidate.base}"
        refs = git(path, "ls-remote", "--refs", self.remote, base_ref, head_ref)
        found = {ref: commit for commit, ref in (line.split("\t") for line in refs.splitlines())}
        current = found.get(head_ref)
        if current and current != candidate.commit:
            raise DeliveryError("The remote delivery branch has a different commit")
        # An earlier attempt may have succeeded and the merged branch may already be gone.
        existing = self.find(candidate, branch)
        if existing:
            return existing
        if found.get(base_ref) != candidate.baseline:
            raise DeliveryError("The remote base changed. Start a new iteration from the updated base")
        if not current:
            git(path, "push", f"--force-with-lease={head_ref}:", self.remote, f"{candidate.commit}:{head_ref}")
        try:
            process(
                ["gh", "pr", "create", "--repo", self.repo, "--base", candidate.base, "--head", branch,
                 "--title", candidate.title, "--body", f"Verified and approved commit: {candidate.commit}"],
                path,
            )
        except DeliveryError:
            existing = self.find(candidate, branch)
            if existing:
                return existing
            raise
        receipt = self.find(candidate, branch)
        if not receipt:
            raise DeliveryError("GitHub has not returned the PR yet. Retry to reconcile")
        return receipt

    def find(self, candidate: Candidate, branch: str) -> dict[str, str] | None:
        # Query by the iteration branch alone so that a retargeted PR blocks a duplicate.
        matches = json.loads(process(
            ["gh", "pr", "list", "--repo", self.repo, "--head", branch,
             "--state", "all", "--limit", "2", "--json", self.PR_FIELDS],
            candidate.workspace,
        ))
        if not isinstance(matches, list) or len(matches) > 1:
            raise DeliveryError("Cannot identify a unique GitHub PR for the delivery branch")
        if not matches:
            return None
        pr = matches[0]
        self.check_pr(candidate, pr)
        return {"kind": "github", "commit": candidate.commit, "url": pr["url"]}

    def pr_number(self, url: str) -> str:
        match = isinstance(url, str) and re.fullmatch(
            rf"https://github\.com/{re.escape(self.repo)}/pull/([1-9][0-9]*)", url, re.ASCII | re.IGNORECASE,
        )
        if not match:
            raise DeliveryError("Expected a GitHub PR URL for the configured repository")
        return match[1]

    def check_pr(self, candidate: Candidate, pr: dict, number: str | None = None) -> str | None:
        if not isinstance(pr, dict):
            raise DeliveryError("Expected a GitHub PR object")
        actual_number = self.pr_number(pr.get("url"))
        if (
            (number is not None and actual_number != number)
            or pr.get("isCrossRepository") is not False
            or pr.get("baseRefName") != candidate.base
            or pr.get("headRefName") != f"delivery/{candidate.iteration_id}"
            or pr.get("headRefOid") != candidate.commit
        ):
            raise DeliveryError("GitHub PR does not match the approved request, branches and candidate commit")
        state = pr.get("state")
        if state == "CLOSED":
            raise DeliveryError("GitHub PR was closed without merging. Reopen it or start a new iteration")
        if state == "OPEN" and pr.get("mergeCommit") is None:
            return None
        if state != "MERGED":
            raise DeliveryError("Unexpected GitHub PR state")
        merge = pr.get("mergeCommit")
        oid = merge.get("oid") if isinstance(merge, dict) else None
        if not isinstance(oid, str) or not re.fullmatch(r"[0-9a-f]{40}", oid) or oid == "0" * 40:
            raise DeliveryError("GitHub PR is missing a valid merge commit")
        return oid

    def observe(self, candidate: Candidate, url: str) -> dict[str, str]:
        number = self.pr_number(url)
        report = json.loads(process(
            ["gh", "pr", "view", number, "--repo", self.repo, "--json", self.PR_FIELDS], candidate.workspace,
        ))
        merged = self.check_pr(candidate, report, number)
        if merged is None:
            return {"status": "waiting", "commit": candidate.commit}
        return {"status": "merged", "commit": candidate.commit, "merge_commit": merged, "url": url}


def load_adapter(role: str, config: dict):
    if role == "executor" and config["kind"] == "agent-api":
        from .agent_api import ApiExecutor
        return ApiExecutor(config)
    if role == "executor" and config["kind"] == "agent":
        from .agent_cli import AgentExecutor
        return AgentExecutor(config)
    factory = {
        ("executor", "command"): CommandExecutor,
        ("verifier", "command"): CommandVerifier,
        ("publisher", "github"): GitHubPublisher,
        ("publisher", "local"): lambda _: LocalPublisher(),
    }.get((role, config["kind"]))
    if factory:
        return factory(config)
    if config["kind"] == "plugin":
        method = {"executor": "execute", "verifier": "verify", "publisher": "publish"}[role]
        return load_plugin(config, method)
    raise DeliveryError(f"Unknown {role} kind: {config['kind']}")


def load_plugin(config: dict, method: str):
    entry = config.get("factory", "")
    options = config.get("options", {})
    if not isinstance(entry, str) or ":" not in entry or not isinstance(options, dict):
        raise DeliveryError("Plugins need a module:factory and an options object")
    module, name = entry.split(":", 1)
    try:
        plugin = getattr(importlib.import_module(module), name)(options)
    except Exception as exc:
        raise DeliveryError(f"Cannot load plugin {entry}: {type(exc).__name__}") from exc
    if not callable(getattr(plugin, method, None)):
        raise DeliveryError(f"The configured plugin does not implement {method}")
    return plugin


class GitWorkspace:
    """Each attempt has its own local clone. The source checkout is read-only."""

    def __init__(self, root: Path):
        self.root = root

    @staticmethod
    def check_branches(settings: dict, prefix: str = "") -> None:
        source = Path(settings["repo"])
        if not source.is_dir():
            raise DeliveryError(f"The source directory configured in {prefix}repo does not exist")
        if not shutil.which("git"):
            raise DeliveryError("Install Git and add it to PATH to run a real repository")
        refs = {field: f"refs/heads/{settings[field]}" for field in ("base", "test_base", "release_base")
                if field in settings}
        # A missing ref yields no match. Git failures must remain errors in their own right.
        local = git(source, "for-each-ref", "--format=%(refname)", *refs.values()).splitlines()
        for field, ref in refs.items():
            if ref not in local:
                raise DeliveryError(
                    f"Local branch '{settings[field]}' for {prefix}{field} was not found. "
                    f"Run git branch --list in the repository and set {prefix}{field} to an existing local branch."
                )

    def setup(self, settings: dict) -> str:
        self.check_branches(settings)
        return self.snapshot(settings)

    def snapshot(self, settings: dict) -> str:
        source = Path(settings["repo"])
        git(source, "check-ref-format", "--branch", settings["base"])
        clone = self.root / "source"
        git(source, "show-ref", "--verify", f"refs/heads/{settings['base']}")
        self.clone(source, clone, f"refs/remotes/origin/{settings['base']}")
        return git(clone, "rev-parse", "HEAD")

    @staticmethod
    def clone(source: Path, target: Path, sha: str) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        git(target.parent, "clone", "--no-hardlinks", "--no-checkout", "--", str(source), str(target))
        git(target, "config", "core.autocrlf", "false")
        git(target, "config", "user.name", "Delivery Orchestrator")
        git(target, "config", "user.email", "delivery@example.invalid")
        git(target, "checkout", "--detach", sha)
        # Keep every locally fetched commit reachable even if source branches move.
        git(target, "update-ref", "refs/heads/delivery-snapshot", "HEAD")
        git(target, "remote", "remove", "origin")

    @staticmethod
    def merge(target: Path, job: dict) -> None:
        git(target, "fetch", "--no-tags", "--", job["workspace"], job["commit"])
        try:
            git(target, "merge", "--no-edit", job["commit"])
        except DeliveryError as exc:
            raise DeliveryError(f"Could not integrate slice {job['id']}. Check overlapping changes") from exc

    def prepare(self, state: dict, job: dict) -> str:
        path = Path(job["workspace"])
        self.clone(self.root / "source", path, state["baseline"])
        for dep in job["needs"]:
            self.merge(path, state["jobs"][dep])
        return git(path, "rev-parse", "HEAD")

    def execute(self, state: dict, job: dict) -> dict:
        start = self.prepare(state, job)
        path = Path(job["workspace"])
        request = SliceRequest(
            state["id"], job["id"], job["task"], state["requirement"], tuple(job["scopes"]), path,
        )
        load_adapter("executor", state["settings"]["executor"]).execute(request)
        return self.commit(job, start)

    @staticmethod
    def commit(job: dict, start: str) -> dict:
        path = Path(job["workspace"])
        git(path, "merge-base", "--is-ancestor", start, "HEAD")
        git(path, "reset", "--soft", start)
        git(path, "add", "-A", "--")
        paths = git(path, "diff", "--cached", "--no-renames", "--name-only", "-z", start).split("\0")
        changed = [item for item in paths if item]
        if not changed:
            raise DeliveryError("The executor produced no file changes")
        if any(not any(in_scope(item, scope) for scope in job["scopes"]) for item in changed):
            raise DeliveryError("The executor changed files outside the approved slice scope")
        git(path, "commit", "--no-gpg-sign", "-m", f"Deliver slice {job['id']}")
        return {"commit": git(path, "rev-parse", "HEAD"), "files": len(changed)}

    def integrate(self, state: dict, path: Path) -> str:
        self.clone(self.root / "source", path, state["baseline"])
        for key in state["order"]:
            self.merge(path, state["jobs"][key])
        git(path, "update-ref", "refs/heads/delivery-snapshot", "HEAD")
        return git(path, "rev-parse", "HEAD")

    def verify(self, state: dict, candidate: Candidate, path: Path) -> None:
        self.clone(candidate.workspace, path, candidate.commit)
        verification = Candidate(**{**vars(candidate), "workspace": path})
        load_adapter("verifier", state["settings"]["verifier"]).verify(verification)
        if git(path, "rev-parse", "HEAD") != candidate.commit:
            raise DeliveryError("Verifier changed the checked-out commit")
        # Test reports and caches may be new files in this disposable clone.
        # Changes to the index or tracked files invalidate the result.
        if git(path, "status", "--porcelain", "--untracked-files=no", "--ignore-submodules=untracked"):
            raise DeliveryError("Verifier changed the index or tracked files")

    def publish(self, state: dict, candidate: Candidate) -> dict:
        if git(candidate.workspace, "rev-parse", "HEAD") != candidate.commit:
            raise DeliveryError("Candidate workspace no longer points to the approved commit")
        if git(candidate.workspace, "status", "--porcelain") != "":
            raise DeliveryError("Candidate workspace has uncommitted changes")
        return load_adapter("publisher", state["settings"]["publisher"]).publish(candidate)


class DemoWorkspace:
    def execute(self, state: dict, job: dict) -> dict:
        time.sleep(0.85)
        hashes = [state["jobs"][dep]["commit"] for dep in job["needs"]]
        return {"commit": fingerprint([state["baseline"], job["id"], job["task"], hashes]), "files": 1}

    def integrate(self, state: dict, path: Path) -> str:
        return fingerprint([state["jobs"][key]["commit"] for key in state["order"]])

    def verify(self, state: dict, candidate: Candidate, path: Path) -> None:
        if state["settings"]["fail_first"] and state["operation"]["attempt"] == 1:
            raise DeliveryError("Simulated failing assertion. Retry verification to continue the walkthrough")

    def publish(self, state: dict, candidate: Candidate) -> dict:
        return {"kind": "simulated", "commit": candidate.commit}
