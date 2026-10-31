"""Validate a plan against the schema, the source grill result and the target filesystem.

The checks run in a fixed order and the script stops at the first failure, so the model
always fixes one thing at a time: schema, ids, corrections, relations, filesystem truth
and anchors. Anchors are also refreshed in place, and the resolved table is printed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import NoReturn

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool
from plan_result import validate_result
from plan_rules import (
    GRILLING,
    PLANNING,
    PlanRuleError,
    anchor_rows,
    correction_errors,
    filesystem_errors,
    load_config,
    refresh_line_hints,
    relation_errors,
    require_approved_source,
    single_phase,
    source_version,
)

FAILURE = 2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a plan result.")
    parser.add_argument("planfile")
    parser.add_argument("phaseId")
    parser.add_argument("workflowId")
    parser.add_argument(
        "--source",
        default=None,
        help="read the source grill result from a file instead of the runtime (offline validation)",
    )
    parser.add_argument("--timeout", type=float, default=60.0, help="call timeout in seconds")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        plan = json.loads(Path(args.planfile).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        fail("planfile: cannot read {path}: {error}".format(path=args.planfile, error=error))

    errors = validate_result(plan)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        sys.exit(FAILURE)

    try:
        source, source_phase, workflow = load_source(args)
    except PlanRuleError as error:
        fail("source: " + str(error))
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    errors = identity_errors(plan, args, source, source_phase, workflow)
    if errors:
        fail(errors[0])

    errors = correction_errors(source, plan)
    if errors:
        fail(errors[0])

    config = load_config()
    relation_problems, warnings = relation_errors(source, plan, config)
    if relation_problems:
        fail(relation_problems[0])

    root = Path(str(plan["target"]["root"]))
    if not root.is_dir():
        fail("target.root: {root} is not a directory".format(root=root))

    filesystem_problems, filesystem_warnings = filesystem_errors(root, plan)
    if filesystem_problems:
        fail(filesystem_problems[0])

    try:
        rows = anchor_rows(root, plan)
    except PlanRuleError as error:
        fail("anchors: " + str(error))

    for row in rows:
        if row["resolution"] != "unique":
            fail(
                "{path}: scope {scope!r} is {resolution} ({matches} matches)".format(
                    path=row["path"],
                    scope=row["scope"],
                    resolution=row["resolution"],
                    matches=row["matches"],
                )
            )

    for warning in warnings + filesystem_warnings:
        print("warning: " + warning, file=sys.stderr)

    refreshed = refresh_line_hints(plan, rows)
    if refreshed:
        Path(args.planfile).write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

    print_table(rows)
    print(
        "valid: {steps} steps, {files} new files, {anchors} anchors resolved, {refreshed} line hints refreshed, {warnings} warning(s)".format(
            steps=len(plan["steps"]),
            files=sum(len(step["new_files"]) for step in plan["steps"]),
            anchors=len(rows),
            refreshed=refreshed,
            warnings=len(warnings) + len(filesystem_warnings),
        )
    )


def load_source(args: argparse.Namespace):
    if args.source:
        try:
            source = json.loads(Path(args.source).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise PlanRuleError("cannot read source result: " + str(error))
        if source.get("workflowId") != args.workflowId:
            raise PlanRuleError(
                "source result belongs to workflow {actual}, argv says {expected}".format(
                    actual=source.get("workflowId"), expected=args.workflowId
                )
            )
        return source, {"phaseId": source.get("phaseId"), "state": "APPROVED", "phaseType": GRILLING}, None

    workflow = call_tool("workflow.find", {"workflowId": args.workflowId}, timeout=args.timeout)
    source_phase = single_phase(workflow, GRILLING)
    source = require_approved_source(source_phase)
    if source_version(source) == 1:
        raise PlanRuleError("source result is schemaVersion 1 and carries no artifacts")
    return source, source_phase, workflow


def identity_errors(plan: dict, args: argparse.Namespace, source: dict, source_phase: dict, workflow):
    errors = []
    if plan["workflowId"] != args.workflowId:
        errors.append(
            "workflowId: plan says {actual}, argv says {expected}".format(
                actual=plan["workflowId"], expected=args.workflowId
            )
        )
    if plan["phaseId"] != args.phaseId:
        errors.append(
            "phaseId: plan says {actual}, argv says {expected}".format(
                actual=plan["phaseId"], expected=args.phaseId
            )
        )
    if plan["sourcePhaseId"] != source.get("phaseId"):
        errors.append(
            "sourcePhaseId: plan says {actual}, the source result belongs to {expected}".format(
                actual=plan["sourcePhaseId"], expected=source.get("phaseId")
            )
        )
    elif source_phase.get("phaseId") != source.get("phaseId"):
        errors.append(
            "sourcePhaseId: plan says {actual}, the GRILLING phase is {expected}".format(
                actual=plan["sourcePhaseId"], expected=source_phase.get("phaseId")
            )
        )
    if workflow is not None:
        phase = next(
            (entry for entry in workflow.get("phases", []) if entry.get("phaseId") == args.phaseId),
            None,
        )
        if phase is None:
            errors.append(
                "phaseId: {phase} is not a phase of workflow {workflow}".format(
                    phase=args.phaseId, workflow=args.workflowId
                )
            )
        elif phase.get("phaseType") != PLANNING:
            errors.append(
                "phaseId: {phase} is {actual}, not {expected}".format(
                    phase=args.phaseId, actual=phase.get("phaseType"), expected=PLANNING
                )
            )
    return errors


def print_table(rows) -> None:
    if not rows:
        print("anchors: none")
        return
    header = ("step", "path", "scope", "resolution", "line")
    widths = [
        max(len(header[0]), max([len(str(row["step"])) for row in rows])),
        max(len(header[1]), max([len(row["path"]) for row in rows])),
        max(len(header[2]), max([len(row["scope"]) for row in rows])),
        len(header[3]),
        len(header[4]),
    ]
    print("  ".join(value.ljust(width) for value, width in zip(header, widths)))
    for row in rows:
        values = (
            str(row["step"]),
            row["path"],
            row["scope"],
            row["resolution"],
            str(row["line_hint"]),
        )
        print("  ".join(value.ljust(width) for value, width in zip(values, widths)))


def fail(message: str) -> NoReturn:
    print(message, file=sys.stderr)
    sys.exit(FAILURE)


if __name__ == "__main__":
    main()
