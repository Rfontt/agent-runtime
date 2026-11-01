from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import Optional

EVAL_DIR = Path(__file__).resolve().parent
VALIDATIONS_DIR = EVAL_DIR.parent
sys.path.insert(0, str(VALIDATIONS_DIR))

import harness  # noqa: E402
import run as validation_run  # noqa: E402
import support  # noqa: E402

_RULES = {
    rule_id: (rule_id, source, expectation, evaluate)
    for rule_id, source, expectation, evaluate in validation_run.load_rules()
}


def _write_case(directory: Path, files: dict[str, str]) -> None:
    content = {"go.mod": "module example.test/project\n\ngo 1.22\n", **files}
    for relative_path, text in content.items():
        path = directory / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _check_case(rule_id: str, files: dict[str, str]) -> dict:
    rule_id, source, expectation, evaluate = _RULES[rule_id]
    with tempfile.TemporaryDirectory(prefix="validation-eval-") as temporary:
        directory = Path(temporary)
        _write_case(directory, files)
        support.configure(directory)
        return harness.check(rule_id, source, expectation, evaluate)


def assert_rejection(rule_id: str, good: dict[str, str], broken: dict[str, str]) -> Optional[str]:
    accepted = _check_case(rule_id, good)
    if accepted["status"] != "pass":
        return f"good case did not pass: {accepted['evidence']}"
    rejected = _check_case(rule_id, broken)
    if rejected["status"] != "fail":
        return "broken case was accepted"
    if rejected["id"] != rule_id:
        return f"rejection used unexpected rule id {rejected['id']}"
    return None
