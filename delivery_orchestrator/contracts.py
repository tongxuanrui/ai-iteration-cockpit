from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any, Protocol
from dataclasses import dataclass


class DeliveryError(Exception):
    """An operator can resolve the reported problem."""


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise DeliveryError(f"Cannot read JSON from {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise DeliveryError(f"Expected a JSON object in {path}")
    return data


def encode(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fingerprint(data: Any) -> str:
    return hashlib.sha256(encode(data).encode("utf-8")).hexdigest()


def parse_plan(document: dict) -> list[dict]:
    entries = document.get("slices")
    if document.get("schema") != 1 or not isinstance(entries, list) or not entries:
        raise DeliveryError("Expected schema 1 and a nonempty slices list")
    parts: dict[str, dict] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise DeliveryError("Each slice must be an object")
        key = entry.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", key) or key in parts:
            raise DeliveryError(f"Invalid or duplicate slice id: {key!r}")
        task = entry.get("task")
        needs = entry.get("needs", [])
        scopes = entry.get("scopes")
        if not isinstance(task, str) or not task.strip():
            raise DeliveryError(f"Slice {key} needs a task")
        if not isinstance(needs, list) or not all(isinstance(dep, str) for dep in needs):
            raise DeliveryError(f"Invalid dependencies for {key}")
        if not isinstance(scopes, list) or not scopes or not all(valid_scope(item) for item in scopes):
            raise DeliveryError(f"Slice {key} needs repository-relative file or directory scopes")
        parts[key] = dict(id=key, task=task, needs=list(dict.fromkeys(needs)), scopes=scopes)

    ordered = []
    ancestors: dict[str, set[str]] = {}
    for part in parts.values():
        unknown = set(part["needs"]) - parts.keys()
        if unknown:
            raise DeliveryError(f"Unknown dependencies in {part['id']}: {', '.join(sorted(unknown))}")
    while len(ordered) < len(parts):
        ready = [
            part for key, part in parts.items()
            if key not in ancestors and all(dep in ancestors for dep in part["needs"])
        ]
        if not ready:
            raise DeliveryError("The slice plan contains a dependency cycle")
        for part in ready:
            parents = set(part["needs"])
            for dep in part["needs"]:
                parents.update(ancestors[dep])
            for other in ordered:
                if other["id"] not in parents and any(
                    in_scope(left.casefold(), right.casefold()) or in_scope(right.casefold(), left.casefold())
                    for left in part["scopes"] for right in other["scopes"]
                ):
                    raise DeliveryError(f"Overlapping scopes require a dependency: {other['id']}, {part['id']}")
            ancestors[part["id"]] = parents
            ordered.append(part)
    return ordered


def valid_scope(value: Any) -> bool:
    if not isinstance(value, str) or not value or any(char in value for char in "\\:*?[]"):
        return False
    path = PurePosixPath(value)
    return (
        not path.is_absolute()
        and path.as_posix() == value
        and all(part.casefold() not in {".git", ".."} for part in path.parts)
        and value != "."
    )


def in_scope(path: str, scope: str) -> bool:
    return path == scope or path.startswith(scope + "/")


def command_arguments(config: dict, field: str = "command") -> list[str]:
    argv = config.get("command")
    if not isinstance(argv, list) or not argv or not all(isinstance(arg, str) and arg for arg in argv):
        hint = "Use the executable first and put each argument in its own item."
        if field.endswith("verifier.command"):
            hint = ('Use your project test command, e.g. ["{python}", "-m", "unittest", "tests.test_feature"]. '
                    'Replace the example with your own test target and verify that the expected tests run.')
        raise DeliveryError(f"Set {field} to a nonempty array of nonempty strings. {hint}")
    return argv


def adapter_config(value: Any, name: str, default: str | None = None) -> dict:
    if value is None and default:
        return {"kind": default}
    if not isinstance(value, dict) or not isinstance(value.get("kind"), str):
        raise DeliveryError(f"Expected an adapter object for {name}")
    if value["kind"] == "command":
        command_arguments(value, f"{name}.command")
    return value


def parse_config(document: dict, location: Path) -> dict:
    repo, base = document.get("repo"), document.get("base", "main")
    if document.get("schema") != 1 or not isinstance(repo, str) or not repo.strip():
        raise DeliveryError("Expected schema 1 and a local Git repository path")
    if not isinstance(base, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*", base):
        raise DeliveryError("base must name a local branch")
    workflow = document.get("workflow", {})
    if not isinstance(workflow, dict):
        raise DeliveryError("workflow must be an object")
    approvals = workflow.get("approvals", ["plan", "candidate"])
    if not isinstance(approvals, list) or any(item not in ("plan", "candidate") for item in approvals):
        raise DeliveryError("workflow.approvals accepts plan and candidate")
    parallel = workflow.get("parallelism", 2)
    if type(parallel) is not int or not 1 <= parallel <= 16:
        raise DeliveryError("workflow.parallelism must be between 1 and 16")
    publisher = adapter_config(document.get("publisher"), "publisher", "local")
    if publisher["kind"] != "local" and "candidate" not in approvals:
        raise DeliveryError("External publishers require candidate approval")
    return {
        "repo": str((location.parent / Path(repo).expanduser()).resolve()),
        "base": base,
        "approvals": list(dict.fromkeys(approvals)),
        "parallelism": parallel,
        "executor": adapter_config(document.get("executor"), "executor"),
        "verifier": adapter_config(document.get("verifier"), "verifier"),
        "publisher": publisher,
    }


@dataclass(frozen=True)
class SliceRequest:
    iteration_id: str
    slice_id: str
    task: str
    requirement: str
    scopes: tuple[str, ...]
    workspace: Path
    identity: dict[str, str] | None = None
    approved_design: str | None = None
    design_digest: str | None = None


@dataclass(frozen=True)
class Candidate:
    iteration_id: str
    workspace: Path
    base: str
    baseline: str
    commit: str
    title: str


class Executor(Protocol):
    def execute(self, request: SliceRequest) -> None: ...


class Verifier(Protocol):
    def verify(self, candidate: Candidate) -> None: ...


class Publisher(Protocol):
    def publish(self, candidate: Candidate) -> dict[str, str]: ...
