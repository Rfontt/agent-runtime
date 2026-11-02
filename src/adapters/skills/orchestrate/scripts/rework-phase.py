"""Rework a reproved phase and echo the chosen revise-or-redo mode."""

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

STATE_ERRORS = ("NO_PHASE_REPROVED",)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Rework the last phase of a workflow.")
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--mode", required=True, choices=("revise", "redo"))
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
    if action.get("action") != "rework":
        print("phase: " + str(action.get("action")) + ", not rework", file=sys.stderr)
        return 3

    try:
        reworked = call_tool("phase.rework", {"workflowId": args.workflow})
    except McpToolError as error:
        return _failure(str(error))

    print(json.dumps({
        "phaseId": reworked.get("phaseId"),
        "phaseType": action.get("phaseType"),
        "state": reworked.get("newState"),
        "mode": args.mode,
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
