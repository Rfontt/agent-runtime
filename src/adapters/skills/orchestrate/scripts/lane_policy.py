"""The policy a lane runs under: what it may write, what it may run.

Written into the lane worktree before the agent starts, and read by the approval hook on
every tool call. It is derived from the approved plan task — never authored by the model.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

SAFE_COMMANDS = (
    "go test",
    "go build",
    "go vet",
    "go fmt",
    "gofmt",
    "git status",
    "git diff",
    "git log",
    "rg",
    "ls",
    "cat",
    "find",
    "mkdir",
)

POLICY = ".agent-runtime/lane-policy.json"


def build(plan: Dict[str, Any], task: Dict[str, Any], lane: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "lane": lane["name"],
        "phaseId": plan["phaseId"],
        "paths": [item["path"] for item in task["files"]],
        "tests": [item["path"] for item in task.get("tests") or []],
        "commands": list(task["acceptance"]) + list(SAFE_COMMANDS),
        "forbidden": [
            ".agent-runtime/guidelines/",
            ".agent-runtime/planning.json",
            ".agent-runtime/lint/",
            ".git/",
        ],
        "log": ".agent-runtime/dispatch/{0}/approvals.jsonl".format(plan["phaseId"]),
    }


def write(path: str, policy: Dict[str, Any]) -> None:
    target = Path(path) / POLICY
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")


def read(cwd: str) -> Dict[str, Any]:
    target = Path(cwd) / POLICY
    if not target.is_file():
        return {}
    return json.loads(target.read_text(encoding="utf-8"))


def allowed_path(policy: Dict[str, Any], path: str) -> bool:
    clean = path.lstrip("./")
    if any(clean.startswith(prefix.lstrip("./")) for prefix in policy.get("forbidden") or []):
        return False
    return clean in (policy.get("paths") or []) + (policy.get("tests") or [])


def allowed_command(policy: Dict[str, Any], command: str) -> bool:
    text = " ".join(command.split())
    for forbidden in policy.get("forbidden") or []:
        if forbidden in text:
            return False
    return any(text.startswith(allowed) for allowed in policy.get("commands") or [])


def paths_in_patch(patch: str, known: List[str]) -> List[str]:
    return [path for path in known if path in patch]
