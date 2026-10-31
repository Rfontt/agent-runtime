"""Validate and persist the implementation result on the IMPLEMENTING phase.

The result is the draft run-step.py accumulated, stamped with the phase it belongs to and
the moment it was persisted. A draft that still carries a failed step, or that does not
cover every step of the plan, is refused: the workflow only advances on a fully applied
plan. phase.setResult moves the phase to AWAITING_APPROVAL, where the human gate decides.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from implement_rules import failed_steps, validate_result
from mcp_client import McpToolError, call_tool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Persist the implementation result on a phase.")
    parser.add_argument("phaseId")
    parser.add_argument("workflowId")
    parser.add_argument("--plan", required=True, help="approved plan the draft has to cover")
    parser.add_argument("--file", default="-", help="result draft file, or - for stdin")
    parser.add_argument("--timeout", type=float, default=60.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        result = json.loads(read_result(args.file))
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print("cannot read the result or the plan: " + str(error), file=sys.stderr)
        sys.exit(2)

    if not isinstance(result, dict):
        print("result: the implementation result must be an object", file=sys.stderr)
        sys.exit(2)

    if result.get("workflowId") != args.workflowId:
        print(
            "result workflowId is {actual}, expected {expected}".format(
                actual=result.get("workflowId"), expected=args.workflowId
            ),
            file=sys.stderr,
        )
        sys.exit(2)

    if isinstance(plan, dict) and plan.get("workflowId") != args.workflowId:
        print(
            "plan workflowId is {actual}, expected {expected}".format(
                actual=plan.get("workflowId"), expected=args.workflowId
            ),
            file=sys.stderr,
        )
        sys.exit(2)

    failed = failed_steps(result)
    if failed:
        for step in failed:
            print(
                "DRAFT_INCOMPLETE: step {order} | {agent} | {status}".format(
                    order=step.get("order"), agent=step.get("agent"), status=step.get("status")
                ),
                file=sys.stderr,
            )
        sys.exit(2)

    expected = orders(plan)
    recorded = orders(result)
    if recorded != expected:
        print(
            "DRAFT_INCOMPLETE: the draft records steps {recorded}, the plan has {expected}".format(
                recorded=recorded, expected=expected
            ),
            file=sys.stderr,
        )
        sys.exit(2)

    result["phaseId"] = args.phaseId
    result["createdAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    errors = validate_result(result)
    if errors:
        for error in errors:
            print("contract violation: " + error, file=sys.stderr)
        sys.exit(2)

    try:
        persisted = call_tool(
            "phase.setResult",
            {"phaseId": args.phaseId, "workflowId": args.workflowId, "result": result},
            timeout=args.timeout,
        )
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    if persisted.get("state") != "AWAITING_APPROVAL":
        print(
            "phase.setResult left the phase in " + str(persisted.get("state")),
            file=sys.stderr,
        )
        sys.exit(3)

    print(json.dumps(persisted))


def read_result(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def orders(document: dict) -> list:
    values = []
    for step in document.get("steps") or []:
        if isinstance(step, dict) and isinstance(step.get("order"), int):
            values.append(step["order"])
    return sorted(values)


if __name__ == "__main__":
    main()
