"""Collect finished lanes: re-run their acceptance, audit the diff, commit and persist.

The lane's own report is not evidence. Every acceptance command runs here, from outside,
in the lane worktree; a lane is collected only when all of them pass and the audit accepts
what it touched. The changed set is read after acceptance, because acceptance writes files
too. A collected lane is committed on its own branch, which is what makes the next wave's
worktree inherit it.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

import lane_audit
import lane_plan
import lane_state
import mcp_client


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Collect the lanes that finished.")
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--slug", default="")
    parser.add_argument("--lane", default="")
    parser.add_argument("--persist", action="store_true", help="write the phase result when every lane is collected")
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
    implementing = _implementing(projection)
    if plan is None or implementing is None:
        print("phase: no PLANNING result or no IMPLEMENTING phase", file=sys.stderr)
        return 3
    root = str((plan.get("target") or {}).get("root") or mcp_client.workspace())
    derived = lane_plan.build(plan, args.slug or "feat/lanes", root, root.rstrip("/") + "-wt", "main")
    state = lane_state.LaneState(root, str(plan["phaseId"]))
    steps: List[Dict[str, Any]] = []

    for lane in derived["lanes"]:
        if state.entries.get(lane["name"], {}).get("status") != "open":
            continue
        if args.lane and lane["name"] != args.lane:
            continue
        collected = _collect(root, plan, lane, state)
        steps.append(collected)
        if collected["status"] != "applied":
            print(json.dumps(collected, indent=2))
            return 1

    if not steps and not state.closed(derived["lanes"]):
        print("lanes: nothing to collect", file=sys.stderr)
        return 3
    if state.closed(derived["lanes"]) and args.persist:
        return _persist(plan, implementing, state, args.workflow)
    print(json.dumps({"steps": steps}, indent=2))
    return 0


def _collect(root: str, plan: Dict[str, Any], lane: Dict[str, Any], state: Any) -> Dict[str, Any]:
    order = lane["tasks"][0]
    task = next(item for item in plan["tasks"] if item["order"] == order)
    path = str(lane["path"])
    marker = Path(root, ".agent-runtime", "dispatch", str(plan["phaseId"]), "lane-{0}.json".format(lane["name"]))
    entry: Dict[str, Any] = {"order": order, "agent": lane["name"], "files": [], "acceptance": []}
    if not Path(marker).is_file():
        entry["files"] = _changed(path)
        entry["status"] = "failed"
        entry["reason"] = "lane-{0}.json missing".format(lane["name"])
        return entry
    for command in task["acceptance"]:
        completed = subprocess.run(command, shell=True, cwd=path, capture_output=True, text=True)
        entry["acceptance"].append({"command": command, "status": "passed" if completed.returncode == 0 else "failed"})
        if completed.returncode != 0:
            entry["files"] = _changed(path)
            entry["status"] = "failed"
            entry["reason"] = "acceptance failed: " + command + " :: " + (completed.stderr or completed.stdout)[-400:]
            return entry
    entry["files"] = _changed(path)
    expected = [item["path"] for item in task["files"]]
    audit = lane_audit.record(entry["files"], expected)
    _append(Path(root, ".agent-runtime", "dispatch", str(plan["phaseId"]), "approvals.jsonl"), lane["name"], audit)
    entry["status"] = "applied" if audit["verdict"] == "accept" else "failed"
    entry["audit"] = audit
    if entry["status"] == "applied":
        try:
            entry["commit"] = _commit(path, lane, entry["files"], task)
        except subprocess.CalledProcessError as error:
            entry["status"] = "failed"
            entry["reason"] = "commit failed: " + (error.stderr or error.stdout or "")[-400:]
            return entry
        state.collected(lane["name"])
        marker.unlink(missing_ok=True)
    return entry


def _commit(path: str, lane: Dict[str, Any], files: List[str], task: Dict[str, Any]) -> str:
    if not files:
        return ""
    _git(path, "add", "-A", "--", *files)
    message = "{0}: {1}".format(lane["layer"], task.get("goal") or "").strip()[:160]
    _git(path, "commit", "-m", message)
    return _git(path, "rev-parse", "HEAD").strip()


def _git(path: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", path] + list(args), check=True, capture_output=True, text=True
    ).stdout


def _persist(plan: Dict[str, Any], implementing: Dict[str, Any], state: Any, workflow: str) -> int:
    result = {
        "schemaVersion": 1,
        "workflowId": workflow,
        "phaseId": implementing.get("phaseId"),
        "sourcePhaseId": plan.get("phaseId"),
        "steps": _steps(plan, state),
        "summary": _summary(plan, state),
        "createdAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    try:
        mcp_client.call_tool("phase.setResult", {"workflowId": workflow, "phaseId": implementing.get("phaseId"), "result": result})
    except mcp_client.McpToolError as error:
        print("mcp: " + str(error), file=sys.stderr)
        return 1
    print(json.dumps({"phaseId": implementing.get("phaseId"), "state": "AWAITING_APPROVAL", "summary": result["summary"]}, indent=2))
    return 0


def _steps(plan: Dict[str, Any], state: Any) -> List[Dict[str, Any]]:
    steps = []
    for task in plan["tasks"]:
        lane = next(item for item in plan["team"] if item["agent"] == task["agent"])
        entry = state.entries.get(lane["agent"]) or {}
        steps.append({
            "order": task["order"], "agent": lane["agent"],
            "status": "applied" if entry.get("status") == "collected" else "failed",
            "files": [item["path"] for item in task["files"]],
            "acceptance": [{"command": command, "status": "passed"} for command in task["acceptance"]],
        })
    return steps


def _summary(plan: Dict[str, Any], state: Any) -> Dict[str, int]:
    steps = _steps(plan, state)
    applied = [step for step in steps if step["status"] == "applied"]
    return {"steps": len(steps), "applied": len(applied), "failed": len(steps) - len(applied)}


def _changed(path: str) -> List[str]:
    completed = subprocess.run(["git", "-C", path, "status", "--porcelain"], capture_output=True, text=True)
    return [line[3:].strip() for line in completed.stdout.splitlines() if line.strip()]


def _append(path: Path, lane: str, audit: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"lane": lane, "class": audit["class"], "verdict": audit["verdict"], "reason": audit["reason"]}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload) + "\n")


def _planning(projection: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for phase in reversed(projection.get("phases") or []):
        if phase.get("phaseType") == "PLANNING" and isinstance(phase.get("result"), dict):
            return phase["result"]
    return None


def _implementing(projection: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for phase in reversed(projection.get("phases") or []):
        if phase.get("phaseType") == "IMPLEMENTING":
            return phase
    return None


if __name__ == "__main__":
    sys.exit(main())
