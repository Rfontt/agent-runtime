"""Command-line parsing and MCP error mapping for dispatch-stage.py."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional
from uuid import UUID


def parse(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse the PLANNING dispatch arguments."""
    parser = argparse.ArgumentParser(description="Dispatch the PLANNING stage.")
    parser.add_argument("--workflow", required=True, help="workflowId")
    parser.add_argument("--harness", choices=("codex", "pi"), default="codex")
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def workflow_id(args: argparse.Namespace) -> Optional[str]:
    """Validate the workflow id and report a contract violation."""
    try:
        UUID(args.workflow)
    except ValueError:
        print("workflow: not a uuid: " + args.workflow, file=sys.stderr)
        return None
    return args.workflow


def mcp_failure(message: str) -> int:
    """Map an MCP failure to the stage exit codes."""
    if "WORKFLOW_NOT_FOUND" in message or "PHASE_NOT_FOUND" in message:
        print("workflow: " + message, file=sys.stderr)
        return 3
    print("mcp: " + message, file=sys.stderr)
    return 1
