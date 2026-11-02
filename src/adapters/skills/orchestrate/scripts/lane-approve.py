"""Answer a lane's approval dialog from herdr, or escalate it to the human.

The lane runs as a TUI, so its dialog is not readable as a transcript. What herdr does
give us is the state (`blocked`) and the bottom buffer; when that buffer carries a command
or a path the plan allowed, this script approves it with the dialog's default key. Anything
it cannot recognise is escalated instead of approved blind.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import lane_herdr
import lane_policy
import lane_plan
import lane_state
import mcp_client


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Approve a blocked lane, or escalate.")
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--lane", required=True)
    parser.add_argument("--slug", default="feat/lanes")
    parser.add_argument("--poll", type=float, default=0.0, help="keep watching, one check every N seconds")
    parser.add_argument("--timeout", type=float, default=1800.0)
    args = parser.parse_args(argv)

    projection = mcp_client.call_tool("workflow.find", {"workflowId": args.workflow})
    plan = _planning(projection)
    if plan is None:
        print("phase: no PLANNING result", file=sys.stderr)
        return 3
    root = str((plan.get("target") or {}).get("root") or mcp_client.workspace())
    lanes = lane_plan.build(plan, args.slug, root, root.rstrip("/") + "-wt", "main")["lanes"]
    lane = next((item for item in lanes if item["name"] == args.lane), None)
    if lane is None:
        print("lane: not in the plan: " + args.lane, file=sys.stderr)
        return 2
    state = lane_state.LaneState(root, str(plan["phaseId"]))
    pane = state.pane(args.lane)
    if not pane:
        print("lane: not opened: " + args.lane, file=sys.stderr)
        return 3

    started = datetime.now()
    while True:
        current = lane_herdr.agent_state(pane)
        if current == "blocked":
            return _answer(plan, lane, pane, str(lane["path"]))
        if args.poll <= 0:
            print(json.dumps({"lane": args.lane, "state": current}))
            return 0
        if (datetime.now() - started).total_seconds() > args.timeout:
            print("lane: still " + current + " after the timeout", file=sys.stderr)
            return 3
        import time

        time.sleep(args.poll)


def _answer(plan: Dict[str, Any], lane: Dict[str, Any], pane: str, path: str) -> int:
    screen = lane_herdr.read_pane(pane, 30)
    command = _command_on_screen(screen)
    policy = lane_policy.read(path)
    if command and _allowed(policy, command):
        lane_herdr.send_keys(pane, "enter")
        _log(path, policy, lane["name"], "allow", "approved: " + command[:160])
        print(json.dumps({"lane": lane["name"], "decision": "allow", "command": command}))
        return 0
    lane_herdr.notification("lane blocked: " + lane["name"], "needs a human in " + pane)
    _log(path, policy, lane["name"], "park", "not approved: " + (command or _tail(screen)))
    print("lane: blocked, escalated to the human in " + pane, file=sys.stderr)
    return 3


def _command_on_screen(screen: str) -> str:
    for line in screen.splitlines():
        stripped = line.strip()
        if stripped.startswith("$ "):
            return stripped[2:].strip()
    return ""


def _allowed(policy: Dict[str, Any], command: str) -> bool:
    if lane_policy.allowed_command(policy, command):
        return True
    paths = list(policy.get("paths") or []) + list(policy.get("tests") or [])
    mentioned = [item for item in paths if item in command]
    return bool(mentioned)


def _log(path: str, policy: Dict[str, Any], lane: str, verdict: str, reason: str) -> None:
    log = Path(path) / str(policy.get("log") or ".agent-runtime/dispatch/approvals.jsonl")
    log.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lane": lane, "tool": "dialog", "class": "R0" if verdict == "allow" else "R2",
        "verdict": verdict, "reason": reason[:200],
    }
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")


def _tail(screen: str) -> str:
    return " | ".join(line.strip() for line in screen.strip().splitlines()[-4:])


def _planning(projection: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for phase in reversed(projection.get("phases") or []):
        if phase.get("phaseType") == "PLANNING" and isinstance(phase.get("result"), dict):
            return phase["result"]
    return None


if __name__ == "__main__":
    sys.exit(main())
