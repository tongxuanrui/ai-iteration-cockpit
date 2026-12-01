"""Editable, versioned examples for a team's own delivery tools."""
from .pipeline_contracts import DEFAULT_SOP


def scaffold_full() -> dict:
    return {
        "delivery.json": {
            "schema": 2,
            "repositories": {
                "app": {"repo": "../your-app-repository", "base": "main", "test_base": "staging",
                        "release_base": "main", "forge": {"kind": "local"}},
                "data": {"repo": "../your-data-repository", "base": "main", "test_base": "staging",
                         "release_base": "main", "forge": {"kind": "local"}},
            },
            "workflow": {"parallelism": 2, "delegate": ["freeze_plan"], "slice_sop": DEFAULT_SOP},
            "executor": {
                "kind": "command", "command": ["codex", "exec", "--sandbox", "workspace-write", "-"],
                "timeout_seconds": 900,
            },
            "slice_verifier": {"kind": "command", "command": []},
            "planner": {"kind": "files", "outline": "outline.md", "design": "design.md",
                        "plan": "plan.example.json", "questions": "questions.json"},
            "checks": {
                phase: {"kind": "report-file", "path": f"evidence/{phase}.json"}
                for phase in ("build_check", "deploy_check", "acceptance")
            },
        },
        "outline.md": "# Outline\n\nDescribe the decisions and acceptance criteria for this iteration.\n",
        "design.md": "# Technical design\n\nDescribe the repository changes, integration order, and verification.\n",
        "questions.json": {"questions": []},
        "plan.example.json": {
            "schema": 2,
            "slices": [
                {"id": "contract", "task": "Define the data format.",
                 "targets": [{"repository": "data", "scopes": ["schema.json"]}]},
                {"id": "consumer", "task": "Consume the new format.", "needs": ["contract"],
                 "targets": [{"repository": "app", "scopes": ["src"]}]},
            ],
        },
    }
