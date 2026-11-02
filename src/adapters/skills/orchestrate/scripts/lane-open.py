"""Open the lanes of an approved plan: worktree, brief, pane and dispatch.

A lane opens only when every lane it waits for has been collected, so the wave order is
a property of the repository rather than of the caller. Without `--execute` it prints
what it would do and touches nothing.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

import lane_brief
import lane_herdr
import lane_plan
import lane_policy
import lane_state
import mcp_client

HARNESS = "codex exec -s workspace-write --dangerously-bypass-hook-trust -C . -o REPORT.md - < TASK.md"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Open the lanes of an approved plan.")
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--slug", required=True, help="branch prefix, for example feat/withdraw")
    parser.add_argument("--worktrees", default="", help="directory that will hold the lane worktrees")
    parser.add_argument("--base-branch", default="main")
    parser.add_argument("--lane", default="", help="open only this lane")
    parser.add_argument("--execute", action="store_true", help="create worktrees and panes")
    args = parser.parse_args(argv)

    try:
        UUID(args.workflow)
        projection = mcp_client.call_tool("workflow.find", {"workflowId": args.workflow})
    except ValueError:
        print("workflow: not a uuid: " + args.workflow, file=sys.stderr)
        return 2
    except mcp_client.McpToolError as error:
        print("mcp: " + str(error), file=sys.stderr)
        return 1

    plan = _planning(projection)
    if plan is None:
        print("phase: no PLANNING result", file=sys.stderr)
        return 3
    root = str((plan.get("target") or {}).get("root") or mcp_client.workspace())
    worktrees = args.worktrees or (root.rstrip("/") + "-wt")
    try:
        derived = lane_plan.build(plan, args.slug, root, worktrees, args.base_branch)
    except lane_plan.LanePlanError as error:
        print(str(error), file=sys.stderr)
        return 2

    state = lane_state.LaneState(root, str(plan["phaseId"]))
    ready = state.ready(derived["lanes"], args.lane)
    if not ready:
        print(json.dumps(state.summary(derived["lanes"]), indent=2))
        return 0 if state.closed(derived["lanes"]) else 3

    for lane in ready:
        if not state.base_exists(root, lane):
            print("lane: {0}: base branch {1} does not exist yet".format(lane["name"], lane["base"]), file=sys.stderr)
            return 3
        if not args.execute:
            state.plan(lane)
            continue
        try:
            _open(root, plan, lane, state)
        except (lane_herdr.HerdrError, subprocess.CalledProcessError, OSError) as error:
            print("lane: {0}: {1}".format(lane["name"], error), file=sys.stderr)
            return 1
    print(json.dumps(state.summary(derived["lanes"]), indent=2))
    return 0


def _open(root: str, plan: Dict[str, Any], lane: Dict[str, Any], state: Any) -> None:
    pane = lane_herdr.create_worktree(root, lane)
    _setup_skills(str(lane["path"]))
    task = _task(plan, lane)
    lane_policy.write(str(lane["path"]), lane_policy.build(plan, task, lane))
    Path(str(lane["brief"])).write_text(lane_brief.render(plan, task, lane), encoding="utf-8")
    _run_script(str(lane["path"]), str(plan["phaseId"]))
    lane_herdr.trust_codex(str(lane["path"]))
    lane_herdr.prompt(pane, "sh run-lane.sh")
    state.opened(lane, pane)


def _task(plan: Dict[str, Any], lane: Dict[str, Any]) -> Dict[str, Any]:
    order = lane["tasks"][0]
    return next(task for task in plan["tasks"] if task["order"] == order)


def _setup_skills(path: str) -> None:
    script = Path(mcp_client.REPO_ROOT) / ".agent-runtime" / "setup-skills"
    subprocess.run(["bash", str(script), path], check=True, capture_output=True, text=True)


def _run_script(path: str, phase_id: str) -> None:
    script = (
        "#!/bin/sh\n"
        "set -eu\n"
        'cd "$(dirname "$0")"\n'
        "export GOCACHE=\"$PWD/.agent-runtime/dispatch/" + phase_id + "/.gocache\"\n"
        "exec " + HARNESS + "\n"
    )
    Path(path, "run-lane.sh").write_text(script, encoding="utf-8")


def _planning(projection: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for phase in reversed(projection.get("phases") or []):
        if phase.get("phaseType") == "PLANNING" and isinstance(phase.get("result"), dict):
            return phase["result"]
    return None


if __name__ == "__main__":
    sys.exit(main())
