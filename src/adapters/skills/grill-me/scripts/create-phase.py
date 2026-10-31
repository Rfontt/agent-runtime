"""Append the next phase to a workflow through the MCP server."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool

PHASE_TYPES = ("GRILLING", "PLANNING", "REVIEWING", "IMPLEMENTING")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Append the next phase to a workflow.")
    parser.add_argument("workflowId")
    parser.add_argument("phaseType", choices=PHASE_TYPES)
    parser.add_argument("--timeout", type=float, default=30.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        created = call_tool(
            "phase.create",
            {"workflowId": args.workflowId, "phaseType": args.phaseType},
            timeout=args.timeout,
        )
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    if created.get("phaseType") != args.phaseType:
        print(
            "phase.create returned phase type {actual}, expected {expected}".format(
                actual=created.get("phaseType"), expected=args.phaseType
            ),
            file=sys.stderr,
        )
        sys.exit(3)

    print(json.dumps(created))


if __name__ == "__main__":
    main()
