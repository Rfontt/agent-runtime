"""Print or write the lane plan for an approved PLANNING result.

Reads the workflow through the MCP server, derives the lanes and stops. It never
creates a worktree, a branch or a pane; `lane-open.py` does that from this JSON.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional
from uuid import UUID

import lane_plan
from mcp_client import McpToolError, call_tool


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Derive the lanes of an approved plan.")
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--slug", required=True, help="branch prefix, for example feat/withdraw")
    parser.add_argument("--worktrees", default="", help="directory that will hold the lane worktrees")
    parser.add_argument("--base-branch", default="main", help="branch the first wave starts from")
    parser.add_argument("--out", default="", help="write the JSON here instead of stdout")
    args = parser.parse_args(argv)

    try:
        UUID(args.workflow)
    except ValueError:
        print("workflow: not a uuid: " + args.workflow, file=sys.stderr)
        return 2
    try:
        projection = call_tool("workflow.find", {"workflowId": args.workflow})
    except McpToolError as error:
        if "WORKFLOW_NOT_FOUND" in str(error):
            print("workflow: " + str(error), file=sys.stderr)
            return 3
        print("mcp: " + str(error), file=sys.stderr)
        return 1

    plan = _planning(projection)
    if plan is None:
        print("phase: no PLANNING result", file=sys.stderr)
        return 3
    target = plan.get("target") or {}
    root = str(target.get("root") or "")
    worktrees = args.worktrees or (root.rstrip("/") + "-wt")
    try:
        derived = lane_plan.build(plan, args.slug, root, worktrees, args.base_branch)
    except lane_plan.LanePlanError as error:
        print(str(error), file=sys.stderr)
        return 2
    text = json.dumps(derived, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(args.out)
    else:
        print(text)
    return 0


def _planning(projection: dict) -> Optional[dict]:
    for phase in reversed(projection.get("phases") or []):
        if phase.get("phaseType") == "PLANNING" and isinstance(phase.get("result"), dict):
            return phase["result"]
    return None


if __name__ == "__main__":
    sys.exit(main())
