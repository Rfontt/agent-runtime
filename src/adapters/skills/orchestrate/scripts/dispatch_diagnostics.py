"""Persist the harness output next to its report and echo the failing tail."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List

TAIL = 12


def record(context: Dict[str, object], stderr: str, stdout: str) -> None:
    """Write both streams to harness.log and echo the tail of the failure."""
    log = Path(str(context["report"])).parent / "harness.log"
    lines = _lines(stderr) + _lines(stdout)
    try:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as error:
        print("harness: cannot write log: " + str(error), file=sys.stderr)
    for line in (_lines(stderr) or _lines(stdout))[-TAIL:]:
        print("harness: " + line, file=sys.stderr)


def _lines(output: str) -> List[str]:
    if not output:
        return []
    return [line for line in output.strip().splitlines() if line.strip()]
