"""Verify an awaiting phase result with the owning skill's validator."""

from __future__ import annotations

import argparse, json, subprocess, sys, tempfile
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
    phases = projection.get("phases") or []
    if args.phase:
        phase = next((item for item in phases if item.get("phaseId") == args.phase), None)
    else:
        phase = phases[-1] if phases else None
    if phase is None:
        print("phase: not found: " + str(args.phase), file=sys.stderr)
        return 3
    state = phase.get("state")
    if state != "AWAITING_APPROVAL":
        print("phase: " + str(state) + ", not awaiting approval", file=sys.stderr)
        return 3
    result = phase.get("result")
    if result is None:
        print("phase: AWAITING_APPROVAL without a result", file=sys.stderr)
        return 2
    phase_type = phase.get("phaseType")
    if phase_type == "IMPLEMENTING":
        print("implement: no verifier yet", file=sys.stderr)
        return 3
    if phase_type not in VERIFIERS:
        print("phase: unknown phase type: " + str(phase_type), file=sys.stderr)
        return 3
    with tempfile.TemporaryDirectory(prefix="verify-phase-") as directory:
        path = Path(directory) / "result.json"; path.write_text(json.dumps(result), encoding="utf-8")
        completed = subprocess.run(_command(phase, args.workflow, str(path)), cwd=str(Path.cwd()), capture_output=True, text=True)
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    if completed.returncode:
        if completed.stdout:
            sys.stderr.write(completed.stdout)
        return completed.returncode
    print(json.dumps({"phaseId": phase.get("phaseId"), "phaseType": phase_type, "verifier": VERIFIERS[phase_type], "status": "ok"}))
    return 0

def _command(phase: dict, workflow: str, path: str) -> List[str]:
    if phase.get("phaseType") == "GRILLING":
        return [sys.executable, str(SKILLS / "grill-me/scripts/validate-result.py"), "--file", path]
    target = (phase.get("result") or {}).get("target") or {}
    root = target.get("root") if isinstance(target, dict) else ""
    return [sys.executable, str(SKILLS / "plan/scripts/validate-plan.py"), path, str(phase.get("phaseId")), workflow, "--target", root if isinstance(root, str) else ""]

if __name__ == "__main__":
    sys.exit(main())
