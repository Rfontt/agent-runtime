"""Print the approved GRILLING result of a workflow.

The plan is derived from the grill contract, never from the workflow file: the script
goes through workflow.find, picks the single GRILLING phase and refuses to print
anything unless that phase is APPROVED and carries a result. A legacy v1 result is
accepted with a warning on stderr; the artifacts it lacks are what the plan names.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool
from plan_rules import (
    GRILLING,
    PLANNING,
    PlanRuleError,
    require_approved_source,
    single_phase,
    source_version,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Print the approved GRILLING result of a workflow.")
    parser.add_argument("workflowId")
    parser.add_argument(
        "--gate",
        action="store_true",
        help="only check that a PLANNING phase exists and the GRILLING phase is approved",
    )
    parser.add_argument("--timeout", type=float, default=60.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        workflow = call_tool("workflow.find", {"workflowId": args.workflowId}, timeout=args.timeout)
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    try:
        phase = single_phase(workflow, GRILLING)
        result = require_approved_source(phase)
        version = source_version(result)
        planned = single_phase(workflow, PLANNING) if args.gate else None
    except PlanRuleError as error:
        print("gate: " + str(error), file=sys.stderr)
        sys.exit(3)

    if args.gate:
        print(
            "gate: GRILLING {source} APPROVED, PLANNING {plan} {state}, schemaVersion {version}".format(
                source=phase.get("phaseId"),
                plan=planned.get("phaseId"),
                state=planned.get("state"),
                version=version,
            )
        )
        return

    if version == 1:
        print(
            "warning: source result is legacy schemaVersion 1 (no artifacts); "
            "the plan cannot name artifacts and must be planned from a schemaVersion 2 grill",
            file=sys.stderr,
        )
    else:
        print(
            "source: phase {phase_id} schemaVersion {version}, {count} artifacts".format(
                phase_id=phase.get("phaseId"),
                version=version,
                count=len(result.get("artifacts") or []),
            ),
            file=sys.stderr,
        )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
