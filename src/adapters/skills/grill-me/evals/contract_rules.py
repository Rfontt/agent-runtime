"""Contract rules: the result schema and the state gate consumers rely on."""

from __future__ import annotations

from typing import Optional

from grill_result import load_schema, validate_result
from grill_rules import result_is_readable

from .fixtures import (
    CONFIG,
    PHASE_ID,
    WORKFLOW_ID,
    answers_valid,
    invalid_skill_result,
    valid_result,
    wrong_state_result,
)
from .harness import expect, load_module

SCHEMA = load_schema()
PLANNER = load_module("grill-planner.py")


def schema_accepts_the_valid_fixture() -> Optional[str]:
    errors = validate_result(valid_result(), SCHEMA)
    return expect(not errors, "; ".join(errors))


def schema_rejects_a_skill_outside_the_catalog() -> Optional[str]:
    errors = validate_result(invalid_skill_result(), SCHEMA)
    return expect(any("skills" in error for error in errors), "invalid skill fixture was accepted by the schema")


def planner_output_satisfies_the_schema() -> Optional[str]:
    contract = PLANNER.build_grill_result(
        WORKFLOW_ID, PHASE_ID, answers_valid(), ["aggregate", "command", "endpoint"], CONFIG
    )
    return expect(not validate_result(contract, SCHEMA), "planner output does not satisfy the schema")


def only_awaiting_approval_is_readable() -> Optional[str]:
    return expect(
        result_is_readable("AWAITING_APPROVAL", valid_result())
        and not result_is_readable("IN_PROGRESS", wrong_state_result())
        and not result_is_readable("AWAITING_APPROVAL", None),
        "the state gate accepted an unreadable phase",
    )


def every_other_state_is_unreadable() -> Optional[str]:
    return expect(
        result_is_readable("AWAITING_APPROVAL", valid_result())
        and not result_is_readable("IN_PROGRESS", valid_result())
        and not result_is_readable("APPROVED", valid_result())
        and not result_is_readable("REPROVED", valid_result())
        and not result_is_readable("COMPLETED", valid_result()),
        "the state gate accepted a phase consumers must not read",
    )


RULES = (
    ("CONTRACT-01", "the valid fixture satisfies the result schema", schema_accepts_the_valid_fixture),
    ("CONTRACT-02", "a skill name outside the catalog is rejected", schema_rejects_a_skill_outside_the_catalog),
    ("CONTRACT-03", "the planner output for a valid answer set satisfies the schema", planner_output_satisfies_the_schema),
    ("CONTRACT-04", "consumers read only AWAITING_APPROVAL with a non-null result", only_awaiting_approval_is_readable),
    ("CONTRACT-05", "only AWAITING_APPROVAL with a result is readable", every_other_state_is_unreadable),
)
