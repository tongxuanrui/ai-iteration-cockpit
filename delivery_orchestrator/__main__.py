from __future__ import annotations

import argparse
from collections import Counter
import json
import sys
import time
from pathlib import Path

if __name__ == "__main__" and sys.version_info < (3, 11):
    sys.exit("AI Iteration Cockpit requires Python 3.11 or later. Check your interpreter with python --version.")

from . import __version__
from .agent_cli import PROVIDERS, preset, probe
from .contracts import DeliveryError, parse_config, parse_plan, read_json
from .engine import Engine
from .pipeline import PipelineEngine, advance_or_view, engine_for
from .pipeline_contracts import parse_pipeline_config
from .pipeline_demo import WMS_BASIC_PLAN, WMS_REQUIREMENT, WMS_TITLE, demo_settings
from .pipeline_scaffold import scaffold_full
from .server import serve
from .store import Store


def scaffold(directory: Path, full: bool = False, agent: str | None = None, *,
             agent_api: str | None = None, planner_api: str | None = None):
    if planner_api and not full:
        raise DeliveryError("--planner-api requires --full")
    if agent_api is not None or planner_api is not None:
        from .agent_api import PRESETS, api_template
        for name in (agent_api, planner_api):
            if name is not None and name not in PRESETS:
                raise DeliveryError("Unknown agent API provider. Use list-agents for available presets.")
    directory.mkdir(parents=True, exist_ok=True)
    files = {
        "delivery.json": {
            "schema": 1,
            "repo": "../your-repository",
            "base": "main",
            "workflow": {"parallelism": 2, "approvals": ["plan", "candidate"]},
            "executor": {
                "kind": "command", "command": ["codex", "exec", "--sandbox", "workspace-write", "-"],
                "timeout_seconds": 900,
            },
            "verifier": {"kind": "command", "command": []},
            "publisher": {"kind": "local"},
        },
        "plan.json": {
            "schema": 1,
            "slices": [{"id": "first-slice", "task": "Implement the requirement.", "scopes": ["src"]}],
        },
    }
    if full:
        files = scaffold_full()
    if agent:
        files["delivery.json"]["executor"] = preset(agent)
    if agent_api:
        files["delivery.json"]["executor"] = api_template(agent_api, editing=True)
    if planner_api:
        files["delivery.json"]["planner"] = api_template(planner_api, editing=False)
        # Keep the generated task plan visible for review before any execution.
        files["delivery.json"]["workflow"]["delegate"] = []
        for unused in ("outline.md", "design.md", "questions.json", "plan.example.json"):
            files.pop(unused, None)
    if any((directory / filename).exists() for filename in (*files, "requirement.md")):
        raise DeliveryError("Scaffold files already exist. Choose a new directory")
    for filename, document in files.items():
        with (directory / filename).open("x", encoding="utf-8") as handle:
            if isinstance(document, str):
                handle.write(document)
            else:
                json.dump(document, handle, indent=2)
                handle.write("\n")
    with (directory / "requirement.md").open("x", encoding="utf-8") as handle:
        handle.write("# Requirement\n\nDescribe the change and its acceptance conditions.\n")
    print(f"Scaffold created in {directory.resolve()}")
    if agent_api or planner_api:
        print("Set API endpoints, model IDs where required, and credentials via environment variables.")
    if agent_api:
        print("List exact paths in executor.files. Only approved paths in the current task can be shared.")
    if full:
        (directory / "evidence").mkdir(exist_ok=True)
        print("Edit delivery.json: set repositories, local base/test_base/release_base branches and slice_verifier.command.")
        print("Set the planner inputs and connect your build, deployment and acceptance reports.")
    else:
        print("Edit delivery.json: set repo, base and verifier.command. Set tasks and allowed paths in plan.json.")
    print("Replace requirement.md with the confirmed requirement. See docs/setup.md or docs/setup.zh-CN.md.")


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(prog="python -m delivery_orchestrator")
    cli.add_argument("--version", action="version",
                     version=f"AI Iteration Cockpit {__version__} (Python {sys.version.split()[0]})")
    cli.add_argument("--state-dir", type=Path, default=Path(".delivery"), help="Keep this outside the source repo")
    cmds = cli.add_subparsers(dest="command", required=True)
    init = cmds.add_parser("init", help="Generate editable config, plan and requirement")
    init.add_argument("directory", type=Path)
    init.add_argument("--full", action="store_true", help="Generate a full delivery scaffold")
    tools = init.add_mutually_exclusive_group()
    tools.add_argument("--agent", choices=PROVIDERS, help="Coding CLI preset (codebuddy = WorkBuddy Code CLI)")
    tools.add_argument("--agent-api", metavar="PROVIDER", help="API file editor preset. See list-agents.")
    init.add_argument("--planner-api", metavar="PROVIDER", help="API planner for --full. See list-agents.")
    cmds.add_parser("list-agents", help="List coding CLI and API presets without any network requests")
    api = cmds.add_parser("check-agent-api", help="Validate API configuration and optionally send a test prompt")
    api.add_argument("--config", type=Path, required=True)
    api.add_argument("--role", choices=("executor", "planner"), default="executor")
    api.add_argument("--repository", help="Check the executor for this registered repository")
    api.add_argument("--live", action="store_true", help="Send a small synthetic prompt (may incur charges)")
    check = cmds.add_parser("check-agent", help="Check local CLI version and flags without sending a task")
    check.add_argument("provider", choices=PROVIDERS, help="codebuddy = WorkBuddy Code CLI")
    demo = cmds.add_parser("demo", help="Start a simulated iteration")
    demo.add_argument("--ui", action="store_true")
    demo.add_argument("--full", action="store_true", help="Use the end-to-end orchestration")
    demo.add_argument("--fail-first", action="store_true", help="Demonstrate failed verification and retry")
    run = cmds.add_parser("run", help="Freeze a plan for a real repository")
    run.add_argument("--config", type=Path, required=True)
    run.add_argument("--plan", type=Path, help="Slice plan for schema 1 configurations")
    run.add_argument("--requirement", type=Path, required=True)
    run.add_argument("--title", required=True)
    start = run.add_mutually_exclusive_group()
    start.add_argument("--ui", action="store_true")
    start.add_argument("--prepare-only", action="store_true",
                       help="Save the iteration and print a brief summary without advancing it")
    ui = cmds.add_parser("serve", help="Open or reopen an iteration in the browser")
    ui.add_argument("id")
    for cmd in (demo, run, ui):
        cmd.add_argument("--no-browser", action="store_true", help="Print the local URL")
        cmd.add_argument("--port", type=int, default=0, help="Use 0 to choose a free port")
    for name in ("status", "advance", "approve", "retry", "answer", "pause", "resume", "watch", "import-design"):
        cmd = cmds.add_parser(name)
        cmd.add_argument("id")
        if name == "status":
            cmd.add_argument("--brief", action="store_true", help="Only show phase and task counts")
        elif name == "approve":
            cmd.add_argument("subject", help="The current approval subject shown by status")
        elif name == "answer":
            cmd.add_argument("card")
            cmd.add_argument("subject")
            cmd.add_argument("option")
            cmd.add_argument("--note", default="")
        elif name == "import-design":
            cmd.add_argument("file", type=Path)
        elif name == "watch":
            cmd.add_argument("--interval", default=10, type=int)
    return cli


