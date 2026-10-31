"""Contract rules: the result schema, its enums and the source versions the skill reads."""

from __future__ import annotations

import copy
from typing import Optional

from plan_result import load_schema, validate_result
from plan_rules import artifacts, source_version

from .fixtures import plan_valid, source_v1, source_v2
from .harness import expect

SCHEMA = load_schema()


def schema_accepts_the_valid_fixture() -> Optional[str]:
    errors = validate_result(plan_valid(), SCHEMA)
    return expect(not errors, "; ".join(errors))


def schema_rejects_an_unknown_op() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["steps"][1]["updates"][0]["op"] = "delete_symbol"
    errors = validate_result(plan, SCHEMA)
    return expect(
        any("op" in error for error in errors),
        "an op outside the vocabulary was accepted by the schema",
    )


def schema_rejects_a_skill_outside_the_catalog() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["team"][0]["skills"] = ["create-aggregate", "deploy-database"]
    errors = validate_result(plan, SCHEMA)
    return expect(
        any("skills" in error for error in errors),
        "a skill outside the catalog was accepted by the schema",
    )


def schema_rejects_a_target_without_an_absolute_root() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["target"]["root"] = "relative/project"
    errors = validate_result(plan, SCHEMA)
    return expect(
        any("target.root" in error for error in errors),
        "a relative target root was accepted by the schema",
    )


def schema_rejects_a_base_commit_that_is_not_a_sha() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["target"]["baseCommit"] = "HEAD"
    errors = validate_result(plan, SCHEMA)
    return expect(
        any("baseCommit" in error for error in errors),
        "a base commit that is not a sha was accepted by the schema",
    )


def schema_rejects_a_correction_without_a_reason() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["corrections"] = [{"field": "isolation", "from": "a", "to": "b"}]
    errors = validate_result(plan, SCHEMA)
    return expect(
        any("corrections[0]" in error for error in errors),
        "a correction without a reason was accepted by the schema",
    )


def schema_rejects_a_step_without_acceptance() -> Optional[str]:
    plan = copy.deepcopy(plan_valid())
    plan["steps"][0]["acceptance"] = []
    errors = validate_result(plan, SCHEMA)
    return expect(
        any("acceptance" in error for error in errors),
        "a step without acceptance criteria was accepted by the schema",
    )


def a_legacy_source_is_readable_but_carries_no_artifacts() -> Optional[str]:
    legacy = source_v1()
    current = source_v2()
    return expect(
        source_version(legacy) == 1 and artifacts(legacy) == [] and len(artifacts(current)) == 5,
        "the legacy source is not recognised as a v1 result without artifacts",
    )


RULES = (
    ("CONTRACT-01", "the valid fixture satisfies the result schema", schema_accepts_the_valid_fixture),
    ("CONTRACT-02", "an op outside the vocabulary is rejected", schema_rejects_an_unknown_op),
    ("CONTRACT-03", "a skill name outside the catalog is rejected", schema_rejects_a_skill_outside_the_catalog),
    ("CONTRACT-04", "a target root that is not absolute is rejected", schema_rejects_a_target_without_an_absolute_root),
    ("CONTRACT-05", "a base commit that is not a sha is rejected", schema_rejects_a_base_commit_that_is_not_a_sha),
    ("CONTRACT-06", "a correction without a reason is rejected", schema_rejects_a_correction_without_a_reason),
    ("CONTRACT-07", "a step without acceptance criteria is rejected", schema_rejects_a_step_without_acceptance),
    ("CONTRACT-08", "a legacy v1 source is readable but names no artifacts", a_legacy_source_is_readable_but_carries_no_artifacts),
)
