"""Validate a grill result from any skill folder.

Reuses the single implementation in grill_result.py and optionally checks the
workflow and phase ids supplied by the caller. Violations print path: message.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grill_result import validate_result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a grill result.")
    parser.add_argument("--file", required=True, help="result JSON file, or - for stdin")
    parser.add_argument("--workflow", help="workflowId the result must carry")
    parser.add_argument("--phase", help="phaseId the result must carry")
    return parser.parse_args()


def read_result(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args()
    try:
        result = json.loads(read_result(args.file))
    except (OSError, json.JSONDecodeError) as error:
        print("{path}: cannot read result: {error}".format(path=args.file, error=error), file=sys.stderr)
        return 2

    errors = validate_result(result)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 2

    for field, expected in (("workflowId", args.workflow), ("phaseId", args.phase)):
        if expected is not None and result[field] != expected:
            print(
                "{field}: result is {actual}, expected {expected}".format(
                    field=field, actual=result[field], expected=expected
                ),
                file=sys.stderr,
            )
            return 2

    print(json.dumps({
        "workflowId": result["workflowId"],
        "phaseId": result["phaseId"],
        "artifacts": len(result["artifacts"]),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
