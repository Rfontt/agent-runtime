#!/usr/bin/env python3
"""Describe a planning kind: where it lives and which guideline is available."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from plan_knowledge import (  # noqa: E402
    JsonArgumentParser,
    ensure_governed,
    family,
    guideline_files,
    guideline_provided,
    guideline_relative,
    load_planning,
    require_kind,
    resolve_target,
    run_main,
)


def parse_args() -> argparse.Namespace:
    parser = JsonArgumentParser(
        description="Look up the layer, paths and guideline of a planning kind."
    )
    parser.add_argument("--target", required=True, help="project root")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--kind", help="planning kind")
    choice.add_argument("--list", action="store_true", help="list every kind")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    target = resolve_target(args.target)
    planning = load_planning(target)
    ensure_governed(target)

    if args.list:
        items = [_list_item(target, entry) for entry in planning["kinds"]]
        print(json.dumps(items, indent=2, ensure_ascii=False))
        for item in items:
            print(
                "kind {kind}: {status} ({path})".format(
                    kind=item["kind"],
                    status="provided" if item["provided"] else "guideline missing",
                    path=item["guidelinePath"],
                ),
                file=sys.stderr,
            )
        return

    entry = require_kind(target, planning, args.kind)
    document = {
        "kind": entry["kind"],
        "layer": entry["layer"],
        "guidelinePath": guideline_relative(entry),
        "provided": guideline_provided(target, entry),
        "files": _family(entry),
        "guidelineFiles": guideline_files(target, entry),
    }
    print(json.dumps(document, indent=2, ensure_ascii=False))
    print(
        "describe-kind: {kind} is in {layer}, guideline {path}".format(
            kind=document["kind"],
            layer=document["layer"],
            path=document["guidelinePath"],
        ),
        file=sys.stderr,
    )


def _list_item(target: Path, entry: dict) -> dict:
    return {
        "kind": entry["kind"],
        "layer": entry["layer"],
        "guidelinePath": guideline_relative(entry),
        "provided": guideline_provided(target, entry),
        "files": _family(entry),
        "guidelineFiles": guideline_files(target, entry),
    }


def _family(entry: dict) -> list:
    return [
        {
            "role": role.get("role", ""),
            "path": role.get("path", ""),
            "testPath": role.get("testPath", ""),
            "optional": bool(role.get("optional", False)),
        }
        for role in family(entry)
    ]


if __name__ == "__main__":
    run_main(main)
