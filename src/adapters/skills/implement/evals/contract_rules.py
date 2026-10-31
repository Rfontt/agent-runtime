"""Contract rules: the plan implement reads, the result it writes and the ops it ships.

The plan is authored elsewhere, so this family pins the part of it implement depends on:
the coordinates, the isolation contract, the team and the op vocabulary. The result side
pins what the phase receives. The last rule guards the copied applier against drift from
the plan skill it came from.
"""

from __future__ import annotations

import copy
import hashlib
import re
from typing import Optional

import apply_ops
from implement_rules import PLAN_SKILL, SKILL_ROOT, load_schema, plan_problems, validate_result

from .fixtures import implement_result, plan_approved
from .harness import expect

SCHEMA = load_schema()
OP_ROW = re.compile(r"^\|\s*`([a-z_]+)`\s*\|")


def the_approved_plan_satisfies_the_contract() -> Optional[str]:
    problems = plan_problems(plan_approved())
    return expect(not problems, "; ".join(problems))


def an_op_outside_the_vocabulary_is_rejected() -> Optional[str]:
    plan = copy.deepcopy(plan_approved())
    plan["steps"][1]["updates"][1]["op"] = "delete_symbol"
    problems = plan_problems(plan)
    return expect(
        any("edit-ops vocabulary" in problem for problem in problems),
        "a plan carrying an op outside the vocabulary was accepted",
    )


def a_plan_without_steps_is_rejected() -> Optional[str]:
    plan = copy.deepcopy(plan_approved())
    plan["steps"] = []
    problems = plan_problems(plan)
    return expect(
        any(problem.startswith("steps:") for problem in problems),
        "a plan with no step was accepted",
    )


def a_plan_without_isolation_is_rejected() -> Optional[str]:
    plan = copy.deepcopy(plan_approved())
    del plan["isolation"]
    problems = plan_problems(plan)
    return expect(
        any(problem.startswith("isolation:") for problem in problems),
        "a plan without the isolation contract was accepted",
    )


def a_step_outside_the_team_is_rejected() -> Optional[str]:
    plan = copy.deepcopy(plan_approved())
    plan["steps"][3]["agent"] = "infra"
    problems = plan_problems(plan)
    return expect(
        any("is not a team agent" in problem for problem in problems),
        "a step executed by an agent outside the team was accepted",
    )


def a_duplicated_step_order_is_rejected() -> Optional[str]:
    plan = copy.deepcopy(plan_approved())
    plan["steps"][2]["order"] = 2
    problems = plan_problems(plan)
    return expect(
        any("appears twice" in problem for problem in problems),
        "two steps sharing an order were accepted",
    )


def the_result_schema_accepts_the_valid_fixture() -> Optional[str]:
    errors = validate_result(implement_result(), SCHEMA)
    return expect(not errors, "; ".join(errors))


def the_result_schema_rejects_an_unknown_step_status() -> Optional[str]:
    result = implement_result()
    result["steps"][0]["status"] = "skipped"
    errors = validate_result(result, SCHEMA)
    return expect(
        any("steps[0].status" in error for error in errors),
        "a step status outside applied/failed was accepted",
    )


def the_result_schema_rejects_an_unknown_acceptance_status() -> Optional[str]:
    result = implement_result()
    result["steps"][1]["acceptance"][0]["status"] = "maybe"
    errors = validate_result(result, SCHEMA)
    return expect(
        any("acceptance[0].status" in error for error in errors),
        "an acceptance status outside passed/failed was accepted",
    )


def the_result_schema_requires_the_summary() -> Optional[str]:
    result = implement_result()
    del result["summary"]
    errors = validate_result(result, SCHEMA)
    return expect(
        any("missing required field summary" in error for error in errors),
        "a result without the summary was accepted",
    )


def the_shipped_docs_list_exactly_the_vocabulary() -> Optional[str]:
    text = (SKILL_ROOT / "references" / "edit-ops.md").read_text(encoding="utf-8")
    documented = []
    for line in text.splitlines():
        match = OP_ROW.match(line)
        if match:
            documented.append(match.group(1))
    return expect(
        sorted(documented) == sorted(apply_ops.OPS),
        "edit-ops.md documents {documented}, apply_ops ships {ops}".format(
            documented=", ".join(sorted(documented)), ops=", ".join(sorted(apply_ops.OPS))
        ),
    )


def the_applier_copy_matches_the_plan_skill() -> Optional[str]:
    copied = hashlib.sha256((SKILL_ROOT / "scripts" / "apply_ops.py").read_bytes()).hexdigest()
    source = PLAN_SKILL / "scripts" / "apply_ops.py"
    if not source.is_file():
        return "the plan skill is not installed next to implement: " + str(source)
    original = hashlib.sha256(source.read_bytes()).hexdigest()
    return expect(
        copied == original,
        "apply_ops.py drifted from the plan skill ({copied} != {original})".format(
            copied=copied, original=original
        ),
    )


def a_relative_target_root_is_rejected() -> Optional[str]:
    plan = copy.deepcopy(plan_approved())
    plan["target"]["root"] = "relative/project"
    problems = plan_problems(plan)
    return expect(
        any(problem.startswith("target.root:") for problem in problems),
        "a plan whose target root is not absolute was accepted",
    )


RULES = (
    ("CONTRACT-01", "the approved fixture satisfies the plan contract", the_approved_plan_satisfies_the_contract),
    ("CONTRACT-02", "an op outside the vocabulary is rejected", an_op_outside_the_vocabulary_is_rejected),
    ("CONTRACT-03", "a plan with no steps is rejected", a_plan_without_steps_is_rejected),
    ("CONTRACT-04", "a plan without the isolation contract is rejected", a_plan_without_isolation_is_rejected),
    ("CONTRACT-05", "a step whose agent is outside the team is rejected", a_step_outside_the_team_is_rejected),
    ("CONTRACT-06", "two steps sharing an order are rejected", a_duplicated_step_order_is_rejected),
    ("CONTRACT-07", "the implement result satisfies its schema", the_result_schema_accepts_the_valid_fixture),
    ("CONTRACT-08", "a step status outside applied/failed is rejected", the_result_schema_rejects_an_unknown_step_status),
    ("CONTRACT-09", "an acceptance status outside passed/failed is rejected", the_result_schema_rejects_an_unknown_acceptance_status),
    ("CONTRACT-10", "the result summary is required", the_result_schema_requires_the_summary),
    ("CONTRACT-11", "references/edit-ops.md documents exactly the shipped vocabulary", the_shipped_docs_list_exactly_the_vocabulary),
    ("CONTRACT-12", "the apply_ops copy is byte-identical to the plan skill", the_applier_copy_matches_the_plan_skill),
    ("CONTRACT-13", "a target root that is not absolute is rejected", a_relative_target_root_is_rejected),
)
