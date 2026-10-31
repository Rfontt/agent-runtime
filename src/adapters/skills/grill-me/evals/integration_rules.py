"""Integration rules: the skill pipeline against the real MCP server.

Each rule opens a throwaway workspace, so the eval never writes into the project being
grilled. The rules fail - not skip - when the runtime cannot be reached: the skill is
worthless if the runtime contract drifts.
"""

from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from typing import Iterator, Optional

from mcp_client import call_tool

from .fixtures import valid_result


@contextmanager
def runtime_workspace() -> Iterator[str]:
    with tempfile.TemporaryDirectory(prefix="grill-me-eval-") as workspace:
        previous = os.environ.get("AGENT_RUNTIME_WORKSPACE")
        os.environ["AGENT_RUNTIME_WORKSPACE"] = workspace
        try:
            yield workspace
        finally:
            if previous is None:
                os.environ.pop("AGENT_RUNTIME_WORKSPACE", None)
            else:
                os.environ["AGENT_RUNTIME_WORKSPACE"] = previous


def create_submitted_workflow(prompt: str) -> dict:
    created = call_tool("workflow.create", {"prompt": prompt})

    persisted = call_tool(
        "phase.setResult",
        {
            "phaseId": created["phaseId"],
            "workflowId": created["workflowId"],
            "result": valid_result(),
        },
    )

    if persisted.get("state") != "AWAITING_APPROVAL":
        raise AssertionError(
            "phase.setResult left the phase in " + str(persisted.get("state"))
        )

    return created


def drives_an_approved_phase_to_planning() -> Optional[str]:
    with runtime_workspace():
        created = create_submitted_workflow("eval approval probe")

        approved = call_tool("phase.approve", {"workflowId": created["workflowId"]})
        if approved.get("newState") != "APPROVED":
            return "phase.approve left the phase in " + str(approved.get("newState"))

        advanced = call_tool(
            "phase.create",
            {"workflowId": created["workflowId"], "phaseType": "PLANNING"},
        )
        if advanced.get("phaseType") != "PLANNING" or advanced.get("state") != "IN_PROGRESS":
            return "phase.create did not append a planning phase"

    return None


def records_a_rejected_phase() -> Optional[str]:
    with runtime_workspace():
        created = create_submitted_workflow("eval rejection probe")

        rejected = call_tool(
            "phase.reject",
            {
                "workflowId": created["workflowId"],
                "feedback": "endpoint_errors is missing the 404 entry",
            },
        )
        if rejected.get("newState") != "REPROVED":
            return "phase.reject left the phase in " + str(rejected.get("newState"))
        if rejected.get("feedback") != "endpoint_errors is missing the 404 entry":
            return "phase.reject dropped the feedback"

    return None


RULES = (
    ("INTEGRATION-01", "an approved phase advances to a planning phase", drives_an_approved_phase_to_planning),
    ("INTEGRATION-02", "a rejected phase is recorded with its feedback", records_a_rejected_phase),
)
