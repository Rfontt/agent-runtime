"""Prints the orchestrator's next action for a workflow.

Exit 0 with the stage-state JSON, 1 when the MCP server fails, 2 when the
projection cannot be mapped, 3 when the workflow does not exist.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional
from uuid import UUID

import stage_state
from mcp_client import McpToolError, call_tool


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="What the orchestrator does next.")
    parser.add_argument("--workflow", help="workflowId; omit to start a new workflow")
    args = parser.parse_args(argv)

    if not args.workflow:
        args.workflow = _only_workflow()

    if not args.workflow:
        print(json.dumps(stage_state.next_action(None), indent=2))
        return 0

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
        print(json.dumps(stage_state.next_action(projection), indent=2))
    except stage_state.StageStateError as error:
        print("workflow: " + str(error), file=sys.stderr)
        return 2
    return 0


def _failure(message: str) -> int:
    if "WORKFLOW_NOT_FOUND" in message:
        print("workflow: " + message, file=sys.stderr)
        return 3
    print("mcp: " + message, file=sys.stderr)
    return 1


def _only_workflow() -> str:
    import glob
    import os

    workspace = os.environ.get("AGENT_RUNTIME_WORKSPACE") or os.getcwd()
    files = sorted(glob.glob(os.path.join(workspace, ".agent-runtime", "workflows", "*.json")))
    return os.path.splitext(os.path.basename(files[0]))[0] if len(files) == 1 else ""


if __name__ == "__main__":
    sys.exit(main())
