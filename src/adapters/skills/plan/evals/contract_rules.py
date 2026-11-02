"""Contract rules for the frozen PLANNING design and its rejection fixtures."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

from plan_result import load_planning, validate_result

from .harness import expect

SKILL_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = SKILL_ROOT / "references" / "fixtures"
PLANNING = load_planning()


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _source() -> dict:
    return _fixture("source-grill-v2.json")


def _expected_error(name: str, expected: str) -> Optional[str]:
    errors = validate_result(_fixture(name), PLANNING, source=_source())
    return expect(
        any(expected in error for error in errors),
        "expected {expected!r}; got {errors!r}".format(expected=expected, errors=errors),
    )


def valid_design_passes() -> Optional[str]:
    errors = validate_result(_fixture("plan-valid.json"), PLANNING, source=_source())
    return expect(not errors, "; ".join(errors))


def two_chosen_alternatives_are_rejected() -> Optional[str]:
    return _expected_error(
        "plan-two-chosen.json",
        "alternatives: exactly one alternative must be chosen (found 2)",
    )


def three_alternatives_are_rejected() -> Optional[str]:
    return _expected_error(
        "plan-three-alternatives.json",
        "alternatives: at most two alternatives are allowed",
    )


def an_alternative_without_a_tradeoff_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-alternative-no-tradeoff.json",
        "alternatives[0].tradeoff: string shorter than 1",
    )


def an_unknown_guideline_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-unknown-guideline.json",
        "decisions[0].guideline: unknown guideline unknown-kind",
    )


def a_task_layer_contradiction_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-layer-contradiction.json",
        "tasks[0].layer: application contradicts the aggregate decision, which belongs to layer domain",
    )


def an_update_without_files_read_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-update-without-files-read.json",
        "context.filesRead: must not be empty when a task updates an existing file",
    )


def a_create_file_with_a_body_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-create-with-body.json",
        "tasks[1].files[0].contract: create file must not carry a body",
    )


def error_catalog_drift_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-error-catalog-drift.json",
        "errorCatalog: differs from the source result without a corrections entry",
    )


def an_ambiguous_anchor_is_rejected() -> Optional[str]:
    plan = _fixture("plan-anchor-ambiguous.json")
    with tempfile.TemporaryDirectory(prefix="plan-anchor-") as directory:
        root = Path(directory)
        target = root / "internal" / "adapters" / "http" / "handler" / "products_http_handler.go"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "package http\n\n"
            "type Router struct {}\n\n"
            "func Register(mux any, handler any) {}\n\n"
            "func Register(mux any) {}\n",
            encoding="utf-8",
        )
        completed = subprocess.run(
            [
                sys.executable,
                str(SKILL_ROOT / "scripts" / "validate-plan.py"),
                str(FIXTURES / "plan-anchor-ambiguous.json"),
                plan["phaseId"],
                plan["workflowId"],
                "--source",
                str(FIXTURES / "source-grill-v2.json"),
                "--target",
                str(root),
            ],
            capture_output=True,
            text=True,
        )
    expected = "tasks[2].files[0].contract.ops[0].anchor: ambiguous (2 matches in internal/adapters/http/handler/products_http_handler.go)"
    return expect(
        completed.returncode == 2 and expected in completed.stdout,
        "expected exit 2 and {expected!r}; got exit {code}, stdout {stdout!r}, stderr {stderr!r}".format(
            expected=expected,
            code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        ),
    )


def an_unknown_role_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-unknown-role.json",
        "tasks[0].files[0].role: unknown role widget for kind aggregate",
    )


def a_role_path_mismatch_names_the_actual_role() -> Optional[str]:
    return _expected_error(
        "plan-role-path-mismatch.json",
        "tasks[2].files[0].path: role request path does not match; path matches role handler of kind http-endpoint",
    )


def an_unknown_team_kind_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-team-unknown-kind.json",
        "team[2].kinds[2]: unknown kind unicorn",
    )


def a_team_kind_from_another_layer_is_rejected() -> Optional[str]:
    return _expected_error(
        "plan-team-kind-wrong-layer.json",
        "team[0].kinds[1]: kind http-endpoint belongs to adapters, not domain",
    )


RULES = (
    ("CONTRACT-00", "the valid design passes the schema and all invariants", valid_design_passes),
    ("CONTRACT-01", "two chosen alternatives are rejected", two_chosen_alternatives_are_rejected),
    ("CONTRACT-02", "three alternatives are rejected", three_alternatives_are_rejected),
    ("CONTRACT-03", "an alternative without a tradeoff is rejected", an_alternative_without_a_tradeoff_is_rejected),
    ("CONTRACT-04", "an unknown guideline is rejected", an_unknown_guideline_is_rejected),
    ("CONTRACT-05", "a task layer that contradicts its component decision is rejected", a_task_layer_contradiction_is_rejected),
    ("CONTRACT-06", "an update without filesRead is rejected", an_update_without_files_read_is_rejected),
    ("CONTRACT-07", "a create file that carries a body is rejected", a_create_file_with_a_body_is_rejected),
    ("CONTRACT-08", "an uncorrected errorCatalog drift is rejected", error_catalog_drift_is_rejected),
    ("CONTRACT-09", "an anchor resolving more than once is rejected", an_ambiguous_anchor_is_rejected),
    ("CONTRACT-10", "an unknown file role is rejected with the role named", an_unknown_role_is_rejected),
    ("CONTRACT-11", "a role path mismatch names the role it matched", a_role_path_mismatch_names_the_actual_role),
    ("CONTRACT-12", "a team member naming an unknown kind is rejected", an_unknown_team_kind_is_rejected),
    ("CONTRACT-13", "a team member claiming a kind from another layer is rejected", a_team_kind_from_another_layer_is_rejected),
)
