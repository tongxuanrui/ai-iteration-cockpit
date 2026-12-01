"""Fictional, offline demonstration of the full delivery workflow."""
from .pipeline_contracts import DEFAULT_SOP


WMS_TITLE = "WMS cycle-count delivery"
WMS_REQUIREMENT = (
    "Deliver location cycle counting for a fictional warehouse. "
    "A count of 11 against a recorded quantity of 12 for DEMO-001 in Z-01 creates a variance. "
    "Prevent repeated submission and retain the operator decision and verification evidence."
)
COUNT_RULES = "Validate count inputs and record a variance when counted and recorded quantities differ."
COUNT_QUEUE = "Show open location-count tasks and prevent repeated submission in the console."
SERVICE_REVIEW = "Apply the selected variance disposition and capture the decision in the service log."
CONSOLE_REVIEW = "Show the variance decision and its status in the warehouse console."

WMS_BASIC_PLAN = {"schema": 1, "slices": [
    {"id": "count-rules", "task": COUNT_RULES, "scopes": ["count-rules.json"]},
    {"id": "count-queue", "task": COUNT_QUEUE, "scopes": ["count-queue.json"]},
    {"id": "variance-review", "task": CONSOLE_REVIEW, "needs": ["count-rules", "count-queue"],
     "scopes": ["variance-review.json"]},
]}


def demo_settings(fail_first: bool) -> dict:
    return {
        "repositories": {
            name: {"base": "main", "test_base": "staging", "release_base": "main", "forge": {"kind": "local"}}
            for name in ("warehouse-service", "warehouse-console")
        },
        "parallelism": 2,
        "delegate": ["freeze_plan", "prepare_test_request", "prepare_release_request"],
        "slice_sop": [
            *DEFAULT_SOP[:-1],
            {"id": "review", "kind": "manual", "title": "Review the implementation and slice checks"},
            DEFAULT_SOP[-1],
        ],
        "fail_first": fail_first,
        "scenario": "wms-cycle-count",
    }


def demo_stage(state: dict, phase: str) -> dict:
    if state["settings"].get("scenario") != "wms-cycle-count":
        return _legacy_trail_stage(state, phase)
    if phase == "outline":
        return {"content": (
            "The service validates location counts and the console records submissions. "
            "Use fictional inventory Z-01 / DEMO-001 to verify a variance of -1. "
            "Check repeated submissions and confirm the operator disposition."
        ), "questions": [{
            "id": "variance-policy", "title": "How should a count variance be handled?",
            "options": {
                "supervisor-review": "Send to a supervisor for approval",
                "record-only": "Record the variance for later review",
                "recount": "Send the task back for a recount",
            },
        }]}
    if phase == "design":
        decision = next(card for card in state["decisions"].values() if card["question"] == "variance-policy")
        chosen = decision["answer"]["option"]
        policy = {
            "supervisor-review": "Only a supervisor may approve the recorded variance.",
            "record-only": "Store the variance for later review without changing stock.",
            "recount": "Return the task to the operator for another count before resolving the variance.",
        }
        return {"content": (
            "# Warehouse cycle count\n\n"
            "The service records the expected quantity, counted quantity and variance. "
            "The console submits the count and shows its current status. "
            + policy[chosen] + "\n\n"
            "The staging checks confirm repeated submission returns the existing outcome. "
            "A human checks that the chosen variance action and audit entry are visible."
        )}
    if phase == "plan":
        return {"plan": {"schema": 2, "slices": [
            {"id": "count-rules", "task": COUNT_RULES, "targets": [
                {"repository": "warehouse-service", "scopes": ["count-rules.json"]}]},
            {"id": "count-queue", "task": COUNT_QUEUE, "targets": [
                {"repository": "warehouse-console", "scopes": ["count-queue.json"]}]},
            {"id": "variance-review", "needs": ["count-rules", "count-queue"], "targets": [
                {"repository": "warehouse-service", "task": SERVICE_REVIEW, "scopes": ["variance-review.json"]},
                {"repository": "warehouse-console", "task": CONSOLE_REVIEW, "scopes": ["variance-panel.json"]},
            ]},
        ]}}
    versions = {key: item["commit"] for key, item in state["candidates"].items()}
    if phase == "acceptance":
        fail = state["settings"]["fail_first"] and state["operation"]["attempt"] == 1
        return {"versions": versions, "status": "failed" if fail else "passed", "cases": [
            {"id": "duplicate-count-submit", "status": "failed" if fail else "passed"},
            {"id": "variance-audit-review", "status": "manual"},
        ], "evidence": {"source": "simulated cycle-count acceptance"}}
    return {"versions": versions, "status": "passed", "evidence": {"source": "simulated " + phase}}


def _legacy_trail_stage(state: dict, phase: str) -> dict:
    if phase == "outline":
        return {"content": "Define the visitor guide data, interface, and deployment acceptance.", "questions": [
            {"id": "language", "title": "Which language should the visitor guide use first?",
             "options": {"en": "English", "zh": "Chinese", "both": "Both languages"}},
        ]}
    if phase == "design":
        chosen = next(
            card["answer"]["option"] for card in state["decisions"].values()
            if card["question"] == "language"
        )
        return {"content": "The data repository publishes a trail catalog. The app renders a visitor guide. "
                           f"Selected language policy: {chosen}. Stage both repositories and verify the same commits."}
    if phase == "plan":
        return {"plan": {"schema": 2, "slices": [
            {"id": "catalog", "task": "Add the trail catalog.", "targets": [
                {"repository": "park-data", "scopes": ["catalog.json"]}]},
            {"id": "weather", "task": "Add weather labels.", "targets": [
                {"repository": "visitor-app", "scopes": ["weather.json"]}]},
            {"id": "guide", "task": "Integrate the visitor guide contract in both repositories.", "needs": ["catalog", "weather"],
             "targets": [{"repository": "visitor-app", "scopes": ["guide.txt"]},
                         {"repository": "park-data", "scopes": ["schema.json"]}]},
        ]}}
    versions = {key: item["commit"] for key, item in state["candidates"].items()}
    if phase == "acceptance":
        fail = state["settings"]["fail_first"] and state["operation"]["attempt"] == 1
        return {"versions": versions, "status": "failed" if fail else "passed", "cases": [
            {"id": "visitor-guide", "status": "failed" if fail else "passed"},
            {"id": "language-display", "status": "manual"},
        ], "evidence": {"source": "simulated acceptance"}}
    return {"versions": versions, "status": "passed", "evidence": {"source": "simulated " + phase}}
