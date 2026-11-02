#!/usr/bin/env python3
"""Prove that every layer lint config rejects the violation it exists for.

A boundary rule that never fails is decoration: each case builds a throwaway Go module with one
violation and asserts the layer failed naming the rule id.

Usage: python3 .agent-runtime/lint/eval/run_eval.py [--case <id>]
"""

from __future__ import annotations

import argparse
import json
import sys

from .cases import CASES
from .fixture import rejects


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", default=None)
    args = parser.parse_args()

    selected = [case for case in CASES if not args.case or case[0] in args.case]
    failures = 0
    for case_id, layer, rule, relative, contents in selected:
        detail = rejects(layer, rule, relative, contents)
        failures += 0 if detail is None else 1
        print(f"{case_id}: {'pass' if detail is None else f'fail — {detail}'}")

    print(json.dumps({"passed": len(selected) - failures, "failed": failures, "total": len(selected)}))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
