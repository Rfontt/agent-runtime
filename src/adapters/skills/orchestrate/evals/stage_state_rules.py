"""Stage-state rules: one workflow state, one action."""

from __future__ import annotations

from typing import Optional

from stage_state import StageStateError, next_action

from .harness import expect, raises

WORKFLOW_ID = "7f1c1b1e-0000-4000-8000-000000000001"
PHASE_ID = "7f1c1b1e-0000-4000-8000-000000000002"


def _projection(phase_type: str, state: str) -> dict:
    return {
        "workflowId": WORKFLOW_ID,
        "prompt": "probe",
        "state": "IN_PROGRESS",
        "phases": [
            {
                "phaseId": PHASE_ID,
                "phaseType": phase_type,
                "state": state,
                "result": None,
                "feedback": None,
            }
        ],
    }


def _action(phase_type: str, state: str) -> str:
    return str(next_action(_projection(phase_type, state))["action"])


def starts_without_a_workflow() -> Optional[str]:
    return expect(next_action(None)["action"] == "start", "a missing workflow is not a start")


def grilling_in_progress_runs_the_grill() -> Optional[str]:
    return expect(_action("GRILLING", "IN_PROGRESS") == "grill", "GRILLING in progress did not map to grill")


def grilling_awaiting_approval_opens_its_gate() -> Optional[str]:
    return expect(
        _action("GRILLING", "AWAITING_APPROVAL") == "grill-gate",
        "GRILLING awaiting approval did not map to grill-gate",
    )


def planning_in_progress_dispatches_the_planner() -> Optional[str]:
    return expect(_action("PLANNING", "IN_PROGRESS") == "plan", "PLANNING in progress did not map to plan")


def planning_awaiting_approval_opens_its_gate() -> Optional[str]:
    return expect(
        _action("PLANNING", "AWAITING_APPROVAL") == "plan-gate",
        "PLANNING awaiting approval did not map to plan-gate",
    )


def an_approved_phase_advances() -> Optional[str]:
    return expect(_action("GRILLING", "APPROVED") == "advance", "an approved phase did not map to advance")


def a_reproved_phase_is_reworked() -> Optional[str]:
    return expect(_action("PLANNING", "REPROVED") == "rework", "a reproved phase did not map to rework")


def implementing_in_progress_opens_lanes() -> Optional[str]:
    return expect(_action("IMPLEMENTING", "IN_PROGRESS") == "lanes", "IMPLEMENTING in progress did not map to lanes")


def a_concluded_implementing_phase_is_done() -> Optional[str]:
    return expect(_action("IMPLEMENTING", "APPROVED") == "done", "a concluded workflow did not map to done")


def an_unknown_state_is_rejected() -> Optional[str]:
    call = lambda: next_action(_projection("GRILLING", "CONCLUDED"))
    return expect(raises(StageStateError, call), "an unknown state was mapped instead of rejected")


def every_action_except_done_names_a_command() -> Optional[str]:
    states = (
        ("GRILLING", "IN_PROGRESS"),
        ("GRILLING", "AWAITING_APPROVAL"),
        ("PLANNING", "IN_PROGRESS"),
        ("PLANNING", "AWAITING_APPROVAL"),
        ("IMPLEMENTING", "IN_PROGRESS"),
        ("IMPLEMENTING", "AWAITING_APPROVAL"),
        ("GRILLING", "APPROVED"),
        ("PLANNING", "REPROVED"),
    )
    missing = [phase for phase, state in states if "next" not in next_action(_projection(phase, state))]
    return expect(not missing, "actions without a command: " + ", ".join(missing))


RULES = (
    ("STAGE-01", "no workflow starts a workflow", starts_without_a_workflow),
    ("STAGE-02", "GRILLING in progress runs the grill", grilling_in_progress_runs_the_grill),
    ("STAGE-03", "GRILLING awaiting approval opens its gate", grilling_awaiting_approval_opens_its_gate),
    ("STAGE-04", "PLANNING in progress dispatches the planner", planning_in_progress_dispatches_the_planner),
    ("STAGE-05", "PLANNING awaiting approval opens its gate", planning_awaiting_approval_opens_its_gate),
    ("STAGE-06", "an approved phase advances", an_approved_phase_advances),
    ("STAGE-07", "a reproved phase is reworked", a_reproved_phase_is_reworked),
    ("STAGE-08", "IMPLEMENTING in progress opens lanes", implementing_in_progress_opens_lanes),
    ("STAGE-09", "a concluded workflow is done", a_concluded_implementing_phase_is_done),
    ("STAGE-10", "an unknown phase state is rejected", an_unknown_state_is_rejected),
    ("STAGE-11", "every action but done names a command", every_action_except_done_names_a_command),
)
