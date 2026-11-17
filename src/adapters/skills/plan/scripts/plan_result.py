"""Validation of a PLANNING result against the frozen v2 schema and its invariants.

The schema check supports the draft-07 subset used by plan-result-v2.schema.json:
type, const, enum, required, properties, additionalProperties, items, minItems,
maxItems, minLength, pattern, minimum, maximum, format and local $ref lookups.

``validate_result(result, planning, target_root=None, source=None)`` validates the
schema first, then the eight cross-field invariants. ``target_root`` enables anchor
resolution and supplies the root for affected-path containment. ``source`` enables
source fidelity for team, errorCatalog and isolation; it is skipped when omitted.
The function always returns ``['path: message', ...]``.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

REFERENCES_DIR = Path(__file__).resolve().parent.parent / "references"
SCHEMA_PATH = REFERENCES_DIR / "plan-result-v2.schema.json"
PLANNING_PATH = REFERENCES_DIR / "planning.json"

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
    "null": lambda value: value is None,
}

GOVERNED_SOURCE_FIELDS = ("team", "errorCatalog", "isolation")


def load_schema(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or SCHEMA_PATH).read_text(encoding="utf-8"))


def load_planning(path: Optional[Path] = None) -> dict:
    return json.loads(Path(path or PLANNING_PATH).read_text(encoding="utf-8"))


def validate_result(
    result: dict,
    planning: dict,
    target_root: Optional[str] = None,
    source: Optional[dict] = None,
) -> List[str]:
    """Schema first, then the cross-field invariants. Returns ['path: message', ...].

    ``target_root`` is the governed project root used for affected-path containment
    and for resolving every update op's anchor and scope. ``source`` is the approved
    GRILLING result used for team, errorCatalog and isolation fidelity; when it is
    ``None`` that invariant is skipped.
    """

    errors = schema_errors(result)
    errors.extend(invariant_errors(result, planning, target_root=target_root, source=source))
    return errors


def schema_errors(result: Any, schema: Optional[dict] = None) -> List[str]:
    contract = schema if schema is not None else load_schema()
    return validate(result, contract, "", contract)


def invariant_errors(
    result: Any,
    planning: dict,
    target_root: Optional[str] = None,
    source: Optional[dict] = None,
) -> List[str]:
    if not isinstance(result, dict):
        return []

    effective_root = target_root if target_root is not None else _target_root(result)
    errors: List[str] = []
    errors.extend(alternative_errors(result))
    errors.extend(affected_path_errors(result, effective_root))
    errors.extend(guideline_errors(result, planning))
    errors.extend(role_errors(result, planning))
    errors.extend(layer_errors(result, planning))
    errors.extend(team_kind_errors(result, planning))
    errors.extend(file_contract_errors(result))
    errors.extend(source_errors(result, source))
    errors.extend(files_read_errors(result))
    if target_root is not None:
        errors.extend(anchor_errors(result, target_root))
    return errors


def validate(instance: Any, schema: dict, path: str, root_schema: dict) -> List[str]:
    if not isinstance(schema, dict):
        return []

    reference = schema.get("$ref")
    if isinstance(reference, str):
        resolved, reference_error = _resolve_reference(reference, root_schema)
        if reference_error is not None:
            return [_fail(path, reference_error)]
        return validate(instance, resolved, path, root_schema)

    errors: List[str] = []

    if "const" in schema and not _same_json(instance, schema["const"]):
        return [_fail(path, "expected {expected}, got {actual}".format(
            expected=_render(schema["const"]), actual=_render(instance)
        ))]

    if "enum" in schema and not any(_same_json(instance, allowed) for allowed in schema["enum"]):
        return [_fail(path, "{actual} not in {allowed}".format(
            actual=_render(instance), allowed=_render(schema["enum"])
        ))]

    declared = schema.get("type")
    if declared is not None:
        types = declared if isinstance(declared, list) else [declared]
        if not any(TYPE_CHECKS[name](instance) for name in types):
            return [_fail(path, "expected {expected} type, got {actual}".format(
                expected="/".join(types), actual=type(instance).__name__
            ))]

    if isinstance(instance, dict):
        errors.extend(_validate_object(instance, schema, path, root_schema))
    elif isinstance(instance, list):
        errors.extend(_validate_array(instance, schema, path, root_schema))
    elif isinstance(instance, str):
        errors.extend(_validate_string(instance, schema, path))
    elif isinstance(instance, (int, float)) and not isinstance(instance, bool):
        errors.extend(_validate_number(instance, schema, path))

    return errors


def alternative_errors(result: dict) -> List[str]:
    alternatives = result.get("alternatives")
    if not isinstance(alternatives, list):
        return []

    errors: List[str] = []
    if len(alternatives) > 2:
        errors.append(_fail("alternatives", "at most two alternatives are allowed"))

    chosen = [
        position
        for position, alternative in enumerate(alternatives)
        if isinstance(alternative, dict) and alternative.get("chosen") is True
    ]
    if len(chosen) != 1:
        errors.append(_fail(
            "alternatives",
            "exactly one alternative must be chosen (found {count})".format(count=len(chosen)),
        ))
    return errors


def affected_path_errors(result: dict, target_root: Optional[str]) -> List[str]:
    affected = result.get("affected")
    if not isinstance(affected, list):
        return []

    created = _created_paths(result)
    root = _normalise_root(target_root)
    errors: List[str] = []
    for position, entry in enumerate(affected):
        if not isinstance(entry, dict):
            continue
        path = entry.get("path")
        if not isinstance(path, str) or not path:
            continue

        relative = _relative_to_root(root, path) if root is not None else _normalise(path)
        if relative is not None and relative in created:
            continue
        if root is not None and _is_under_root(root, path):
            continue
        errors.append(_fail(
            "affected[{position}].path".format(position=position),
            "is outside target root and is not created by a task",
        ))
    return errors


def guideline_errors(result: dict, planning: dict) -> List[str]:
    kinds = _planning_kinds(planning)
    kind_names = {kind for kind, _entry in kinds.items()}
    guideline_kinds = {
        entry.get("guideline"): kind
        for kind, entry in kinds.items()
        if isinstance(entry.get("guideline"), str)
    }

    errors: List[str] = []
    tasks = result.get("tasks")
    if isinstance(tasks, list):
        for task_position, task in enumerate(tasks):
            if not isinstance(task, dict) or not isinstance(task.get("files"), list):
                continue
            for file_position, task_file in enumerate(task["files"]):
                if not isinstance(task_file, dict):
                    continue
                kind = task_file.get("kind")
                if isinstance(kind, str) and kind not in kind_names:
                    errors.append(_fail(
                        "tasks[{task}].files[{file}].kind".format(
                            task=task_position, file=file_position
                        ),
                        "unknown kind " + kind,
                    ))

    decisions = result.get("decisions")
    if isinstance(decisions, list):
        for position, decision in enumerate(decisions):
            if not isinstance(decision, dict):
                continue
            guideline = decision.get("guideline")
            if isinstance(guideline, str) and not _resolve_guideline(
                guideline, kind_names, guideline_kinds
            ):
                errors.append(_fail(
                    "decisions[{position}].guideline".format(position=position),
                    "unknown guideline " + guideline,
                ))
    return errors


def role_errors(result: dict, planning: dict) -> List[str]:
    kinds = _planning_kinds(planning)
    tasks = result.get("tasks")
    if not isinstance(tasks, list):
        return []

    errors: List[str] = []
    for task_position, task in enumerate(tasks):
        if not isinstance(task, dict) or not isinstance(task.get("files"), list):
            continue
        for file_position, task_file in enumerate(task["files"]):
            if not isinstance(task_file, dict):
                continue
            kind = task_file.get("kind")
            entry = kinds.get(kind) if isinstance(kind, str) else None
            if not isinstance(entry, dict):
                continue

            role = task_file.get("role")
            path = task_file.get("path")
            if not isinstance(role, str) or not isinstance(path, str):
                continue

            family = entry.get("files")
            roles = [
                candidate
                for candidate in family
                if isinstance(candidate, dict) and isinstance(candidate.get("role"), str)
            ] if isinstance(family, list) else []
            intended = next((candidate for candidate in roles if candidate.get("role") == role), None)
            if intended is None:
                errors.append(_fail(
                    "tasks[{task}].files[{file}].role".format(
                        task=task_position, file=file_position
                    ),
                    "unknown role {role} for kind {kind}".format(role=role, kind=kind),
                ))
                continue

            pattern = intended.get("path")
            if not isinstance(pattern, str) or not pattern:
                continue
            normalised = _normalise_for_match(path)
            if not re.match(r"^[a-z0-9][a-z0-9_]*(\.[a-z0-9]+)?$", posixpath.basename(path)):
                errors.append(_fail(
                    "tasks[{task}].files[{file}].path".format(task=task_position, file=file_position),
                    "filename is not portable: {path} (no hyphens, no spaces)".format(path=path),
                ))
                continue
            if _matches_role_path(pattern, normalised):
                continue

            matches = [
                candidate.get("role")
                for candidate in roles
                if isinstance(candidate.get("path"), str)
                and _matches_role_path(candidate["path"], normalised)
            ]
            error_path = "tasks[{task}].files[{file}].path".format(
                task=task_position, file=file_position
            )
            if matches:
                errors.append(_fail(
                    error_path,
                    "role {role} path does not match; path matches role {actual} of kind {kind}".format(
                        role=role, actual=matches[0], kind=kind
                    ),
                ))
            else:
                errors.append(_fail(
                    error_path,
                    "does not match role {role} of kind {kind}".format(role=role, kind=kind),
                ))
    return errors


def layer_errors(result: dict, planning: dict) -> List[str]:
    kinds = _planning_kinds(planning)
    layers = planning.get("layers")
    allowed_layers = set(layers) if isinstance(layers, list) else set()
    tasks = result.get("tasks")
    if not isinstance(tasks, list):
        return []

    errors: List[str] = []
    for task_position, task in enumerate(tasks):
        if not isinstance(task, dict):
            continue
        task_layer = task.get("layer")
        if isinstance(task_layer, str) and allowed_layers and task_layer not in allowed_layers:
            errors.append(_fail(
                "tasks[{position}].layer".format(position=task_position),
                "unknown layer " + task_layer,
            ))
        if not isinstance(task.get("files"), list):
            continue
        for file_position, task_file in enumerate(task["files"]):
            if not isinstance(task_file, dict):
                continue
            kind = task_file.get("kind")
            entry = kinds.get(kind) if isinstance(kind, str) else None
            expected_layer = entry.get("layer") if isinstance(entry, dict) else None
            if isinstance(task_layer, str) and isinstance(expected_layer, str) and task_layer != expected_layer:
                errors.append(_fail(
                    "tasks[{task}].layer".format(task=task_position),
                    "{actual} contradicts the {kind} decision, which belongs to layer {expected}".format(
                        actual=task_layer, kind=kind, expected=expected_layer
                    ),
                ))
    return errors


def file_contract_errors(result: dict) -> List[str]:
    tasks = result.get("tasks")
    if not isinstance(tasks, list):
        return []

    errors: List[str] = []
    for task_position, task in enumerate(tasks):
        if not isinstance(task, dict) or not isinstance(task.get("files"), list):
            continue
        for file_position, task_file in enumerate(task["files"]):
            if not isinstance(task_file, dict):
                continue
            contract = task_file.get("contract")
            path = "tasks[{task}].files[{file}].contract".format(
                task=task_position, file=file_position
            )
            action = task_file.get("action")
            if action == "update":
                ops = contract.get("ops") if isinstance(contract, dict) else None
                if not isinstance(ops, list) or not ops:
                    errors.append(_fail(path, "update file requires at least one op"))
            elif action == "create":
                if not isinstance(contract, dict) or not contract:
                    errors.append(_fail(path, "create file must carry a contract"))
                elif _contains_body(contract):
                    errors.append(_fail(path, "create file must not carry a body"))
    return errors


def source_errors(result: dict, source: Optional[dict]) -> List[str]:
    if not isinstance(source, dict):
        return []

    errors: List[str] = []
    if isinstance(source.get("workflowId"), str) and result.get("workflowId") != source.get("workflowId"):
        errors.append(_fail(
            "workflowId",
            "design says {actual}, source result belongs to {expected}".format(
                actual=result.get("workflowId"), expected=source.get("workflowId")
            ),
        ))
    if isinstance(source.get("phaseId"), str) and result.get("sourcePhaseId") != source.get("phaseId"):
        errors.append(_fail(
            "sourcePhaseId",
            "design says {actual}, source result belongs to {expected}".format(
                actual=result.get("sourcePhaseId"), expected=source.get("phaseId")
            ),
        ))

    corrected = set()
    corrections = result.get("corrections")
    if isinstance(corrections, list):
        for correction in corrections:
            if isinstance(correction, dict) and isinstance(correction.get("field"), str):
                corrected.add(correction["field"])

    for field in GOVERNED_SOURCE_FIELDS:
        if field in corrected or field not in source:
            continue
        if not _same_json(result.get(field), source.get(field)):
            errors.append(_fail(
                field,
                "differs from the source result without a corrections entry",
            ))
    return errors


def files_read_errors(result: dict) -> List[str]:
    if not _has_update(result):
        return []
    context = result.get("context")
    files_read = context.get("filesRead") if isinstance(context, dict) else None
    if isinstance(files_read, list) and files_read:
        return []
    return [_fail(
        "context.filesRead",
        "must not be empty when a task updates an existing file",
    )]


def team_kind_errors(result: dict, planning: dict) -> List[str]:
    kinds = _planning_kinds(planning)
    team = result.get("team")
    if not isinstance(team, list):
        return []

    errors: List[str] = []
    for position, member in enumerate(team):
        if not isinstance(member, dict):
            continue
        layer = member.get("layer")
        declared = member.get("kinds")
        if not isinstance(declared, list):
            continue
        if not declared:
            errors.append(_fail(
                "team[{position}].kinds".format(position=position),
                "names no kind",
            ))
            continue
        for kind_position, kind in enumerate(declared):
            entry = kinds.get(kind) if isinstance(kind, str) else None
            if not isinstance(entry, dict):
                errors.append(_fail(
                    "team[{position}].kinds[{kind}]".format(position=position, kind=kind_position),
                    "unknown kind " + str(kind),
                ))
                continue
            if isinstance(layer, str) and entry.get("layer") != layer:
                errors.append(_fail(
                    "team[{position}].kinds[{kind}]".format(position=position, kind=kind_position),
                    "kind {kind} belongs to {owner}, not {layer}".format(
                        kind=kind, owner=entry.get("layer"), layer=layer
                    ),
                ))
    return errors


def team_relation_errors(result: dict) -> List[str]:
    team = result.get("team")
    if not isinstance(team, list):
        return []

    agents = {
        entry.get("agent")
        for entry in team
        if isinstance(entry, dict) and isinstance(entry.get("agent"), str)
    }
    errors: List[str] = []
    for team_position, member in enumerate(team):
        if not isinstance(member, dict) or not isinstance(member.get("waitsFor"), list):
            continue
        for dependency in member["waitsFor"]:
            if isinstance(dependency, str) and dependency not in agents:
                errors.append(_fail(
                    "team[{position}].waitsFor".format(position=team_position),
                    "unknown agent " + dependency,
                ))

    tasks = result.get("tasks")
    if isinstance(tasks, list):
        for task_position, task in enumerate(tasks):
            if not isinstance(task, dict):
                continue
            agent = task.get("agent")
            if isinstance(agent, str) and agent not in agents:
                errors.append(_fail(
                    "tasks[{position}].agent".format(position=task_position),
                    "unknown agent " + agent,
                ))
    return errors


def filesystem_errors(result: dict, target_root: str) -> List[str]:
    root = _normalise_root(target_root)
    if root is None:
        return [_fail("target", "root is required for filesystem checks")]
    if not os.path.isdir(root):
        return [_fail("target", "root is not a directory: " + root)]

    errors: List[str] = list(affected_path_errors(result, root))
    tasks = result.get("tasks")
    if not isinstance(tasks, list):
        return errors

    for task_position, task in enumerate(tasks):
        if not isinstance(task, dict) or not isinstance(task.get("files"), list):
            continue
        for file_position, task_file in enumerate(task["files"]):
            if not isinstance(task_file, dict):
                continue
            path = task_file.get("path")
            action = task_file.get("action")
            if not isinstance(path, str) or not path:
                continue
            absolute = _absolute_under(root, path)
            error_path = "tasks[{task}].files[{file}].path".format(
                task=task_position, file=file_position
            )
            if action == "create" and os.path.exists(absolute):
                errors.append(_fail(error_path, "create file already exists: " + path))
            elif action == "update" and not os.path.exists(absolute):
                errors.append(_fail(error_path, "update file does not exist: " + path))
    return errors


def anchor_errors(result: dict, target_root: str) -> List[str]:
    root = _normalise_root(target_root)
    if root is None:
        return []
    tasks = result.get("tasks")
    if not isinstance(tasks, list):
        return []

    errors: List[str] = []
    for task_position, task in enumerate(tasks):
        if not isinstance(task, dict) or not isinstance(task.get("files"), list):
            continue
        for file_position, task_file in enumerate(task["files"]):
            if not isinstance(task_file, dict) or task_file.get("action") != "update":
                continue
            path = task_file.get("path")
            contract = task_file.get("contract")
            ops = contract.get("ops") if isinstance(contract, dict) else None
            if not isinstance(path, str) or not isinstance(ops, list):
                continue
            absolute = _absolute_under(root, path)
            if not os.path.isfile(absolute):
                continue
            for op_position, operation in enumerate(ops):
                if not isinstance(operation, dict):
                    continue
                for field in ("anchor", "scope"):
                    needle = operation.get(field)
                    if not isinstance(needle, str) or not needle:
                        continue
                    count, failure = _rg_count(needle, absolute)
                    error_path = "tasks[{task}].files[{file}].contract.ops[{op}].{field}".format(
                        task=task_position,
                        file=file_position,
                        op=op_position,
                        field=field,
                    )
                    if failure is not None:
                        errors.append(_fail(error_path, "cannot search: " + failure))
                    elif count == 0:
                        errors.append(_fail(
                            error_path,
                            "missing (0 matches in {path})".format(path=path),
                        ))
                    elif count > 1:
                        errors.append(_fail(
                            error_path,
                            "ambiguous ({count} matches in {path})".format(
                                count=count, path=path
                            ),
                        ))
    return errors


def _validate_object(instance: dict, schema: dict, path: str, root_schema: dict) -> List[str]:
    errors: List[str] = []

    for field in schema.get("required", []):
        if field not in instance:
            errors.append(_fail(path, "missing required field " + field))

    properties = schema.get("properties", {})
    additional = schema.get("additionalProperties", True)
    for field, value in instance.items():
        field_path = _join(path, field)
        if field in properties:
            errors.extend(validate(value, properties[field], field_path, root_schema))
        elif additional is False:
            errors.append(_fail(path, "unknown field " + field))
        elif isinstance(additional, dict):
            errors.extend(validate(value, additional, field_path, root_schema))

    minimum = schema.get("minProperties")
    if minimum is not None and len(instance) < minimum:
        errors.append(_fail(path, "object has {size} properties, min {minimum}".format(
            size=len(instance), minimum=minimum
        )))
    return errors


def _validate_array(instance: list, schema: dict, path: str, root_schema: dict) -> List[str]:
    errors: List[str] = []

    minimum = schema.get("minItems")
    if minimum is not None and len(instance) < minimum:
        errors.append(_fail(path, "array has {size} items, min {minimum}".format(
            size=len(instance), minimum=minimum
        )))

    maximum = schema.get("maxItems")
    if maximum is not None and len(instance) > maximum:
        errors.append(_fail(path, "array has {size} items, max {maximum}".format(
            size=len(instance), maximum=maximum
        )))

    item_schema = schema.get("items")
    if isinstance(item_schema, dict):
        for position, item in enumerate(instance):
            errors.extend(validate(item, item_schema, "{path}[{position}]".format(
                path=path, position=position
            ), root_schema))

    if schema.get("uniqueItems"):
        seen: Dict[str, int] = {}
        for position, item in enumerate(instance):
            key = json.dumps(item, sort_keys=True, default=str)
            if key in seen:
                errors.append(_fail(path, "items {first} and {second} are identical".format(
                    first=seen[key], second=position
                )))
            else:
                seen[key] = position
    return errors


def _validate_string(instance: str, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    minimum = schema.get("minLength")
    if minimum is not None and len(instance) < minimum:
        errors.append(_fail(path, "string shorter than {minimum}".format(minimum=minimum)))

    pattern = schema.get("pattern")
    if pattern is not None and re.search(pattern, instance) is None:
        errors.append(_fail(path, "does not match pattern " + pattern))

    declared_format = schema.get("format")
    if declared_format == "uuid":
        try:
            UUID(instance)
        except ValueError:
            errors.append(_fail(path, "invalid uuid: " + instance))
    elif declared_format == "date-time" and DATE_TIME.match(instance) is None:
        errors.append(_fail(path, "invalid date-time: " + instance))
    return errors


def _validate_number(instance: Any, schema: dict, path: str) -> List[str]:
    errors: List[str] = []

    minimum = schema.get("minimum")
    if minimum is not None and instance < minimum:
        errors.append(_fail(path, "{actual} < minimum {minimum}".format(
            actual=instance, minimum=minimum
        )))

    maximum = schema.get("maximum")
    if maximum is not None and instance > maximum:
        errors.append(_fail(path, "{actual} > maximum {maximum}".format(
            actual=instance, maximum=maximum
        )))
    return errors


def _resolve_reference(reference: str, root_schema: dict) -> Tuple[dict, Optional[str]]:
    if not reference.startswith("#/"):
        return {}, "remote $ref is not supported: " + reference

    current: Any = root_schema
    for raw_token in reference[2:].split("/"):
        token = raw_token.replace("~1", "/").replace("~0", "~")
        if not isinstance(current, dict) or token not in current:
            return {}, "cannot resolve $ref " + reference
        current = current[token]
    if not isinstance(current, dict):
        return {}, "cannot resolve $ref " + reference
    return current, None


def _planning_kinds(planning: dict) -> Dict[str, dict]:
    entries = planning.get("kinds") if isinstance(planning, dict) else None
    if not isinstance(entries, list):
        return {}
    return {
        entry["kind"]: entry
        for entry in entries
        if isinstance(entry, dict) and isinstance(entry.get("kind"), str)
    }


def _resolve_guideline(guideline: str, kinds: set, guideline_kinds: Dict[str, str]) -> bool:
    if guideline in kinds:
        return True
    name = guideline.replace("\\", "/").rsplit("/", 1)[-1]
    if name in guideline_kinds:
        return True
    if name.endswith(".md") and name[:-3] in kinds:
        return True
    return False


def _normalise_for_match(path: str) -> str:
    return posixpath.normpath(path.replace("\\", "/"))


def _matches_role_path(pattern: str, path: str) -> bool:
    placeholders = {
        "slug": r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",
        "name": r"[A-Z][A-Za-z0-9]*",
        "name_snake": r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",
    }
    pattern = _normalise_for_match(pattern)
    pieces = re.split(r"(\{[a-z_]+\})", pattern)
    rendered = []
    for piece in pieces:
        if piece.startswith("{") and piece.endswith("}"):
            rendered.append(placeholders.get(piece[1:-1], re.escape(piece)))
        else:
            rendered.append(re.escape(piece))
    return re.fullmatch("".join(rendered), path) is not None


def _target_root(result: dict) -> Optional[str]:
    target = result.get("target")
    root = target.get("root") if isinstance(target, dict) else None
    return root if isinstance(root, str) and root else None


def _created_paths(result: dict) -> set:
    created = set()
    tasks = result.get("tasks")
    if not isinstance(tasks, list):
        return created
    for task in tasks:
        if not isinstance(task, dict) or not isinstance(task.get("files"), list):
            continue
        for task_file in task["files"]:
            if not isinstance(task_file, dict) or task_file.get("action") != "create":
                continue
            path = task_file.get("path")
            if isinstance(path, str) and path:
                created.add(_normalise(path))
    return created


def _has_update(result: dict) -> bool:
    tasks = result.get("tasks")
    if not isinstance(tasks, list):
        return False
    for task in tasks:
        if not isinstance(task, dict) or not isinstance(task.get("files"), list):
            continue
        if any(isinstance(task_file, dict) and task_file.get("action") == "update" for task_file in task["files"]):
            return True
    return False


def _contains_body(value: Any) -> bool:
    if isinstance(value, dict):
        if "body" in value:
            return True
        if value.get("op") == "replace_symbol_body":
            return True
        return any(_contains_body(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_body(item) for item in value)
    return False


def _normalise_root(root: Optional[str]) -> Optional[str]:
    if not isinstance(root, str) or not root:
        return None
    return os.path.normpath(os.path.abspath(os.path.expanduser(root)))


def _normalise(path: str) -> str:
    return os.path.normpath(path).replace(os.sep, "/")


def _absolute_under(root: str, path: str) -> str:
    return path if os.path.isabs(path) else os.path.join(root, path)


def _relative_to_root(root: str, path: str) -> Optional[str]:
    absolute = os.path.normpath(_absolute_under(root, os.path.expanduser(path)))
    try:
        relative = os.path.relpath(absolute, root)
    except ValueError:
        return None
    if relative == ".." or relative.startswith(".." + os.sep):
        return None
    return _normalise(relative)


def _is_under_root(root: str, path: str) -> bool:
    return _relative_to_root(root, path) is not None


def _rg_count(needle: str, path: str) -> Tuple[int, Optional[str]]:
    completed = subprocess.run(
        ["rg", "-F", "--count-matches", "--no-filename", "--", needle, str(path)],
        capture_output=True,
        text=True,
    )
    if completed.returncode == 1:
        return 0, None
    if completed.returncode != 0:
        detail = completed.stderr.strip() or "rg exited {code}".format(code=completed.returncode)
        return 0, detail
    try:
        return sum(int(line) for line in completed.stdout.splitlines() if line.strip()), None
    except ValueError:
        return 0, "unexpected rg output: " + completed.stdout.strip()


def _same_json(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left is right
    return left == right


def _render(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=str)


def _join(path: str, field: str) -> str:
    return field if not path else path + "." + field


def _fail(path: str, message: str) -> str:
    return "{path}: {message}".format(path=path or "result", message=message)
