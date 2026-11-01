"""Evaluation harness for the runtime-side guideline eval.

The output contract is the same one every skill eval uses:
{"results": [...], "passed": n, "failed": n, "total": n}, exit 1 when any rule fails.
"""

from __future__ import annotations

import json
import sys
from typing import Callable, Optional, Sequence, Tuple

Rule = Tuple[str, str, Callable[[], Optional[str]]]


def check(rule_id: str, expectation: str, evaluate: Callable[[], Optional[str]]) -> dict:
    try:
        detail = evaluate()
    except Exception as error:  # noqa: BLE001 - a raised rule is a failed rule
        return result(rule_id, "fail", expectation, f"{type(error).__name__}: {error}")
    if detail is None:
        return result(rule_id, "pass", expectation, "ok")
    return result(rule_id, "fail", expectation, detail)


def result(rule_id: str, status: str, message: str, evidence: str) -> dict:
    return {"id": rule_id, "status": status, "severity": "error", "message": message, "evidence": evidence}


def expect(condition: bool, detail: str) -> Optional[str]:
    return None if condition else detail


def run(rule_specs: Sequence[Rule]) -> None:
    results = [check(rule_id, expectation, evaluate) for rule_id, expectation, evaluate in rule_specs]
    failures = [entry for entry in results if entry["status"] == "fail"]
    print(json.dumps({
        "results": results,
        "passed": len(results) - len(failures),
        "failed": len(failures),
        "total": len(results),
    }, indent=2))
    sys.exit(1 if failures else 0)
