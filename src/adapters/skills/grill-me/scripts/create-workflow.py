"""Create a workflow with its first GRILLING phase through the MCP server."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a workflow via the MCP server.")
    parser.add_argument("prompt", nargs="?", default="-", help="user prompt, or - for stdin")
    parser.add_argument("--timeout", type=float, default=30.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    prompt = args.prompt if args.prompt != "-" else sys.stdin.read()
    if not prompt.strip():
        print(
            'Usage: create-workflow.py "<prompt>" | create-workflow.py - < prompt.txt',
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        created = call_tool("workflow.create", {"prompt": prompt}, timeout=args.timeout)
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    missing = [field for field in ("workflowId", "phaseId", "phaseType", "state") if field not in created]
    if missing:
        print("workflow.create returned an incomplete payload, missing: " + ", ".join(missing), file=sys.stderr)
        sys.exit(1)

    print(json.dumps(created))


if __name__ == "__main__":
    main()
