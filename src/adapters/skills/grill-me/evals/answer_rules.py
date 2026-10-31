"""Answer rules: answer validation and the cross-field endpoint requirement."""

from __future__ import annotations

from typing import Optional

from grill_rules import validate_answers, validate_cross_field

from .fixtures import (
    CONFIG,
    answers_invalid_option,
    answers_valid_without_errors,
    answers_write_only,
)
from .harness import expect


def rejects_an_option_outside_the_declared_options() -> Optional[str]:
    return expect(
        any("command_side" in error for error in validate_answers(answers_invalid_option(), CONFIG)),
        "invalid option was accepted",
    )


def rejects_an_unknown_question_id() -> Optional[str]:
    return expect(
        any("unknown question_id" in error for error in validate_answers({"mystery": "yes"}, CONFIG)),
        "unknown question_id was accepted",
    )


def rejects_a_free_text_endpoint_errors_answer() -> Optional[str]:
    return expect(
        any("endpoint errors" in error for error in validate_answers({"endpoint_errors": "404 not found"}, CONFIG)),
        "a free-text endpoint_errors answer was accepted",
    )


def requires_endpoint_errors_when_an_endpoint_is_in_scope() -> Optional[str]:
    errors = validate_cross_field(answers_valid_without_errors(), ["endpoint"], CONFIG)
    return expect(
        any("endpoint_errors" in error for error in errors),
        "missing endpoint_errors was accepted for an endpoint",
    )


def write_only_command_needs_no_error_catalog() -> Optional[str]:
    errors = validate_answers(answers_write_only(), CONFIG) + validate_cross_field(
        answers_write_only(), ["command"], CONFIG
    )
    return expect(not errors, "; ".join(errors))


RULES = (
    ("ANSWER-01", "an answer outside the declared options is rejected", rejects_an_option_outside_the_declared_options),
    ("ANSWER-02", "an unknown question_id is rejected", rejects_an_unknown_question_id),
    ("ANSWER-03", "endpoint_errors must be a list of {error, status, message}", rejects_a_free_text_endpoint_errors_answer),
    ("CROSS-01", "an endpoint in scope requires the endpoint_errors answer", requires_endpoint_errors_when_an_endpoint_is_in_scope),
    ("CROSS-02", "a write-only command needs no error catalog", write_only_command_needs_no_error_catalog),
)
