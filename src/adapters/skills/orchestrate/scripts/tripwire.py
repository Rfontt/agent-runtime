"""Capture and compare target git state to prove a read-only stage."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

import git_state
import tripwire_model
import tripwire_snapshot


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Compare target git state around a stage.")
    parser.add_argument("--target", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--snapshot")
    mode.add_argument("--compare")
    args = parser.parse_args(argv)

    try:
        git_state.ensure_repository(args.target)
    except git_state.GitError:
        print("target: not a git repository: " + args.target, file=sys.stderr)
        return 1

    if args.compare and not Path(args.compare).is_file():
        print("snapshot: not found: " + args.compare, file=sys.stderr)
        return 2

    try:
        current = _capture(args.target)
    except git_state.GitError as error:
        print("target: " + str(error), file=sys.stderr)
        return 1

    if args.snapshot:
        try:
            Path(args.snapshot).write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
        except OSError as error:
            print("snapshot: cannot write: " + str(error), file=sys.stderr)
            return 1
        return 0

    before = tripwire_snapshot.read(args.compare)
    if before is None:
        return 2
    moved = tripwire_model.differences(before, current)
    if moved:
        for path in moved:
            print("drift: " + path, file=sys.stderr)
        return 2
    print(json.dumps({"status": "clean"}))
    return 0


def _capture(root: str) -> Dict[str, object]:
    return tripwire_model.capture(
        git_state.head(root),
        git_state.status(root),
        lambda path: git_state.untracked(root, path),
    )


if __name__ == "__main__":
    sys.exit(main())
