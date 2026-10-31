"""Resolve every anchor of a plan against the real target before anything is edited.

The target has to sit on the commit the plan was authored against: a moved HEAD means the
plan no longer describes the code, and the answer is a replan, never an improvised edit.
--allow-drift re-resolves the anchors against the commit that is checked out now instead
of refusing. One line per update reports unique, ambiguous or missing; anything that is
not unique exits 1.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from implement_rules import (
    AMBIGUOUS,
    MISSING,
    UNIQUE,
    ImplementRuleError,
    anchor_line,
    fail,
    git_head,
    load_config,
    plan_problems,
    target_root,
    update_rows,
)

ENVIRONMENT_CODES = ("RG_", "GIT_")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Resolve the anchors of a plan against its target.")
    parser.add_argument("planfile")
    parser.add_argument(
        "--allow-drift",
        action="store_true",
        help="re-resolve against the commit that is checked out instead of refusing",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        plan = json.loads(Path(args.planfile).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print("planfile: cannot read {path}: {error}".format(path=args.planfile, error=error), file=sys.stderr)
        sys.exit(2)

    config = load_config()
    try:
        root = load_target(plan, config)
    except ImplementRuleError as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)

    base = str((plan.get("target") or {}).get("baseCommit"))
    try:
        head = git_head(root)
    except ImplementRuleError as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)

    if head != base:
        if not args.allow_drift:
            print(
                "DRIFT: target {root} is at {head}, the plan was authored at {base}; replan instead of editing".format(
                    root=root, head=head, base=base
                ),
                file=sys.stderr,
            )
            sys.exit(1)
        print(
            "drift: re-resolving against {head}, the plan was authored at {base}".format(
                head=head, base=base
            ),
            file=sys.stderr,
        )

    try:
        rows = update_rows(root, plan)
    except ImplementRuleError as error:
        print(str(error), file=sys.stderr)
        sys.exit(2 if str(error).startswith(ENVIRONMENT_CODES) else 1)

    for row in rows:
        print(anchor_line(row))

    counts = {UNIQUE: 0, AMBIGUOUS: 0, MISSING: 0}
    for row in rows:
        counts[row["resolution"]] = counts.get(row["resolution"], 0) + 1
    print(
        "anchors: {total} updates, {unique} unique, {ambiguous} ambiguous, {missing} missing".format(
            total=len(rows),
            unique=counts[UNIQUE],
            ambiguous=counts[AMBIGUOUS],
            missing=counts[MISSING],
        )
    )

    stale = [row for row in rows if row["resolution"] != UNIQUE]
    if stale:
        for row in stale:
            print(
                "stale: step {step} | {path} | {scope} | {resolution}".format(
                    step=row["step"],
                    path=row["path"],
                    scope=row["scope"],
                    resolution=row["resolution"],
                ),
                file=sys.stderr,
            )
        sys.exit(1)


def load_target(plan: dict, config: dict) -> Path:
    problems = plan_problems(plan)
    if problems:
        raise fail("PLAN_MALFORMED", "; ".join(problems))
    return target_root(plan, config)


if __name__ == "__main__":
    main()
