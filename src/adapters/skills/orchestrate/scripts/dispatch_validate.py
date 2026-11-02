"""Run the tripwire and PLANNING validator gates."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import dispatch_process

VALIDATOR = ".agents/skills/plan/scripts/validate-plan.py"


def validate(context: Dict[str, object]) -> int:
    """Run the PLANNING validator from outside the harness."""
    validator = Path(str(context["root"])) / VALIDATOR
    arguments = [
        "python3",
        str(validator),
        str(context["result"]),
        str(context["phaseId"]),
        str(context["workflowId"]),
        "--source",
        str(context["grillResult"]),
        "--target",
        str(context["root"]),
    ]
    completed = dispatch_process.run("validate-plan", arguments, str(context["root"]))
    if completed is None:
        return 1
    if completed.returncode != 0:
        dispatch_process.forward(completed.stdout, completed.stderr)
        return 2
    return 0
