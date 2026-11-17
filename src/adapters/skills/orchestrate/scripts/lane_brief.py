"""Render the TASK.md a lane executes, from the plan task it owns.

Every path, contract and command in the brief comes from the plan; the brief only
adds the workflow coordinates, the guideline pointers and the prohibitions.
"""

from __future__ import annotations

import json
from typing import Dict, List

PROHIBITIONS = [
    "no commit, no push, no branch switch, no `git add -A`",
    "no file outside the list above; no rename of any path in the plan",
    "no code for another lane, even a stub",
    "no build cache inside the project: point GOCACHE at a temporary directory",
]


def render(plan: Dict[str, object], task: Dict[str, object], lane: Dict[str, object]) -> str:
    lines: List[str] = [
        "# TASK — {lane} lane".format(lane=lane["name"]),
        "",
        "One lane of an approved plan. Do exactly this task; nothing from another layer.",
        "",
        "## workflow",
        "",
        "- workflowId: `{value}`".format(value=plan["workflowId"]),
        "- phaseId: `{value}`".format(value=plan["phaseId"]),
        "- sourcePhaseId: `{value}`".format(value=plan["sourcePhaseId"]),
        "- branch: `{branch}` (from `{base}`)".format(branch=lane["branch"], base=lane["base"]),
        "- root: `{value}`".format(value=lane["path"]),
        "- task order: `{value}`".format(value=task["order"]),
        "",
        "## goal",
        "",
        str(task["goal"]),
        "",
        "## files",
        "",
    ]
    for item in task["files"]:
        lines.append("- `{action}` `{path}` — kind `{kind}`, role `{role}`".format(**item))
        contract = item.get("contract") or {}
        for field in contract.get("fields") or []:
            lines.append("    - field: `" + field + "`")
        for signature in contract.get("signatures") or []:
            lines.append("    - signature: `" + signature + "`")
        for op in contract.get("ops") or []:
            lines.append("    - op `{op}`: scope `{scope}`, anchor `{anchor}`, payload `{payload}`".format(
                op=op.get("op"), scope=op.get("scope"), anchor=op.get("anchor"),
                payload=json.dumps(op.get("payload")),
            ))
    lines.extend(["", "## guidelines", "", "- Read `.agents/skills/implement/SKILL.md` first: it is the procedure for this lane.", ""])
    lines.extend("- " + guideline for guideline in _guidelines(task))
    lines.extend(["", "## tests", ""])
    for test in task.get("tests") or []:
        lines.append("- `{path}` (kind `{kind}`)".format(**test))
        for spec in test.get("spec") or []:
            lines.append("    - " + spec)
    lines.extend(["", "## acceptance", "", "```bash"])
    lines.extend(task["acceptance"])
    lines.extend(["```", "", "## prohibitions", ""])
    lines.extend("- " + item for item in PROHIBITIONS)
    lines.extend([
        "",
        "## report",
        "",
        "Write `lane-{name}.json` in `.agent-runtime/dispatch/{phase}/` with exactly these fields:".format(
            name=lane["name"], phase=plan["phaseId"]
        ),
        "",
        "```json",
        '{"status": "applied", "files": ["internal/domain/account/account.go"], '
        '"commands": ["go test ./internal/domain/account/..."], "tests": "passed", "out_of_scope": []}',
        "```",
        "",
        "`commands` lists every acceptance command you ran, verbatim and complete — the audit compares it with",
        "the acceptance above, and an empty list reads as nothing was run. `tests` is `passed` or `failed`.",
        "Copy the same evidence into `REPORT.md`.",
        "",
    ])
    return "\n".join(lines)


def _guidelines(task: Dict[str, object]) -> List[str]:
    seen: List[str] = []
    for item in task["files"]:
        kind = item.get("kind")
        layer = item.get("layer") or task.get("layer")
        path = ".agent-runtime/guidelines/go/{0}/{1}/guideline.md".format(layer, kind)
        if kind and path not in seen:
            seen.append(path)
    return seen
