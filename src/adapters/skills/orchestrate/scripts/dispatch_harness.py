"""Build and run the headless PLANNING harness."""

from __future__ import annotations

import dispatch_diagnostics
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Dict, List


def command(harness: str, context: Dict[str, object]) -> List[str]:
    """Return the harness argv, with the brief supplied on stdin."""
    if harness == "codex":
        return [
            "codex",
            "exec",
            "-s",
            "workspace-write",
            "-C",
            str(context["root"]),
            "-o",
            str(context["report"]),
            "--skip-git-repo-check",
            "-",
        ]
    return ["pi", "-p", "--mode", "json"]


def display(harness: str, context: Dict[str, object]) -> str:
    """Return a copyable command showing the brief redirection."""
    arguments = " ".join(shlex.quote(argument) for argument in command(harness, context))
    return arguments + " < " + shlex.quote(str(context["brief"]))


def run(harness: str, context: Dict[str, object], timeout: float) -> int:
    """Run the harness and return the stage exit code."""
    report = Path(str(context["report"]))
    arguments = command(harness, context)
    try:
        with Path(str(context["brief"])).open("r", encoding="utf-8") as brief:
            if harness == "pi":
                with report.open("w", encoding="utf-8") as output:
                    completed = subprocess.run(
                        arguments,
                        cwd=str(context["root"]),
                        stdin=brief,
                        stdout=output,
                        stderr=subprocess.PIPE,
                        text=True,
                        timeout=timeout,
                    )
            else:
                completed = subprocess.run(
                    arguments,
                    cwd=str(context["root"]),
                    stdin=brief,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=timeout,
                )
    except subprocess.TimeoutExpired:
        print("harness: timeout after {timeout}s".format(timeout=timeout), file=sys.stderr)
        return 1
    except OSError as error:
        print("harness: " + str(error), file=sys.stderr)
        return 1
    if completed.returncode != 0:
        print("harness: exit " + str(completed.returncode), file=sys.stderr)
        dispatch_diagnostics.record(context, completed.stderr or "", completed.stdout or "")
        return 1
    if not report.is_file():
        print("report: not found: " + str(report), file=sys.stderr)
        return 2
    return 0
