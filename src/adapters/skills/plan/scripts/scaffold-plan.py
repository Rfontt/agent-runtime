"""Print the deterministic coordinate skeleton of a plan.

The scaffold owns the facts a model must never invent: the target root and its base
commit, the layout path of every artifact kind, whether that path already exists, the
new folders it implies and the anchor that resolves every existing file to one
declaration. The model fills goal, purpose, payload, acceptance, team and corrections.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_client import McpToolError, call_tool
from plan_rules import (
    GRILLING,
    NEW_FILE,
    PLANNING,
    UNIQUE,
    PlanRuleError,
    anchors_for,
    artifacts,
    classify,
    coordinates,
    git_base_commit,
    layer_for_kind,
    layer_index,
    load_config,
    missing_folders,
    render,
    require_approved_source,
    require_layout,
    resolve,
    single_phase,
    source_version,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Print the coordinate skeleton of a plan.")
    parser.add_argument("--workflow-id", required=True)
    parser.add_argument(
        "--target",
        default=None,
        help="governed project root; defaults to $AGENT_RUNTIME_WORKSPACE, then the current directory",
    )
    parser.add_argument("--phase-id", default=None, help="PLANNING phase id; derived from the workflow when omitted")
    parser.add_argument("--timeout", type=float, default=60.0, help="call timeout in seconds")
    return parser.parse_args()


def resolve_target(value: str) -> str:
    return value or os.environ.get("AGENT_RUNTIME_WORKSPACE") or os.getcwd()


def timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    args = parse_args()
    config = load_config()

    try:
        root = require_layout(Path(resolve_target(args.target)), config)
    except PlanRuleError as error:
        print("target: " + str(error), file=sys.stderr)
        sys.exit(2)

    try:
        workflow = call_tool("workflow.find", {"workflowId": args.workflow_id}, timeout=args.timeout)
    except McpToolError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    try:
        source_phase = single_phase(workflow, GRILLING)
        source = require_approved_source(source_phase)
        if source_version(source) == 1:
            raise PlanRuleError(
                "source result is schemaVersion 1: it carries no artifacts, so no step can name one"
            )
        if args.phase_id:
            phase = phase_by_id(workflow, args.phase_id)
        else:
            phase = single_phase(workflow, PLANNING)
    except PlanRuleError as error:
        print("source: " + str(error), file=sys.stderr)
        sys.exit(3)

    try:
        base_commit = git_base_commit(root)
        steps, warnings = build_steps(artifacts(source), config, root)
    except PlanRuleError as error:
        print("scaffold: " + str(error), file=sys.stderr)
        sys.exit(2)

    for warning in warnings:
        print("warning: " + warning, file=sys.stderr)

    plan = {
        "schemaVersion": 1,
        "workflowId": workflow.get("workflowId"),
        "phaseId": phase.get("phaseId"),
        "sourcePhaseId": source_phase.get("phaseId"),
        "target": {"root": str(root), "baseCommit": base_commit},
        "corrections": [],
        "steps": steps,
        "team": [],
        "errorCatalog": source.get("errorCatalog", []),
        "isolation": source.get("isolation", ""),
        "createdAt": timestamp(),
    }

    print(json.dumps(plan, indent=2))
    print(
        "scaffold: {artifacts} artifacts, {files} new files, {updates} updates, {warnings} warning(s)".format(
            artifacts=len(steps),
            files=sum(len(step["new_files"]) for step in steps),
            updates=sum(len(step["updates"]) for step in steps),
            warnings=len(warnings),
        ),
        file=sys.stderr,
    )


def phase_by_id(workflow: dict, phase_id: str) -> dict:
    for phase in workflow.get("phases", []):
        if phase.get("phaseId") == phase_id:
            if phase.get("phaseType") != PLANNING:
                raise PlanRuleError(
                    "phase {phase} is {actual}, not {expected}".format(
                        phase=phase_id, actual=phase.get("phaseType"), expected=PLANNING
                    )
                )
            return phase
    raise PlanRuleError("workflow {workflow} has no phase {phase}".format(
        workflow=workflow.get("workflowId"), phase=phase_id
    ))


def build_steps(entries, config: dict, root: Path):
    plan_steps = []
    warnings = []

    ordered = sorted(
        enumerate(entries),
        key=lambda item: (layer_index(layer_of(item[1], config), config), item[0]),
    )

    for order, (_, artifact) in enumerate(ordered, start=1):
        layer = layer_of(artifact, config)
        kind = str(artifact.get("kind"))
        name = str(artifact.get("name"))
        new_files = []
        updates = []
        paths = []

        for candidate in coordinates(config, artifact):
            paths.append(candidate["path"])
            if classify(root, candidate["path"]) == NEW_FILE:
                new_files.append(
                    {
                        "path": candidate["path"],
                        "kind": kind if candidate["role"] == "source" else "test",
                        "purpose": "",
                    }
                )
                continue
            matched = anchors_for(config, layer, kind, candidate["path"])
            if not matched:
                warnings.append(
                    "artifact {name}: {path} exists and no anchor pattern matches it, author the update".format(
                        name=name, path=candidate["path"]
                    )
                )
                continue
            for anchor in matched:
                scope = render_anchor(anchor["scope"], artifact)
                text = render_anchor(anchor["anchor"], artifact)
                resolved_scope = resolve(root, candidate["path"], scope)
                resolved_anchor = resolve(root, candidate["path"], text)
                if resolved_scope["resolution"] == UNIQUE and resolved_anchor["resolution"] == UNIQUE:
                    updates.append(
                        {
                            "path": candidate["path"],
                            "scope": scope,
                            "anchor": text,
                            "line_hint": resolved_anchor["line_hint"],
                            "op": anchor["op"],
                            "payload": {},
                        }
                    )
                else:
                    warnings.append(
                        "artifact {name}: anchor {anchor!r} in {path} is {resolution}".format(
                            name=name,
                            anchor=text,
                            path=candidate["path"],
                            resolution=resolved_anchor["resolution"],
                        )
                    )

        plan_steps.append(
            {
                "order": order,
                "layer": layer,
                "agent": layer,
                "artifact": name,
                "goal": "",
                "new_folders": sorted(set(missing_folders(root, paths))),
                "new_files": new_files,
                "updates": updates,
                "acceptance": [],
            }
        )

    return plan_steps, warnings


def layer_of(artifact: dict, config: dict) -> str:
    return layer_for_kind(config, str(artifact.get("kind")))


def render_anchor(template: str, artifact: dict) -> str:
    return render(template, artifact)


if __name__ == "__main__":
    main()
