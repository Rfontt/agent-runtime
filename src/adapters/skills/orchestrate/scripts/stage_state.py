"""Derives the orchestrator's next action from a workflow projection.

The projection is what ``workflow.find`` returns. One state maps to exactly one
action, and the action names the script to run next, so the loop survives a crash
between any two steps: reading the workflow again is the whole of the recovery.

``next_action(projection)`` is pure; ``stage-state.py`` is the CLI that fetches the
projection and prints the result.
"""

from __future__ import annotations

from typing import Dict, Optional

SKILLS = ".agents/skills"

GATES = {
    "GRILLING": "grill-gate",
    "PLANNING": "plan-gate",
    "IMPLEMENTING": "implement-gate",
}

WORK = {
    "GRILLING": "grill",
    "PLANNING": "plan",
    "IMPLEMENTING": "lanes",
}

NEXT = {
    "start": SKILLS + "/grill-me/scripts/detect-triggers.py -",
    "grill": SKILLS + "/grill-me/scripts/ask-questions.py",
    "grill-gate": SKILLS + "/orchestrate/scripts/verify-phase.py",
    "advance": SKILLS + "/orchestrate/scripts/advance-phase.py",
    "plan": SKILLS + "/orchestrate/scripts/dispatch-stage.py",
    "plan-gate": SKILLS + "/orchestrate/scripts/verify-phase.py",
    "lanes": SKILLS + "/orchestrate/scripts/lane-open.py",
    "implement-gate": SKILLS + "/orchestrate/scripts/verify-phase.py",
    "rework": SKILLS + "/orchestrate/scripts/rework-phase.py",
}


class StageStateError(Exception):
    """Raised when a projection cannot be mapped to exactly one action."""


def next_action(projection: Optional[dict]) -> Dict[str, object]:
    if projection is None:
        return _state("start", "no workflow yet")

    phases = projection.get("phases") or []
    if not phases:
        raise StageStateError("workflow has no phases: " + str(projection.get("workflowId")))

    last = phases[-1]
    phase_type = last.get("phaseType")
    state = last.get("state")

    if phase_type not in WORK:
        raise StageStateError("unknown phase type: " + str(phase_type))

    action = _action_for(phase_type, state)
    return _state(action, _reason(action, phase_type, state), projection, last)


def _action_for(phase_type: str, state: str) -> str:
    if state == "REPROVED":
        return "rework"
    if state == "IN_PROGRESS":
        return WORK[phase_type]
    if state == "AWAITING_APPROVAL":
        return GATES[phase_type]
    if state in ("APPROVED", "COMPLETED"):
        return "done" if phase_type == "IMPLEMENTING" else "advance"
    raise StageStateError("unknown phase state: " + str(state))


def _reason(action: str, phase_type: str, state: str) -> str:
    if action == "done":
        return "IMPLEMENTING is concluded; the workflow has nothing left to run"
    if action == "rework":
        return phase_type + " was reproved; choose revise or redo"
    if action == "advance":
        return phase_type + " is concluded; the next phase does not exist yet"
    return phase_type + " is " + state.lower().replace("_", " ")


def _state(action: str, reason: str, projection: Optional[dict] = None, phase: Optional[dict] = None) -> Dict[str, object]:
    state: Dict[str, object] = {"action": action, "reason": reason}
    if projection:
        state["workflowId"] = projection.get("workflowId")
    if phase:
        state["phaseId"] = phase.get("phaseId")
        state["phaseType"] = phase.get("phaseType")
        state["state"] = phase.get("state")
    if action in NEXT:
        state["next"] = {"command": "python3 " + NEXT[action], "args": _args(action, projection, phase)}
    return state


def _args(action: str, projection: Optional[dict], phase: Optional[dict]) -> Dict[str, object]:
    if action == "start":
        return {}
    args: Dict[str, object] = {}
    if projection:
        args["workflowId"] = projection.get("workflowId")
    if phase and action in ("grill", "grill-gate", "plan", "plan-gate", "lanes", "implement-gate"):
        args["phaseId"] = phase.get("phaseId")
    return args
