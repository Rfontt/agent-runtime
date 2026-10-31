"""Validation of the grill result against references/grill-result-v2.schema.json.

Single implementation used by set-phase-result.py (fails before persisting) and by
eval.py (fails the contract rules). Supports the draft-07 subset the schema uses:
type, const, enum, required, additionalProperties, properties, items, minItems,
maxItems, minimum, maximum, pattern, minLength, format (uuid, date-time).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Optional, Sequence
from uuid import UUID

from grill_rules import SCHEMA_PATH

DATE_TIME = re.compile(
    r"^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$"
)

TYPE_CHECKS = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    "boolean": lambda value: isinstance(value, bool),
}


def load_schema(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or SCHEMA_PATH).read_text(encoding="utf-8"))


def validate_result(result, schema: Optional[dict] = None, skip_paths: Sequence[str] = ()) -> List[str]:
    return validate(result, schema or load_schema(), "root", set(skip_paths))


def validate(instance, schema: dict, path: str, skip_paths: Optional[set] = None) -> List[str]:
    skipped = skip_paths or set()
    errors: List[str] = []

    if "const" in schema and instance != schema["const"]:
        return [_fail(path, "expected {expected}, got {actual}".format(
            expected=json.dumps(schema["const"]), actual=json.dumps(instance, default=str)))]

    if "enum" in schema and instance not in schema["enum"]:
        return [_fail(path, "{actual} not in {allowed}".format(
            actual=json.dumps(instance, default=str), allowed=json.dumps(schema["enum"])))]

    declared = schema.get("type")
    if declared is not None:
        types = declared if isinstance(declared, list) else [declared]
        if not any(TYPE_CHECKS[name](instance) for name in types):
            return [_fail(path, "expected {expected} type, got {actual}".format(
                expected="/".join(types), actual=type(instance).__name__))]

    if isinstance(instance, dict):
        errors.extend(_validate_object(instance, schema, path, skipped))
    elif isinstance(instance, list):
        errors.extend(_validate_array(instance, schema, path, skipped))
    elif isinstance(instance, str):
        errors.extend(_validate_string(instance, schema, path))
    elif isinstance(instance, (int, float)) and not isinstance(instance, bool):
        errors.extend(_validate_number(instance, schema, path))

    return errors


def _validate_object(instance: dict, schema: dict, path: str, skip_paths: Optional[set] = None) -> List[str]:
    errors: List[str] = []
    skipped = skip_paths or set()

    for field in schema.get("required", []):
        if field not in instance:
            errors.append(_fail(path, "missing required field " + field))

    properties = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        for field in instance:
            if field not in properties:
                errors.append(_fail(path, "unknown field " + field))

    for field, field_schema in properties.items():
        if field in instance and path + "." + field not in skipped:
            errors.extend(validate(instance[field], field_schema, path + "." + field, skipped))

    return errors


def _validate_array(instance: list, schema: dict, path: str, skip_paths: Optional[set] = None) -> List[str]:
    errors: List[str] = []
    skipped = skip_paths or set()

    minimum = schema.get("minItems")
    if minimum is not None and len(instance) < minimum:
        errors.append(_fail(path, "array has {size} items, min {minimum}".format(
            size=len(instance), minimum=minimum)))

    maximum = schema.get("maxItems")
    if maximum is not None and len(instance) > maximum:
        errors.append(_fail(path, "array has {size} items, max {maximum}".format(
            size=len(instance), maximum=maximum)))

    item_schema = schema.get("items")
    if item_schema is not None:
        for position, item in enumerate(instance):
            errors.extend(validate(item, item_schema, "{path}[{position}]".format(
                path=path, position=position), skipped))

    if schema.get("uniqueItems"):
        seen = {}
        for position, item in enumerate(instance):
            key = json.dumps(item, sort_keys=True, default=str)
            if key in seen:
                errors.append(_fail(path, "items {first} and {second} are identical".format(
                    first=seen[key], second=position)))
            else:
                seen[key] = position

    return errors


def _validate_string(instance: str, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    min_length = schema.get("minLength")
    if min_length is not None and len(instance) < min_length:
        errors.append(_fail(path, "string shorter than {min_length}".format(min_length=min_length)))

    pattern = schema.get("pattern")
    if pattern is not None and re.search(pattern, instance) is None:
        errors.append(_fail(path, "does not match pattern " + pattern))

    if schema.get("format") == "uuid":
        try:
            UUID(instance)
        except ValueError:
            errors.append(_fail(path, "invalid uuid: " + instance))

    if schema.get("format") == "date-time" and DATE_TIME.match(instance) is None:
        errors.append(_fail(path, "invalid date-time: " + instance))

    return errors


def _validate_number(instance, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    minimum = schema.get("minimum")
    if minimum is not None and instance < minimum:
        errors.append(_fail(path, "{actual} < minimum {minimum}".format(
            actual=instance, minimum=minimum)))

    maximum = schema.get("maximum")
    if maximum is not None and instance > maximum:
        errors.append(_fail(path, "{actual} > maximum {maximum}".format(
            actual=instance, maximum=maximum)))

    return errors


def _fail(path: str, message: str) -> str:
    return "{path}: {message}".format(path=path, message=message)
