"""Approve a concluded last phase when needed, then create the next phase."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))

import stage_state
from mcp_client import McpToolError, call_tool

STATE_ERRORS = ("PHASE_NOT_CONCLUDED", "NO_NEXT_PHASE", "NO_PHASE_AWAITING_APPROVAL")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Advance the last phase of a workflow.")
    parser.add_argument("--workflow", required=True)
    args = parser.parse_args(argv)
    try:
        UUID(args.workflow)
    except ValueError:
        print("workflow: not a uuid: " + args.workflow, file=sys.stderr)
        return 2

    try:
        projection = call_tool("workflow.find", {"workflowId": args.workflow})
    except McpToolError as error:
        return _failure(str(error))

    try:
        action = stage_state.next_action(projection)
    except stage_state.StageStateError as error:
        print("phase: " + str(error), file=sys.stderr)
        return 3
    if action.get("action") != "advance":
        print("phase: " + str(action.get("action")) + ", not advance", file=sys.stderr)
        return 3

    last = projection.get("phases", [])[-1]
    try:
        if last.get("state") == "AWAITING_APPROVAL":
            call_tool("phase.approve", {"workflowId": args.workflow})
        advanced = call_tool("phase.advance", {"workflowId": args.workflow})
    except McpToolError as error:
        return _failure(str(error))

    print(json.dumps({
        "phaseId": advanced.get("phaseId"),
        "phaseType": advanced.get("phaseType"),
        "state": advanced.get("state"),
    }))
    return 0


def _failure(message: str) -> int:
    if "WORKFLOW_NOT_FOUND" in message:
        print("workflow: " + message, file=sys.stderr)
        return 3
    if any(token in message for token in STATE_ERRORS):
        print("phase: " + message, file=sys.stderr)
        return 3
    print("mcp: " + message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
