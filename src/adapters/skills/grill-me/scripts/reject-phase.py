"""Reject the last phase of a workflow with feedback through the MCP server."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool

REPROVED_STATE = "REPROVED"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Reject the last phase of a workflow.")
    parser.add_argument("workflowId")
    parser.add_argument("--feedback", required=True, help="why the contract was rejected")
    parser.add_argument("--timeout", type=float, default=30.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.feedback.strip():
        print("--feedback must explain the rejection", file=sys.stderr)
        sys.exit(2)

    try:
        rejected = call_tool(
            "phase.reject",
            {"workflowId": args.workflowId, "feedback": args.feedback},
            timeout=args.timeout,
        )
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    if rejected.get("newState") != REPROVED_STATE:
        print(
            "phase.reject left the phase in {state}, expected {expected}".format(
                state=rejected.get("newState"), expected=REPROVED_STATE
            ),
            file=sys.stderr,
        )
        sys.exit(3)

    print(json.dumps(rejected))


if __name__ == "__main__":
    main()
