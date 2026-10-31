"""Validate, dry-run and persist a plan on the PLANNING phase.

The script never trusts an earlier run: it shells out to validate-plan.py and
verify-plan.py against the file it is about to persist, re-reads the file afterwards
(validation refreshes line hints) and only then calls phase.setResult, which moves the
phase to AWAITING_APPROVAL.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool

SCRIPTS = Path(__file__).resolve().parent
VALIDATE = SCRIPTS / "validate-plan.py"
VERIFY = SCRIPTS / "verify-plan.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Persist a validated plan on a phase.")
    parser.add_argument("phaseId")
    parser.add_argument("workflowId")
    parser.add_argument("--file", default="-", help="plan JSON file, or - for stdin")
    parser.add_argument("--timeout", type=float, default=60.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    path, temporary = plan_path(args.file)
    try:
        run([str(VALIDATE), path, args.phaseId, args.workflowId], "validate-plan")
        run([str(VERIFY), path], "verify-plan")

        plan = json.loads(Path(path).read_text(encoding="utf-8"))
        for field, expected in (("phaseId", args.phaseId), ("workflowId", args.workflowId)):
            if plan.get(field) != expected:
                print(
                    "plan {field} is {actual}, expected {expected}".format(
                        field=field, actual=plan.get(field), expected=expected
                    ),
                    file=sys.stderr,
                )
                sys.exit(2)

        persisted = call_tool(
            "phase.setResult",
            {"phaseId": args.phaseId, "workflowId": args.workflowId, "result": plan},
            timeout=args.timeout,
        )
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

    if persisted.get("state") != "AWAITING_APPROVAL":
        print(
            "phase.setResult left the phase in " + str(persisted.get("state")),
            file=sys.stderr,
        )
        sys.exit(3)

    print(json.dumps(persisted))


def plan_path(value: str):
    if value != "-":
        return value, None
    handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    with handle:
        handle.write(sys.stdin.read())
    return handle.name, Path(handle.name)


def run(command, name: str) -> None:
    completed = subprocess.run([sys.executable] + command, capture_output=True, text=True)
    if completed.stdout.strip():
        print(completed.stdout.strip())
    if completed.returncode != 0:
        if completed.stderr.strip():
            print(completed.stderr.strip(), file=sys.stderr)
        print(
            "{name} refused the plan (exit {code}); nothing was persisted".format(
                name=name, code=completed.returncode
            ),
            file=sys.stderr,
        )
        sys.exit(2)


if __name__ == "__main__":
    main()
