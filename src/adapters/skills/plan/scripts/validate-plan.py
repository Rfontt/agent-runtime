#!/usr/bin/env python3
"""Validate a PLANNING design and report every violation as path: message."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from plan_result import (
    PLANNING_PATH,
    alternative_errors,
    anchor_errors,
    file_contract_errors,
    files_read_errors,
    filesystem_errors,
    guideline_errors,
    layer_errors,
    load_schema,
    role_errors,
    schema_errors,
    source_errors,
    team_relation_errors,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a PLANNING design result.")
    parser.add_argument("planfile")
    parser.add_argument("phaseId")
    parser.add_argument("workflowId")
    parser.add_argument("--source")
    parser.add_argument("--target")
    args = parser.parse_args()

    plan_path = Path(args.planfile)
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print("{path}: cannot read plan: {error}".format(path=args.planfile, error=error))
        sys.exit(2)

    planning, planning_error = _load_planning(plan, plan_path, args.target)
    errors: List[str] = []
    if planning_error is not None:
        errors.append(planning_error)
        planning = {"kinds": [], "layers": []}

    errors.extend(schema_errors(plan, load_schema()))
    errors.extend(identity_errors(plan, args))

    source: Optional[dict] = None
    if args.source:
        try:
            source = json.loads(Path(args.source).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            errors.append("source: cannot read {path}: {error}".format(path=args.source, error=error))
    else:
        print("skipped: source fidelity (--source not provided)", file=sys.stderr)
    if source is not None:
        errors.extend(source_errors(plan, source))

    errors.extend(alternative_errors(plan))
    errors.extend(guideline_errors(plan, planning))
    errors.extend(role_errors(plan, planning))
    errors.extend(layer_errors(plan, planning))
    errors.extend(file_contract_errors(plan))
    errors.extend(files_read_errors(plan))
    errors.extend(team_relation_errors(plan))

    if args.target:
        target = str(Path(args.target).expanduser().resolve())
        errors.extend(filesystem_errors(plan, target))
        errors.extend(anchor_errors(plan, target))
    else:
        print("skipped: filesystem truth (--target not provided)", file=sys.stderr)
        print("skipped: anchors (--target not provided)", file=sys.stderr)

    for error in errors:
        print(error)
    sys.exit(2 if errors else 0)


def identity_errors(plan: dict, args: argparse.Namespace) -> List[str]:
    if not isinstance(plan, dict):
        return []
    errors: List[str] = []
    if plan.get("workflowId") != args.workflowId:
        errors.append("workflowId: design says {actual}, argv says {expected}".format(
            actual=plan.get("workflowId"), expected=args.workflowId
        ))
    if plan.get("phaseId") != args.phaseId:
        errors.append("phaseId: design says {actual}, argv says {expected}".format(
            actual=plan.get("phaseId"), expected=args.phaseId
        ))
    return errors


def _load_planning(plan: dict, plan_path: Path, target: Optional[str]) -> tuple:
    candidates = []
    if target:
        candidates.append(Path(target).expanduser() / ".agent-runtime" / "planning.json")

    plan_root = None
    if isinstance(plan, dict) and isinstance(plan.get("target"), dict):
        root = plan["target"].get("root")
        if isinstance(root, str) and root:
            root_path = Path(root).expanduser()
            if not root_path.is_absolute():
                root_path = plan_path.resolve().parent / root_path
            plan_root = root_path
            candidates.append(root_path / ".agent-runtime" / "planning.json")

    for candidate in candidates:
        if candidate.is_file():
            try:
                return json.loads(candidate.read_text(encoding="utf-8")), None
            except (OSError, json.JSONDecodeError) as error:
                return None, "planning: cannot read {path}: {error}".format(
                    path=candidate, error=error
                )

    if PLANNING_PATH.is_file():
        try:
            return json.loads(PLANNING_PATH.read_text(encoding="utf-8")), None
        except (OSError, json.JSONDecodeError) as error:
            return None, "planning: cannot read {path}: {error}".format(
                path=PLANNING_PATH, error=error
            )

    searched = ", ".join(str(candidate) for candidate in candidates) or "no target"
    return None, "planning: no planning.json found (searched {searched})".format(searched=searched)


if __name__ == "__main__":
    main()
