"""Persist the validated PLANNING result and print the stage outcome."""

from __future__ import annotations

import json
import sys
from typing import Dict

import dispatch_cli
import dispatch_result
from dispatch_error import DispatchError
from mcp_client import McpToolError, call_tool


def complete(context: Dict[str, object]) -> int:
    """Persist the result through MCP and emit the phase outcome."""
    try:
        result = dispatch_result.load(context)
        call_tool(
            "phase.setResult",
            {"phaseId": context["phaseId"], "workflowId": context["workflowId"], "result": result},
        )
    except DispatchError as error:
        print(str(error), file=sys.stderr)
        return error.code
    except McpToolError as error:
        return dispatch_cli.mcp_failure(str(error))

    print(json.dumps({
        "phaseId": context["phaseId"],
        "phaseType": "PLANNING",
        "state": "AWAITING_APPROVAL",
        "report": context["report"],
        "result": context["result"],
    }))
    return 0
