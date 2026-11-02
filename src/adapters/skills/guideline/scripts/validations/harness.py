"""Validation harness with the shared rule-eval result contract."""

from __future__ import annotations

import json
import sys
from typing import Callable, Optional, Sequence, Tuple

Rule = Tuple[str, str, str, Callable[[], Optional[str]]]


def check(rule_id: str, source: str, expectation: str, evaluate: Callable[[], Optional[str]]) -> dict:
    try:
        detail = evaluate()
    except Exception as error:  # noqa: BLE001 - a raised rule is a failed rule
        return result(rule_id, source, "fail", expectation, f"{type(error).__name__}: {error}")
    if detail is None:
        return result(rule_id, source, "pass", expectation, "ok")
    return result(rule_id, source, "fail", expectation, detail)


def result(rule_id: str, source: str, status: str, message: str, evidence: str) -> dict:
    return {
        "id": rule_id,
        "source": source,
        "status": status,
        "severity": "error",
        "message": message,
        "evidence": evidence,
    }


def expect(condition: bool, detail: str) -> Optional[str]:
    return None if condition else detail


def unpack(spec) -> tuple:
    """A validation rule carries its guideline source; a rejection proof need not."""
    if len(spec) == 4:
        return tuple(spec)
    rule_id, expectation, evaluate = spec
    return rule_id, "", expectation, evaluate


def run(rule_specs) -> None:
    results = [
        check(rule_id, source, expectation, evaluate)
        for rule_id, source, expectation, evaluate in (unpack(spec) for spec in rule_specs)
    ]
    failures = [entry for entry in results if entry["status"] == "fail"]
    print(json.dumps({
        "results": results,
        "passed": len(results) - len(failures),
        "failed": len(failures),
        "total": len(results),
    }, indent=2))
    sys.exit(1 if failures else 0)
