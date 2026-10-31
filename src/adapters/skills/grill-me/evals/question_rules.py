"""Question rules: selection order, deduplication and unknown triggers."""

from __future__ import annotations

from typing import Optional

from grill_rules import GrillRuleError, questions_for_triggers

from .fixtures import CONFIG
from .harness import expect, raises


def never_repeats_a_question_across_overlapping_triggers() -> Optional[str]:
    questions = questions_for_triggers(["command", "endpoint", "downstream"], CONFIG)
    ids = [question["id"] for question in questions]
    duplicated = sorted({question_id for question_id in ids if ids.count(question_id) > 1})
    return expect(not duplicated, "duplicated questions: " + ", ".join(duplicated))


def rejects_an_unknown_trigger() -> Optional[str]:
    return expect(
        raises(GrillRuleError, lambda: questions_for_triggers(["comand"], CONFIG)),
        "unknown trigger was accepted",
    )


RULES = (
    ("QUESTION-01", "overlapping triggers never repeat a question", never_repeats_a_question_across_overlapping_triggers),
    ("QUESTION-02", "an unknown trigger is rejected instead of silently ignored", rejects_an_unknown_trigger),
)
