"""Open the lanes of an approved plan: worktree, brief, pane and dispatch.

A lane opens only when every lane it waits for has been collected, so the wave order is
a property of the repository rather than of the caller. A lane that waits for another one
starts from that lane's branch, and the branch carries one commit per collected lane, so
the worktree inherits accepted code instead of re-inventing it. Without `--execute` it
prints what it would do and touches nothing.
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
import lane_state
import mcp_client


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Open the lanes of an approved plan.")
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--slug", required=True, help="branch prefix, for example feat/withdraw")
    parser.add_argument("--worktrees", default="", help="directory that will hold the lane worktrees")
    parser.add_argument("--base-branch", default="", help="branch the first wave starts from; defaults to HEAD")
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
        derived = lane_plan.build(plan, args.slug, root, worktrees, args.base_branch or _head_branch(root))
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
    Path(str(lane["brief"])).write_text(lane_brief.render(plan, task, lane), encoding="utf-8")
    lane_herdr.trust_codex(str(lane["path"]))
    lane_herdr.prompt(pane, "export GOCACHE=\"$PWD/.agent-runtime/dispatch/" + str(plan["phaseId"]) + "/.gocache\"")
    lane_herdr.start_agent(pane, "lane-" + str(lane["name"]), ["-s", "workspace-write", "-a", "on-request"])
    lane_herdr.prompt(pane, "Read TASK.md in this directory and execute it exactly as written.")
    state.opened(lane, pane)


def _git(path: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", path] + list(args), check=True, capture_output=True, text=True
    ).stdout


def _head_branch(root: str) -> str:
    return _git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() or "main"


def _task(plan: Dict[str, Any], lane: Dict[str, Any]) -> Dict[str, Any]:
    order = lane["tasks"][0]
    return next(task for task in plan["tasks"] if task["order"] == order)


def _setup_skills(path: str) -> None:
    script = Path(mcp_client.REPO_ROOT) / ".agent-runtime" / "setup-skills"
    subprocess.run(["bash", str(script), path], check=True, capture_output=True, text=True)


def _planning(projection: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for phase in reversed(projection.get("phases") or []):
        if phase.get("phaseType") == "PLANNING" and isinstance(phase.get("result"), dict):
            return phase["result"]
    return None


if __name__ == "__main__":
    sys.exit(main())
