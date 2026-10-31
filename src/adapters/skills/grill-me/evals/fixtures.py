"""Shared eval inputs: the configuration and the shipped fixtures.

Every rule reads its inputs from here, so a fixture change lands in one file instead of
being re-read inline by each rule.
"""

from __future__ import annotations

import json

from grill_rules import FIXTURES_PATH, load_config

WORKFLOW_ID = "a1b2c3d4-e5f6-4890-abcd-ef1234567890"
PHASE_ID = "b2c3d4e5-f6a7-4901-bcde-f12345678901"

CONFIG = load_config()


def read_fixture(name: str) -> dict:
    return json.loads((FIXTURES_PATH / name).read_text(encoding="utf-8"))


def valid_result() -> dict:
    return read_fixture("grill-result-v1-valid.json")


def invalid_skill_result() -> dict:
    return read_fixture("grill-result-v1-invalid-skill.json")


def wrong_state_result() -> dict:
    return read_fixture("grill-result-v1-wrong-state.json")


def answers_valid() -> dict:
    return read_fixture("answers-valid.json")


def answers_endpoint_only() -> dict:
    return read_fixture("answers-endpoint-only.json")


def answers_write_only() -> dict:
    return read_fixture("answers-write-only.json")


def answers_invalid_option() -> dict:
    return read_fixture("answers-invalid-option.json")


def answers_valid_without_errors() -> dict:
    answers = read_fixture("answers-valid.json")
    answers.pop("endpoint_errors", None)
    return answers
