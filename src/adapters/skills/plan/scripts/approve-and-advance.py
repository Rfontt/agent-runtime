"""Approve the PLANNING phase and advance the workflow to IMPLEMENTING.

Approval is a human decision: this script only executes it. It refuses to approve
anything that is not a PLANNING phase awaiting approval, then lets the runtime derive
the next phase type from the flow and prints both payloads.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool
from plan_rules import PLANNING, PlanRuleError, single_phase

APPROVABLE = "AWAITING_APPROVAL"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Approve the PLANNING phase and advance the workflow.")
    parser.add_argument("workflowId")
    parser.add_argument("--timeout", type=float, default=60.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        workflow = call_tool("workflow.find", {"workflowId": args.workflowId}, timeout=args.timeout)
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    try:
        phase = single_phase(workflow, PLANNING)
    except PlanRuleError as error:
        print("gate: " + str(error), file=sys.stderr)
        sys.exit(3)

    if phase.get("state") != APPROVABLE:
        print(
            "gate: PLANNING phase {phase} is {state}, not {expected}; only the human approval may approve it".format(
                phase=phase.get("phaseId"), state=phase.get("state"), expected=APPROVABLE
            ),
            file=sys.stderr,
        )
        sys.exit(3)

    try:
        approved = call_tool("phase.approve", {"workflowId": args.workflowId}, timeout=args.timeout)
        advanced = call_tool("phase.advance", {"workflowId": args.workflowId}, timeout=args.timeout)
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    if approved.get("newState") != "APPROVED":
        print(
            "phase.approve left the phase in " + str(approved.get("newState")),
            file=sys.stderr,
        )
        sys.exit(3)

    print(json.dumps({"approved": approved, "advanced": advanced}, indent=2))


if __name__ == "__main__":
    main()
