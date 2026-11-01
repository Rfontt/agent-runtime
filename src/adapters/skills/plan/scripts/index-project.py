#!/usr/bin/env python3
"""Build the signature-level project map the planner researches against."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from plan_knowledge import (  # noqa: E402
    JsonArgumentParser,
    build_artifacts,
    ensure_governed,
    generated_at,
    head_commit,
    head_files,
    list_go_packages,
    load_planning,
    resolve_target,
    run_main,
)


def positive_integer(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("--limit must be at least 1")
    return parsed


def parse_args() -> argparse.Namespace:
    parser = JsonArgumentParser(
        description="Map a governed Go project at signature level."
    )
    parser.add_argument("--target", required=True, help="project root")
    parser.add_argument(
        "--format", choices=("json", "text"), default="json", help="output format"
    )
    parser.add_argument(
        "--limit",
        type=positive_integer,
        default=200,
        help="maximum files opened per package (default 200)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    target = resolve_target(args.target)
    planning = load_planning(target)
    ensure_governed(target)

    base_commit = head_commit(target)
    files = head_files(target)
    packages, truncated = list_go_packages(target, args.limit)
    artifacts = build_artifacts(planning, files)

    document = {
        "schemaVersion": 1,
        "target": str(target),
        "baseCommit": base_commit,
        "packages": packages,
        "artifacts": artifacts,
        "truncated": truncated,
        "generatedAt": generated_at(),
    }

    if args.format == "text":
        for package in packages:
            print(
                "package {name} {dir} {types} types {funcs} funcs".format(
                    name=package["name"],
                    dir=package["dir"],
                    types=len(package["types"]),
                    funcs=len(package["funcs"]),
                )
            )
        for artifact in artifacts:
            print(
                "artifact {kind} {role} {path} {status}".format(
                    kind=artifact["kind"],
                    role=artifact["role"],
                    path=artifact["path"],
                    status="exists" if artifact["exists"] else "missing",
                )
            )
    else:
        print(json.dumps(document, indent=2, ensure_ascii=False))

    print(
        "index-project: {packages} package(s), {artifacts} artifact(s) at {commit}{truncated}".format(
            packages=len(packages),
            artifacts=len(artifacts),
            commit=base_commit,
            truncated=" (file limit reached)" if truncated else "",
        ),
        file=sys.stderr,
    )


if __name__ == "__main__":
    run_main(main)
