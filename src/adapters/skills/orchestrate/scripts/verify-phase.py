"""Verify an awaiting phase result with the owning skill's validator."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool

SKILLS = Path(".agents/skills")
VERIFIERS = {"GRILLING": "grill", "PLANNING": "plan"}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Verify an awaiting phase result.")
    parser.add_argument("--workflow", required=True)
    parser.add_argument("--phase")
    args = parser.parse_args(argv)
    try:
        projection = call_tool("workflow.find", {"workflowId": args.workflow})
    except McpToolError as error:
        if "WORKFLOW_NOT_FOUND" in str(error):
            print("workflow: " + str(error), file=sys.stderr)
            return 3
        print("mcp: " + str(error), file=sys.stderr)
        return 1
    phase = _phase(projection, args.phase)
    if phase is None:
        print("phase: not found: " + str(args.phase), file=sys.stderr)
        return 3
    phase_type = phase.get("phaseType")
    if phase.get("state") != "AWAITING_APPROVAL":
        print("phase: " + str(phase.get("state")) + ", not awaiting approval", file=sys.stderr)
        return 3
    if phase.get("result") is None:
        print("phase: AWAITING_APPROVAL without a result", file=sys.stderr)
        return 2
    if phase_type == "IMPLEMENTING":
        result = phase.get("result") or {}
        steps = result.get("steps") or []
        summary = result.get("summary") or {}
        if not steps:
            print("result: IMPLEMENTING without steps", file=sys.stderr)
            return 2
        unapplied = [str(step.get("order")) for step in steps if step.get("status") != "applied"]
        if unapplied:
            print("result: steps not applied: " + ", ".join(unapplied), file=sys.stderr)
            return 2
        if summary.get("steps") != len(steps) or summary.get("failed"):
            print("result: summary disagrees with the steps", file=sys.stderr)
            return 2
        print(json.dumps({
            "phaseId": phase.get("phaseId"),
            "phaseType": phase_type,
            "verifier": "implement",
            "status": "ok",
        }))
        return 0
    if phase_type not in VERIFIERS:
        print("phase: no verifier for " + str(phase_type), file=sys.stderr)
        return 3
    with tempfile.TemporaryDirectory(prefix="verify-phase-") as directory:
        path = Path(directory) / "result.json"
        path.write_text(json.dumps(phase["result"]), encoding="utf-8")
        source = _source(projection, Path(directory))
        completed = subprocess.run(
            _command(phase, args.workflow, path, source), cwd=str(Path.cwd()),
            capture_output=True, text=True,
        )
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    if completed.returncode:
        if completed.stdout:
            sys.stderr.write(completed.stdout)
        return completed.returncode
    print(json.dumps({
        "phaseId": phase.get("phaseId"),
        "phaseType": phase_type,
        "verifier": VERIFIERS[str(phase_type)],
        "source": str(source is not None).lower(),
        "status": "ok",
    }))
    return 0


def _phase(projection: dict, wanted: Optional[str]) -> Optional[dict]:
    phases = projection.get("phases") or []
    if wanted:
        return next((item for item in phases if item.get("phaseId") == wanted), None)
    return phases[-1] if phases else None


def _source(projection: dict, directory: Path) -> Optional[Path]:
    grilling = next(
        (item for item in projection.get("phases") or [] if item.get("phaseType") == "GRILLING"),
        None,
    )
    if not grilling or grilling.get("result") is None:
        return None
    path = directory / "source.json"
    path.write_text(json.dumps(grilling["result"]), encoding="utf-8")
    return path


def _command(phase: dict, workflow: str, path: Path, source: Optional[Path]) -> List[str]:
    if phase.get("phaseType") == "GRILLING":
        return [
            sys.executable,
            str(SKILLS / "grill-me/scripts/validate-result.py"),
            "--file", str(path),
            "--workflow", workflow,
            "--phase", str(phase.get("phaseId")),
        ]
    target = (phase.get("result") or {}).get("target") or {}
    root = target.get("root") if isinstance(target, dict) else ""
    command = [
        sys.executable,
        str(SKILLS / "plan/scripts/validate-plan.py"),
        str(path), str(phase.get("phaseId")), workflow,
        "--target", root if isinstance(root, str) else "",
    ]
    if source is not None:
        command += ["--source", str(source)]
    return command


if __name__ == "__main__":
    sys.exit(main())