def brief(state: dict) -> dict:
    """Keep project details, prompts, file paths and error text out of chat."""
    return {
        "id": state["id"], "mode": state["mode"], "phase": state["phase"],
        "operation": state["operation"]["status"], "paused": state.get("paused", False),
        "jobs": dict(Counter(job["status"] for job in state["jobs"].values())),
    }


def main() -> int:
    args = parser().parse_args()
    try:
        if args.command == "init":
            scaffold(args.directory, args.full, args.agent, agent_api=args.agent_api, planner_api=args.planner_api)
            return 0
        if args.command == "list-agents":
            from .agent_http import PRESETS
            print(json.dumps({"cli": PROVIDERS, "api": PRESETS}, indent=2))
            return 0
        if args.command == "check-agent-api":
            from .agent_api import check_api
            document = read_json(args.config)
            config = document.get(args.role)
            if args.repository is not None:
                repos = document.get("repositories")
                if (args.role != "executor" or not isinstance(repos, dict)
                        or not isinstance(repos.get(args.repository), dict)):
                    raise DeliveryError("Choose a registered repository for executor checks")
                config = repos[args.repository].get("executor", config)
            if not isinstance(config, dict) or config.get("kind") != "agent-api":
                raise DeliveryError("The selected role does not use an agent API")
            print(json.dumps(check_api(config, editing=args.role == "executor", live=args.live), indent=2))
            return 0
        if args.command == "check-agent":
            print(json.dumps(probe(args.provider), indent=2))
            return 0

        if args.command == "run":
            document = read_json(args.config)
            full = document.get("schema") == 2
            requirement = args.requirement.read_text(encoding="utf-8-sig")
            if not requirement.strip():
                raise DeliveryError("The requirement is empty")
            if full:
                if args.plan:
                    raise DeliveryError("Schema 2 uses the planner adapter to produce the slice plan")
                settings = parse_pipeline_config(document, args.config.resolve(), args.state_dir)
            else:
                settings = parse_config(document, args.config.resolve())
                if args.state_dir.resolve().is_relative_to(Path(settings["repo"])):
                    raise DeliveryError("Use a state directory outside the source repository")
                if args.plan is None:
                    raise DeliveryError("Schema 1 requires --plan")
                plan = parse_plan(read_json(args.plan))

        store = Store(args.state_dir)
        if args.command == "demo":
            requirement = WMS_REQUIREMENT
            if args.full:
                engine = PipelineEngine(store)
                run_id = engine.create_full(demo_settings(args.fail_first), requirement, WMS_TITLE, demo=True)
            else:
                engine = Engine(store)
                settings = {"approvals": ["plan", "candidate"], "parallelism": 2, "fail_first": args.fail_first}
                run_id = engine.create(settings, parse_plan(WMS_BASIC_PLAN), requirement, WMS_TITLE, demo=True)
        elif args.command == "run":
            engine = PipelineEngine(store) if full else Engine(store)
            run_id = engine.create_full(settings, requirement, args.title) if full else engine.create(
                settings, plan, requirement, args.title,
            )
        else:
            run_id = args.id
            engine = engine_for(store, run_id)

        if args.command == "run" and args.prepare_only:
            print(json.dumps(brief(store.get(run_id)), indent=2))
            return 0

        if args.command == "serve" or getattr(args, "ui", False):
            print(f"Iteration {run_id}", flush=True)
            serve(engine, run_id, args.port, open_browser=not args.no_browser)
            return 0

        if args.command == "approve":
            engine.approve(run_id, args.subject)
        if args.command == "retry":
            engine.retry(run_id)
        if args.command in ("answer", "pause", "resume", "watch", "import-design") and not isinstance(engine, PipelineEngine):
            raise DeliveryError("This action requires a full delivery iteration")
        if args.command == "answer":
            engine.answer(run_id, args.card, args.subject, args.option, args.note)
        if args.command == "import-design":
            engine.import_design(run_id, args.file.read_text(encoding="utf-8-sig"))
        if args.command in ("pause", "resume"):
            engine.set_paused(run_id, args.command == "pause")
        if args.command == "watch":
            if not 2 <= args.interval <= 3600:
                raise DeliveryError("Watch interval must be between 2 and 3600 seconds")
            last = None
            while True:
                state = advance_or_view(engine, run_id)
                summary = state["phase"], state["operation"]["status"], state["paused"]
                if summary != last:
                    print(" / ".join(map(str, summary)), flush=True)
                    last = summary
                if state["phase"] == "complete":
                    break
                time.sleep(args.interval)
        elif args.command in ("advance", "approve", "retry", "run", "answer", "resume") or (
            args.command == "demo" and args.full
        ):
            state = advance_or_view(engine, run_id)
        else:
            state = engine.store.get(run_id)

        state.pop("settings", None)
        state.pop("requirement", None)
        output = brief(state) if args.command == "status" and args.brief else state
        print(json.dumps(output, ensure_ascii=True, indent=2))
        if state["operation"]["status"] == "failed" or any(
            job["status"] == "failed" for job in state["jobs"].values()
        ):
            return 1
        return 0
    except (DeliveryError, OSError) as exc:
        print(f"Delivery: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
