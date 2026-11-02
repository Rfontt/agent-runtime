"""Gate ordering, layer filtering, and exit-code rules."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .fixtures import add_lint, run_script, seeded_project
from .harness import expect


def _payload(process) -> dict:
    try:
        return json.loads(process.stdout)
    except json.JSONDecodeError:
        return {"stdout": process.stdout, "stderr": process.stderr, "returncode": process.returncode}


def gate_runs_in_phase_order() -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = seeded_project(Path(directory))
        root, environment = add_lint(root)
        completed = run_script("run.py", root, "--json", environment=environment)
        payload = _payload(completed)
        concerns = [entry.get("concern") for entry in payload.get("results", [])]
        transitions = [value for index, value in enumerate(concerns) if index == 0 or value != concerns[index - 1]]
        return expect(
            completed.returncode == 0
            and transitions == ["validation", "checks", "lint", "eval"]
            and payload.get("total") == 12,
            repr(payload),
        )


def one_layer_runs_only_its_rules() -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = seeded_project(Path(directory))
        root, environment = add_lint(root)
        completed = run_script("run.py", root, "--layer", "domain", "--json", environment=environment)
        payload = _payload(completed)
        return expect(
            completed.returncode == 0
            and payload.get("total") == 5
            and {entry.get("layer") for entry in payload.get("results", [])} == {"domain"},
            repr(payload),
        )


def lint_failure_fails_the_gate() -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = seeded_project(Path(directory))
        root, environment = add_lint(root, with_issue=True)
        completed = run_script("run.py", root, "--layer", "domain", "--json", environment=environment)
        payload = _payload(completed)
        failures = [entry for entry in payload.get("results", []) if entry.get("status") == "fail"]
        return expect(
            completed.returncode == 1
            and payload.get("failed") == 1
            and failures[0].get("concern") == "lint"
            and failures[0].get("issues", [{}])[0].get("linter") == "depguard",
            repr(payload),
        )


RULES = (
    ("GATE-01", "the gate runs validations, rule checks, lint, then catalog eval", gate_runs_in_phase_order),
    ("GATE-02", "one selected layer excludes the other layers", one_layer_runs_only_its_rules),
    ("GATE-03", "a lint issue exits 1 and stays in the contract", lint_failure_fails_the_gate),
)
