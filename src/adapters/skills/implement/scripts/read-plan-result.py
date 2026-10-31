"""Print the approved PLANNING result a workflow hands to the implement phase.

The plan is read through workflow.find, never from the workflow file: the script picks
the single PLANNING phase and refuses to print anything unless that phase is APPROVED
and carries the plan contract (team, isolation, at least one step). Implement never
re-decides the team or the paths; a missing contract is a stop, not an improvisation.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from implement_rules import APPROVED, PLANNING, ImplementRuleError, fail, plan_problems
from mcp_client import McpToolError, call_tool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Print the approved PLANNING result of a workflow.")
    parser.add_argument("workflowId")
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
        phase = planning_phase(workflow)
        result = approved_plan(phase)
    except ImplementRuleError as error:
        print(str(error), file=sys.stderr)
        sys.exit(3)

    print(
        "plan: phase {phase} APPROVED, {steps} steps, {agents} agents, schemaVersion {version}".format(
            phase=phase.get("phaseId"),
            steps=len(result["steps"]),
            agents=len(result["team"]),
            version=result.get("schemaVersion"),
        ),
        file=sys.stderr,
    )
    print(json.dumps(result, indent=2))


def planning_phase(workflow: dict) -> dict:
    phases = [
        phase
        for phase in workflow.get("phases") or []
        if phase.get("phaseType") == PLANNING
    ]
    if not phases:
        raise fail(
            "NO_PLANNING_PHASE",
            "workflow {workflow} has no PLANNING phase".format(workflow=workflow.get("workflowId")),
        )
    if len(phases) > 1:
        raise fail(
            "NO_PLANNING_PHASE",
            "workflow {workflow} has {count} PLANNING phases; the skill cannot pick one".format(
                workflow=workflow.get("workflowId"), count=len(phases)
            ),
        )
    return phases[0]


def approved_plan(phase: dict) -> dict:
    if phase.get("state") != APPROVED:
        raise fail(
            "PLANNING_NOT_APPROVED",
            "PLANNING phase {phase} is {state}, not {expected}".format(
                phase=phase.get("phaseId"), state=phase.get("state"), expected=APPROVED
            ),
        )
    result = phase.get("result")
    if not isinstance(result, dict):
        raise fail(
            "PLAN_RESULT_MISSING",
            "PLANNING phase {phase} carries no result".format(phase=phase.get("phaseId")),
        )
    problems = plan_problems(result)
    if problems:
        raise fail(
            "PLAN_RESULT_MISSING",
            "PLANNING phase {phase} carries no usable plan: {problems}".format(
                phase=phase.get("phaseId"), problems="; ".join(problems)
            ),
        )
    return result


if __name__ == "__main__":
    main()
