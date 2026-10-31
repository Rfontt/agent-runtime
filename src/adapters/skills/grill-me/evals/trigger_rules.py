"""Trigger rules: keyword matching and the gate that skips trivial prompts."""

from __future__ import annotations

from typing import Optional

from grill_rules import detect_triggers, gate

from .fixtures import CONFIG
from .harness import expect

REVIEW_PAGE_PROMPT = "review the support page, latest changes"
HTTP_ENDPOINT_PROMPT = "add an HTTP endpoint to list products"


def ignores_substrings_inside_other_words() -> Optional[str]:
    detected = detect_triggers(REVIEW_PAGE_PROMPT, CONFIG)
    return expect(detected == [], "false triggers: " + ", ".join(detected))


def triggers_endpoint_without_implying_downstream() -> Optional[str]:
    detected = detect_triggers(HTTP_ENDPOINT_PROMPT, CONFIG)
    return expect(detected == ["endpoint"], "got: " + ", ".join(detected))


def skips_a_prompt_that_declares_a_trivial_change() -> Optional[str]:
    return expect(
        gate("fix a typo in the readme", CONFIG)["grill"] is False,
        "the gate ran the grill for a trivial change",
    )


RULES = (
    ("TRIGGER-01", "substrings inside other words do not trigger the grill", ignores_substrings_inside_other_words),
    ("TRIGGER-02", "an HTTP endpoint triggers endpoint without implying downstream", triggers_endpoint_without_implying_downstream),
    ("TRIGGER-03", "a prompt that declares a trivial change is skipped by the gate", skips_a_prompt_that_declares_a_trivial_change),
)
