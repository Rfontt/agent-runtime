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


def schema_rejects_an_artifact_outside_the_kind_catalog() -> Optional[str]:
    errors = validate_result(invalid_skill_result(), SCHEMA)
    return expect(any("kind" in error for error in errors), "invalid artifact kind was accepted by the schema")


def planner_output_has_v2_shape_and_no_team() -> Optional[str]:
    contract = PLANNER.build_grill_result(
        WORKFLOW_ID, PHASE_ID, answers_valid(), ["aggregate", "command", "endpoint"], CONFIG
    )
    if contract.get("schemaVersion") != 2:
        return "planner output schemaVersion is not 2"
    if "team" in contract:
        return "planner output still has the team key"
    if "artifacts" not in contract:
        return "planner output is missing the artifacts key"
    if contract.get("revision") != 1:
        return "planner output revision is not 1"
    return None


def planner_output_without_artifacts_is_rejected_by_schema() -> Optional[str]:
    contract = PLANNER.build_grill_result(
        WORKFLOW_ID, PHASE_ID, answers_valid(), ["aggregate", "command", "endpoint"], CONFIG
    )
    return expect(
        any("artifacts" in error for error in validate_result(contract, SCHEMA)),
        "empty artifacts array was accepted by the schema",
    )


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
    ("CONTRACT-02", "an artifact kind outside the catalog is rejected", schema_rejects_an_artifact_outside_the_kind_catalog),
    ("CONTRACT-03", "the planner output has v2 shape and no team key", planner_output_has_v2_shape_and_no_team),
    ("CONTRACT-04", "the planner output without artifacts is rejected by the schema", planner_output_without_artifacts_is_rejected_by_schema),
    ("CONTRACT-05", "consumers read only AWAITING_APPROVAL with a non-null result", only_awaiting_approval_is_readable),
    ("CONTRACT-06", "only AWAITING_APPROVAL with a result is readable", every_other_state_is_unreadable),
)