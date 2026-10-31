"""Approve the last phase of a workflow through the MCP server."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool

APPROVED_STATE = "APPROVED"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Approve the last phase of a workflow.")
    parser.add_argument("workflowId")
    parser.add_argument("--timeout", type=float, default=30.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        approved = call_tool("phase.approve", {"workflowId": args.workflowId}, timeout=args.timeout)
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    if approved.get("newState") != APPROVED_STATE:
        print(
            "phase.approve left the phase in {state}, expected {expected}".format(
                state=approved.get("newState"), expected=APPROVED_STATE
            ),
            file=sys.stderr,
        )
        sys.exit(3)

    print(json.dumps(approved))


if __name__ == "__main__":
    main()
