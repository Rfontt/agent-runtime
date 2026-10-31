"""Plan rules: every rejection the validator must produce, run against the real script.

Each rule builds the fixture Go module in a throwaway directory, writes the plan there
and runs validate-plan.py with --source, so the check under test is the one the skill
runs and not a copy of it. The family module name is deliberately the same as the rules
module in scripts: the absolute import resolves to scripts/plan_rules.py.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from plan_rules import coordinates, load_config
from plan_result import load_schema, validate_result

from .fixtures import (
    fixture_module,
    plan_corrected_drift,
    plan_error_catalog_drift,
    plan_existing_new_file,
    plan_unknown_artifact,
    plan_valid,
    rebind,
    run_validate,
    source_v2,
)
from .harness import expect

CONFIG = load_config()
SCHEMA = load_schema()


def _validate(plan: dict):
    with tempfile.TemporaryDirectory(prefix="plan-rules-") as directory:
        return run_validate(plan, Path(directory), source_v2())


def an_ambiguous_anchor_fails() -> Optional[str]:
    with fixture_module(duplicate_scope=True) as module:
        completed = _validate(rebind(plan_valid(), module))
    return expect(
        completed.returncode == 2 and "ambiguous" in completed.stderr,
        "an apparently valid plan with a duplicated scope string was accepted: {code} {stderr}".format(
            code=completed.returncode, stderr=completed.stderr.strip()
        ),
    )


def an_artifact_outside_the_source_fails() -> Optional[str]:
    with fixture_module() as module:
        completed = _validate(rebind(plan_unknown_artifact(), module))
    return expect(
        completed.returncode == 2 and "is not in the source artifacts" in completed.stderr,
        "a step naming an artifact the source does not carry was accepted: {stderr}".format(
            stderr=completed.stderr.strip()
        ),
    )


def a_new_file_that_already_exists_fails() -> Optional[str]:
    with fixture_module() as module:
        completed = _validate(rebind(plan_existing_new_file(), module))
    return expect(
        completed.returncode == 2 and "already exists" in completed.stderr,
        "a new_file whose path exists was accepted: {stderr}".format(stderr=completed.stderr.strip()),
    )


def an_uncorrected_catalog_drift_fails() -> Optional[str]:
    with fixture_module() as module:
        completed = _validate(rebind(plan_error_catalog_drift(), module))
    return expect(
        completed.returncode == 2 and "without a corrections entry" in completed.stderr,
        "an errorCatalog that differs from the source was accepted without a correction: {stderr}".format(
            stderr=completed.stderr.strip()
        ),
    )


def a_corrected_catalog_drift_passes() -> Optional[str]:
    with fixture_module() as module:
        completed = _validate(rebind(plan_corrected_drift(), module))
    return expect(
        completed.returncode == 0,
        "a plan that lists its drift in corrections was rejected: {stderr}".format(
            stderr=completed.stderr.strip()
        ),
    )


def the_valid_plan_passes_the_validator() -> Optional[str]:
    with fixture_module() as module:
        completed = _validate(rebind(plan_valid(), module))
    return expect(
        completed.returncode == 0 and "unique" in completed.stdout,
        "the valid fixture plan did not validate: {stdout} {stderr}".format(
            stdout=completed.stdout.strip(), stderr=completed.stderr.strip()
        ),
    )


def the_scaffold_maps_every_artifact_to_a_resolved_path() -> Optional[str]:
    expected = {
        "Product": ["internal/domain/product/product.go", "internal/domain/product/product_test.go"],
        "ProductRepository": [
            "internal/domain/product/repository.go",
            "internal/domain/product/repository_test.go",
        ],
        "CreateProduct": [
            "internal/application/product/command/create_product_handler.go",
            "internal/application/product/command/create_product_handler_test.go",
        ],
        "CreateProductEndpoint": [
            "internal/adapters/http/product_handler.go",
            "internal/adapters/http/product_handler_test.go",
            "internal/adapters/http/router.go",
        ],
        "Container": ["internal/infra/container.go"],
    }
    with fixture_module() as module:
        for artifact in source_v2()["artifacts"]:
            found = [entry["path"] for entry in coordinates(CONFIG, artifact)]
            if found != expected[artifact["name"]]:
                return "artifact {name} resolved to {found}".format(name=artifact["name"], found=found)
            for candidate in coordinates(CONFIG, artifact):
                present = (module / candidate["path"]).exists()
                if candidate["path"] == "internal/domain/product/repository.go" and not present:
                    return "the fixture module lost its repository port"
    return None


def the_valid_fixture_is_still_schema_valid_after_rebinding() -> Optional[str]:
    with fixture_module() as module:
        plan = rebind(plan_valid(), module)
    errors = validate_result(plan, SCHEMA)
    return expect(not errors, "; ".join(errors))


RULES = (
    ("PLAN-01", "an ambiguous anchor fails validate-plan", an_ambiguous_anchor_fails),
    ("PLAN-02", "a step naming an artifact absent from the source fails", an_artifact_outside_the_source_fails),
    ("PLAN-03", "a new_file whose path already exists fails", a_new_file_that_already_exists_fails),
    ("PLAN-04", "errorCatalog drifting from the source without a correction fails", an_uncorrected_catalog_drift_fails),
    ("PLAN-05", "a catalog drift listed in corrections passes", a_corrected_catalog_drift_passes),
    ("PLAN-06", "the valid fixture plan passes validate-plan", the_valid_plan_passes_the_validator),
    ("PLAN-07", "the scaffold maps every artifact to its resolved paths", the_scaffold_maps_every_artifact_to_a_resolved_path),
    ("PLAN-08", "a rebound plan is still schema valid", the_valid_fixture_is_still_schema_valid_after_rebinding),
)
