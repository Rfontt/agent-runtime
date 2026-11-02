"""Evaluation harness: runs rules and reports the skill family contract.

The output contract is {"results": [...], "passed": n, "failed": n, "total": n} with
exit code 1 when any rule fails. A rule that raises is a failed rule, never a crash.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Callable, Optional, Sequence, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"

Rule = Tuple[str, str, Callable[[], Optional[str]]]


def check(rule_id: str, expectation: str, evaluate: Callable[[], Optional[str]]) -> dict:
    try:
        detail = evaluate()
    except Exception as error:  # noqa: BLE001 - a raised rule is a failed rule
        return result(
            rule_id,
            "fail",
            expectation,
            "{error}: {message}".format(error=type(error).__name__, message=error),
        )
    if detail is None:
        return result(rule_id, "pass", expectation, "ok")
    return result(rule_id, "fail", expectation, detail)


def result(rule_id: str, status: str, message: str, evidence: str) -> dict:
    return {
        "id": rule_id,
        "status": status,
        "severity": "error",
        "message": message,
        "evidence": evidence,
    }


def expect(condition: bool, detail: str) -> Optional[str]:
    return None if condition else detail


def raises(expected, call) -> bool:
    try:
        call()
    except expected:
        return True
    return False


def load_module(filename: str, directory: Optional[Path] = None):
    path = (directory or SCRIPTS_DIR) / filename
    spec = importlib.util.spec_from_file_location(
        filename.replace("-", "_").replace(".py", ""), path
    )
    if spec is None or spec.loader is None:
        raise ImportError("cannot load " + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
