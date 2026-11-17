"""Capture and compare target state around the PLANNING harness."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import dispatch_process

TRIPWIRE = Path(__file__).resolve().with_name("tripwire.py")


def snapshot(context: Dict[str, object]) -> int:
    """Capture the target before the harness runs."""
    return _run(context, "--snapshot")


def compare(context: Dict[str, object]) -> int:
    """Compare the target after the harness runs."""
    return _run(context, "--compare")


def _run(context: Dict[str, object], mode: str) -> int:
    arguments: List[str] = [
        "python3",
        str(TRIPWIRE),
        "--target",
        str(context["root"]),
        mode,
        str(context["tripwire"]),
    ]
    completed = dispatch_process.run("tripwire", arguments, str(context["root"]))
    if completed is None:
        return 1
    if completed.returncode != 0:
        dispatch_process.forward(completed.stdout, completed.stderr)
    return completed.returncode
