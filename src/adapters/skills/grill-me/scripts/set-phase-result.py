"""Persist the grill result on the GRILLING phase through the MCP server.

The result is read from --file or stdin, validated against
references/grill-result-v1.schema.json and checked against the phase and workflow
ids passed on the command line, so a result can never land on the wrong phase.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grill_result import validate_result
from mcp_client import McpToolError, call_tool

AWAITING_STATE = "AWAITING_APPROVAL"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Persist the grill result on a phase.")
    parser.add_argument("phaseId")
    parser.add_argument("workflowId")
    parser.add_argument("--file", default="-", help="result JSON file, or - for stdin")
    parser.add_argument("--timeout", type=float, default=30.0, help="call timeout in seconds")
    return parser.parse_args()


def read_result(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main() -> None:
    args = parse_args()

    try:
        result = json.loads(read_result(args.file))
    except (OSError, json.JSONDecodeError) as error:
        print("cannot read result: " + str(error), file=sys.stderr)
        sys.exit(2)

    errors = validate_result(result)
    if errors:
        for error in errors:
            print("contract violation: " + error, file=sys.stderr)
        sys.exit(2)

    for field, expected in (("phaseId", args.phaseId), ("workflowId", args.workflowId)):
        if result[field] != expected:
            print(
                "result {field} is {actual}, expected {expected}".format(
                    field=field, actual=result[field], expected=expected
                ),
                file=sys.stderr,
            )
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

    if persisted.get("state") != AWAITING_STATE:
        print(
            "phase.setResult left the phase in {state}, expected {expected}".format(
                state=persisted.get("state"), expected=AWAITING_STATE
            ),
            file=sys.stderr,
        )
        sys.exit(3)

    print(json.dumps(persisted))


if __name__ == "__main__":
    main()
