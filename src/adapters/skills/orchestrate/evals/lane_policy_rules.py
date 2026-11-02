"""Policy rules: what the orchestrator allows on a lane's behalf, and what it refuses."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from lane_policy import build, write

from .harness import expect

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
PLAN: Dict[str, Any] = {
    "workflowId": "7f1c1b1e-0000-4000-8000-000000000001",
    "phaseId": "7f1c1b1e-0000-4000-8000-000000000003",
    "sourcePhaseId": "7f1c1b1e-0000-4000-8000-000000000002",
}
TASK: Dict[str, Any] = {
    "order": 1,
    "files": [{"path": "internal/domain/account/account.go"}],
    "tests": [{"path": "internal/domain/account/account_test.go"}],
    "acceptance": ["go test ./internal/domain/account/..."],
}
LANE: Dict[str, Any] = {"name": "domain", "path": ""}


def _decide(root: str, tool: str, payload: Dict[str, Any]) -> str:
    event = json.dumps({"cwd": root, "tool_name": tool, "tool_input": payload})
    completed = subprocess.run(
        [sys.executable, str(SCRIPTS / "approval-hook.py")],
        input=event, capture_output=True, text=True,
    )
    return completed.stdout.strip()


def _workspace() -> str:
    root = tempfile.mkdtemp(prefix="lane-policy-")
    lane = dict(LANE, path=root)
    write(root, build(PLAN, TASK, lane))
    return root


def allows_a_command_from_the_acceptance() -> Optional[str]:
    root = _workspace()
    answer = _decide(root, "Bash", {"cmd": "go test ./internal/domain/account/..."})
    return expect(answer == "{}", "answer: " + answer)


def refuses_a_command_outside_the_lane() -> Optional[str]:
    root = _workspace()
    answer = _decide(root, "Bash", {"cmd": "rm -rf /"})
    return expect("block" in answer, "answer: " + answer)


def allows_a_patch_inside_the_lane() -> Optional[str]:
    root = _workspace()
    answer = _decide(root, "apply_patch", {"input": "*** Update File: internal/domain/account/account.go"})
    return expect(answer == "{}", "answer: " + answer)


def refuses_a_patch_outside_the_lane() -> Optional[str]:
    root = _workspace()
    answer = _decide(root, "apply_patch", {"input": "*** Update File: cmd/main.go"})
    return expect("block" in answer, "answer: " + answer)


def has_no_opinion_about_other_tools() -> Optional[str]:
    root = _workspace()
    answer = _decide(root, "Read", {"path": "go.mod"})
    return expect(answer == "{}", "answer: " + answer)


def records_every_decision() -> Optional[str]:
    root = _workspace()
    _decide(root, "Bash", {"cmd": "rm -rf /"})
    log = Path(root) / ".agent-runtime" / "dispatch" / str(PLAN["phaseId"]) / "approvals.jsonl"
    lines: List[str] = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
    return expect(len(lines) == 1 and '"deny"' in lines[0], "log: " + str(lines))


RULES = (
    ("POLICY-01", "a command from the acceptance is allowed", allows_a_command_from_the_acceptance),
    ("POLICY-02", "a command outside the lane is refused", refuses_a_command_outside_the_lane),
    ("POLICY-03", "a patch inside the lane is allowed", allows_a_patch_inside_the_lane),
    ("POLICY-04", "a patch outside the lane is refused", refuses_a_patch_outside_the_lane),
    ("POLICY-05", "other tools get no opinion", has_no_opinion_about_other_tools),
    ("POLICY-06", "every decision is recorded", records_every_decision),
)
