"""Classify what a lane touched against what its task allowed.

R0 is the plan, R1 is the repository outside the plan, R2 is the governance a lane must
never edit. The worst class wins; the caller decides to accept, refuse or park.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

FORBIDDEN = (
    ".agent-runtime/guidelines/",
    ".agent-runtime/planning.json",
    ".agent-runtime/lint/",
)


def classify(changed: List[str], expected: List[str]) -> Tuple[str, str]:
    """Return (class, verdict) for the set of paths a lane touched."""
    for path in changed:
        if any(path.startswith(prefix) for prefix in FORBIDDEN):
            return "R2", "refuse"
    unplanned = [path for path in changed if path not in expected]
    if unplanned:
        return "R1", "refuse"
    return "R0", "accept"


def record(changed: List[str], expected: List[str]) -> Dict[str, object]:
    kind, verdict = classify(changed, expected)
    unplanned = [path for path in changed if path not in expected]
    return {
        "class": kind,
        "verdict": verdict,
        "files": unplanned,
        "reason": "every touched path is in the task" if kind == "R0"
        else "paths outside the plan: " + ", ".join(unplanned),
    }
