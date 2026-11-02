"""The orchestrator's approval for a lane: allow what the plan allowed, deny the rest.

Codex calls this on every tool use, with the request as JSON on stdin. The answer is the
lane policy's verdict, decided without a model and written to `approvals.jsonl` so the
human can audited what the orchestrator approved on their behalf.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import lane_policy

APPROVE = "{}"


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return _deny("hook: the request was not JSON")
    policy = lane_policy.read(str(event.get("cwd") or "."))
    if not policy:
        return _print(APPROVE)
    tool = str(event.get("tool_name") or "")
    payload = event.get("tool_input") or {}
    if tool == "Bash":
        command = str(payload.get("cmd") or payload.get("command") or "")
        verdict = _allow_command(policy, command, event)
    elif tool == "apply_patch":
        verdict = _allow_patch(policy, str(payload.get("input") or payload.get("patch") or ""), event)
    else:
        return _print(APPROVE)
    return verdict


def _allow_command(policy: Dict[str, Any], command: str, event: Dict[str, Any]) -> int:
    if not lane_policy.allowed_command(policy, command):
        return _decide(policy, event, "deny", "command outside the lane: " + command[:120])
    return _decide(policy, event, "allow", "command in the lane's acceptance")


def _allow_patch(policy: Dict[str, Any], patch: str, event: Dict[str, Any]) -> int:
    known: List[str] = list(policy.get("paths") or []) + list(policy.get("tests") or [])
    touched = lane_policy.paths_in_patch(patch, known)
    if not touched:
        return _decide(policy, event, "deny", "patch touches no path this lane may write")
    for path in touched:
        if not lane_policy.allowed_path(policy, path):
            return _decide(policy, event, "deny", "path outside the lane: " + path)
    return _decide(policy, event, "allow", "patch inside the lane: " + ", ".join(touched))


def _decide(policy: Dict[str, Any], event: Dict[str, Any], verdict: str, reason: str) -> int:
    _record(policy, event, verdict, reason)
    if verdict == "allow":
        return _print(APPROVE)
    return _deny(reason)


def _record(policy: Dict[str, Any], event: Dict[str, Any], verdict: str, reason: str) -> None:
    log = Path(str(event.get("cwd") or ".")) / str(policy.get("log") or "")
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "lane": policy.get("lane"),
            "tool": event.get("tool_name"),
            "class": "R0" if verdict == "allow" else "R1",
            "verdict": verdict,
            "reason": reason[:200],
        }
        with log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
    except OSError:
        return


def _deny(reason: str) -> int:
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def _print(payload: str) -> int:
    print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
