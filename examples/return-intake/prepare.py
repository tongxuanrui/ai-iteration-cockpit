"""Create an isolated Git project and a full-delivery config for the tutorial."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

EXAMPLE = Path(__file__).resolve().parent
COCKPIT = EXAMPLE.parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="A new or empty directory for this exercise")
    parser.add_argument("--copilot", default="copilot", help="Copilot CLI name on PATH or absolute path")
    args = parser.parse_args()
    copilot = shutil.which(args.copilot)
    if not copilot:
        parser.error("Copilot CLI was not found. Supply its executable path with --copilot.")
    work = args.directory.resolve()
    if work.exists() and (not work.is_dir() or any(work.iterdir())):
        parser.error("Use a new or empty directory. Existing projects are never overwritten.")
    app = work / "return-desk"
    config = work / "setup"
    state = work / "state"

    def git(*argv):
        subprocess.run(["git", *argv], cwd=app, check=True)

    shutil.copytree(EXAMPLE / "starter", app, ignore=shutil.ignore_patterns("__pycache__"))
    (app / "returns_checks.py").rename(app / "test_returns.py")
    git("init", "-q", "-b", "main")
    git("-c", "user.name=Tutorial Example", "-c", "user.email=tutorial@example.invalid", "add", ".")
    git("-c", "user.name=Tutorial Example", "-c", "user.email=tutorial@example.invalid", "commit", "-qm", "Return desk before late registration")
    git("branch", "staging")
    subprocess.run([sys.executable, "-m", "delivery_orchestrator", "--state-dir", str(state), "init", str(config), "--full"],
                   cwd=COCKPIT, check=True)
    shutil.copy2(EXAMPLE / "requirement.md", config / "requirement.md")
    config_file = config / "delivery.json"
    settings = json.loads(config_file.read_text(encoding="utf-8"))
    settings["repositories"] = {"app": {"repo": "../return-desk", "base": "main", "test_base": "staging",
                                       "release_base": "main", "forge": {"kind": "local"}}}
    settings["workflow"]["delegate"] = []
    adapter = ["{python}", str(EXAMPLE / "adapter.py")]
    settings["planner"] = {"kind": "command", "command": [*adapter, "plan", copilot], "timeout_seconds": 180}
    settings["executor"] = {"kind": "command", "command": [*adapter, "execute", copilot], "timeout_seconds": 300}
    settings["slice_verifier"] = {"kind": "command", "command": [*adapter, "verify"]}
    settings["checks"] = {
        phase: {"kind": "command", "command": [*adapter, "check", str(state), str(work / "test-environment")]}
        for phase in ("build_check", "deploy_check", "acceptance")
    }
    config_file.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Project: {app}")
    print(f"Configuration: {config_file}")
    print(f"State directory: {state}")


if __name__ == "__main__":
    main()
