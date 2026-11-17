"""Run external stage gates and forward their diagnostics."""

from __future__ import annotations

import subprocess
import sys
from typing import List, Optional


def run(label: str, arguments: List[str], cwd: str) -> Optional[subprocess.CompletedProcess]:
    """Run a gate process without a shell."""
    try:
        return subprocess.run(
            arguments,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except OSError as error:
        print(label + ": " + str(error), file=sys.stderr)
        return None


def forward(stdout: str, stderr: str) -> None:
    """Write gate diagnostics to stderr as path: message lines."""
    for output in (stdout, stderr):
        if output:
            sys.stderr.write(output if output.endswith("\n") else output + "\n")
