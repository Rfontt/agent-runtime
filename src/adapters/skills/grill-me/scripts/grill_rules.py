"""Deterministic grill rules: triggers, gate, question selection, answer validation and team derivation.

Every script of this skill (and the eval) reads its rules from here, so the behaviour
lives in one place and `references/grill.json` stays the single source of truth.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

SKILL_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = SKILL_ROOT / "references" / "grill.json"
SCHEMA_PATH = SKILL_ROOT / "references" / "grill-result-v1.schema.json"
FIXTURES_PATH = SKILL_ROOT / "references" / "fixtures"

LAYERS = ("domain", "application", "adapters")
STRUCTURED = "structured"
FREE_TEXT = "free_text"
READABLE_STATE = "AWAITING_APPROVAL"


class GrillRuleError(Exception):
    """Raised when an input violates a grill rule."""


def load_config(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or CONFIG_PATH).read_text(encoding="utf-8"))


def trigger_terms(config: dict) -> List[str]:
    return [trigger["term"] for trigger in config["triggers"]]


def all_questions(config: dict) -> List[dict]:
    questions = list(config["common_questions"])
    for trigger in config["triggers"]:
        questions.extend(trigger["questions"])
    return _dedupe_questions(questions)


def question_index(config: dict) -> Dict[str, dict]:
    return {question["id"]: question for question in all_questions(config)}


def questions_for_triggers(triggers: Sequence[str], config: dict) -> List[dict]:
    known = set(trigger_terms(config))
    unknown = [term for term in triggers if term not in known]
    if unknown:
        raise GrillRuleError(
            "unknown trigger(s): {unknown}; known triggers: {known}".format(
                unknown=", ".join(sorted(unknown)),
                known=", ".join(trigger_terms(config)),
            )
        )

    selected = set(triggers)
    questions = list(config["common_questions"])
    for trigger in config["triggers"]:
        if trigger["term"] in selected:
            questions.extend(trigger["questions"])
    return _dedupe_questions(questions)


def _dedupe_questions(questions: Sequence[dict]) -> List[dict]:
    seen = set()
    deduped = []
    for question in questions:
        if question["id"] in seen:
            continue
        seen.add(question["id"])
        deduped.append(question)
    return deduped


def keyword_pattern(keyword: str) -> "re.Pattern[str]":
    escaped = re.escape(keyword.lower())
    escaped = escaped.replace("\\ ", "\\s+").replace("\\-", "[- ]?")
    return re.compile(r"(?<![a-z0-9])" + escaped + r"(s|es)?(?![a-z0-9])")


def detect_triggers(prompt: str, config: dict) -> List[str]:
    lowered = prompt.lower()
    detected = []
    for trigger in config["triggers"]:
        if any(keyword_pattern(keyword).search(lowered) for keyword in trigger["keywords"]):
            detected.append(trigger["term"])
    return detected


def trivial_reason(prompt: str, config: dict) -> Optional[str]:
    lowered = prompt.lower()
    for keyword in config["gate"]["skip_keywords"]:
        if keyword_pattern(keyword).search(lowered):
            return keyword
    return None


def gate(prompt: str, config: dict) -> dict:
    skipped_by = trivial_reason(prompt, config)
    if skipped_by is not None:
        return {
            "triggers": [],
            "grill": False,
            "reason": "trivial",
            "skippedBy": skipped_by,
        }

    triggers = detect_triggers(prompt, config)
    return {
        "triggers": triggers,
        "grill": bool(triggers),
        "reason": "triggers" if triggers else "no_triggers",
        "skippedBy": None,
    }


def trigger_layers(triggers: Sequence[str], config: dict) -> List[str]:
    layers = []
    provided = set(triggers)
    for trigger in config["triggers"]:
        if trigger["term"] not in provided:
            continue
        for layer in trigger["layers"]:
            if layer not in layers:
                layers.append(layer)
    return layers


def validate_error_catalog(entries) -> List[str]:
    if not isinstance(entries, list):
        return ["endpoint errors must be a list of {error, status, message}"]
    if not entries:
        return ["endpoint errors must not be empty when an endpoint is in scope"]

    errors = []
    seen = set()
    for position, entry in enumerate(entries):
        label = "endpoint errors[{position}]".format(position=position)
        if not isinstance(entry, dict):
            errors.append("{label} must be an object".format(label=label))
            continue
        extra = sorted(set(entry) - {"error", "status", "message"})
        missing = sorted({"error", "status", "message"} - set(entry))
        if extra:
            errors.append("{label} has unknown fields: {extra}".format(label=label, extra=", ".join(extra)))
        if missing:
            errors.append("{label} is missing fields: {missing}".format(label=label, missing=", ".join(missing)))
        code = entry.get("error")
        if not isinstance(code, str) or not code.strip():
            errors.append("{label}.error must be a non-empty string".format(label=label))
        elif code in seen:
            errors.append("{label}.error duplicates {code}".format(label=label, code=code))
        else:
            seen.add(code)
        status = entry.get("status")
        if not isinstance(status, int) or isinstance(status, bool) or not 400 <= status <= 599:
            errors.append("{label}.status must be an integer between 400 and 599".format(label=label))
        message = entry.get("message")
        if not isinstance(message, str) or not message.strip():
            errors.append("{label}.message must be a non-empty string".format(label=label))
    return errors


def validate_answer(question: dict, answer) -> List[str]:
    options = question["options"]
    label = question["id"]

    if options == [STRUCTURED]:
        return [label + ": " + error for error in validate_error_catalog(answer)]

    if options == [FREE_TEXT]:
        if not isinstance(answer, str) or not answer.strip():
            return [label + ": answer must be a non-empty string"]
        return []

    if isinstance(answer, list):
        if not answer:
            return [label + ": answer list must not be empty"]
        unknown = [value for value in answer if value not in options]
        if unknown:
            return [
                "{label}: {unknown} not in {options}".format(
                    label=label,
                    unknown=", ".join(str(value) for value in unknown),
                    options=", ".join(options),
                )
            ]
        return []

    if answer not in options:
        return [
            "{label}: {answer} not in {options}".format(
                label=label,
                answer=str(answer),
                options=", ".join(options),
            )
        ]
    return []


def validate_answers(answers: dict, config: dict) -> List[str]:
    if not isinstance(answers, dict):
        return ["answers must be an object keyed by question_id"]

    index = question_index(config)
    errors = []
    for question_id, answer in answers.items():
        question = index.get(question_id)
        if question is None:
            errors.append(
                "unknown question_id: {question_id}; known: {known}".format(
                    question_id=question_id,
                    known=", ".join(sorted(index)),
                )
            )
            continue
        errors.extend(validate_answer(question, answer))
    return errors


def has_endpoint_context(answers: dict, triggers: Sequence[str]) -> bool:
    if "endpoint" in triggers or "downstream" in triggers:
        return True
    if answers.get("command_side") == "with_endpoint":
        return True
    if answers.get("downstream_kind") == "rest":
        return True
    return "endpoint_errors" in answers


def validate_cross_field(answers: dict, triggers: Sequence[str], config: dict) -> List[str]:
    errors = []
    in_scope = has_endpoint_context(answers, triggers)
    provided = "endpoint_errors" in answers

    if in_scope and not provided:
        errors.append(
            "endpoint context requires the endpoint_errors answer ({errors: [{error, status, message}]})"
        )
    if provided and not in_scope:
        errors.append(
            "endpoint_errors was answered but no endpoint is in scope (endpoint/downstream trigger or command_side=with_endpoint)"
        )
    return errors


def build_answers_list(answers: dict, config: dict) -> List[dict]:
    collected = []
    for question in all_questions(config):
        if question["id"] not in answers:
            continue
        collected.append(
            {
                "question_id": question["id"],
                "question": question["question"],
                "answer": answers[question["id"]],
            }
        )
    return collected


def build_team(answers: dict, triggers: Sequence[str], config: dict) -> Tuple[List[dict], bool]:
    implied = trigger_layers(triggers, config)
    selected = []
    for layer in LAYERS:
        if layer not in config["layer_skills"]:
            continue
        answered = answers.get("touches_" + layer)
        if answered == "yes":
            selected.append(layer)
        elif answered == "no":
            continue
        elif layer in implied:
            selected.append(layer)

    fallback = not selected
    if fallback:
        selected = [layer for layer in LAYERS if layer in config["layer_skills"]]

    team = []
    for layer in selected:
        skill = config["layer_skills"][layer]
        team.append(
            {
                "agent": layer,
                "layer": layer,
                "skills": list(skill["skills"]),
                "waits_for": [dependency for dependency in skill["waits_for"] if dependency in selected],
            }
        )
    return team, fallback


def result_is_readable(state: str, result) -> bool:
    return state == READABLE_STATE and result is not None
