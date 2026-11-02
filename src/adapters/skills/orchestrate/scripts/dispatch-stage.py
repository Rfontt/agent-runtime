"""Dispatch the PLANNING stage as one headless process and persist its result."""

from __future__ import annotations

import json
import sys
from typing import List, Optional

import dispatch_cli
import dispatch_complete
import dispatch_context
import dispatch_harness
import dispatch_tripwire
import dispatch_validate
import stage_state
from mcp_client import McpToolError, call_tool


def main(argv: Optional[List[str]] = None) -> int:
    args = dispatch_cli.parse(argv)
    workflow_id = dispatch_cli.workflow_id(args)
    if workflow_id is None:
        return 2

    try:
        projection = call_tool("workflow.find", {"workflowId": workflow_id})
    except McpToolError as error:
        return dispatch_cli.mcp_failure(str(error))

    try:
        action = stage_state.next_action(projection)
    except stage_state.StageStateError as error:
        print("workflow: " + str(error), file=sys.stderr)
        return 2
    if action.get("action") != "plan":
        print("workflow: next action is " + str(action.get("action")) + ", expected plan", file=sys.stderr)
        return 3

    try:
        context = dispatch_context.prepare(projection, action, workflow_id)
    except dispatch_context.DispatchError as error:
        print(str(error), file=sys.stderr)
        return error.code

    if args.dry_run:
        print(json.dumps({"brief": context["brief"], "command": dispatch_harness.display(args.harness, context)}))
        return 0

    code = dispatch_tripwire.snapshot(context)
    if code != 0:
        return code
    code = dispatch_harness.run(args.harness, context, args.timeout)
    if code != 0:
        return code
    code = dispatch_tripwire.compare(context)
    if code != 0:
        return code
    code = dispatch_validate.validate(context)
    if code != 0:
        return code

    return dispatch_complete.complete(context)


if __name__ == "__main__":
    sys.exit(main())
