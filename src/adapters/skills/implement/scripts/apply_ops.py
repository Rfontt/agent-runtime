"""Applier for the plan op vocabulary.

An update names an anchor that must resolve to exactly one declaration; the op then
edits text inside that declaration's range and never a guessed line number. The
vocabulary is documented in references/edit-ops.md. Any op that cannot be applied
raises OpError with the reason, so a caller never sees a silently skipped edit.
"""

from __future__ import annotations

import re
from typing import Dict, List

OPS = (
    "add_interface_method",
    "add_struct_field",
    "add_route",
    "add_di_registration",
    "add_import",
    "replace_symbol_body",
)

UNIQUE = "unique"
AMBIGUOUS = "ambiguous"
MISSING = "missing"

INTERFACE = re.compile(r"^\s*type\s+\w+\s+interface\s*\{")
STRUCT = re.compile(r"^\s*type\s+\w+\s+struct\s*\{")
FUNCTION = re.compile(r"^\s*func\b")
PACKAGE = re.compile(r"^\s*package\s+\w+")
FIELD = re.compile(r"^(\s+)([A-Za-z_]\w*)(\s+)(\S.*)$")
IMPORT_BLOCK = re.compile(r"^\s*import\s*\(\s*$")
IMPORT_SINGLE = re.compile(r"^\s*import\s+(?:(\w+|\.|_)\s+)?(\"[^\"]+\")\s*$")
QUOTED = re.compile(r"\"([^\"]+)\"")

PAYLOADS = {
    "add_interface_method": {"signature"},
    "add_struct_field": {"name", "type", "tag"},
    "add_route": {"statement"},
    "add_di_registration": {"statement"},
    "add_import": {"path", "alias"},
    "replace_symbol_body": {"body"},
}

REQUIRED = {
    "add_interface_method": ("signature",),
    "add_struct_field": ("name", "type"),
    "add_route": ("statement",),
    "add_di_registration": ("statement",),
    "add_import": ("path",),
    "replace_symbol_body": ("body",),
}


class OpError(Exception):
    """Raised when an operation cannot be applied to the resolved range."""


def apply_update(text: str, update: Dict) -> str:
    anchor = str(update.get("anchor") or "")
    line_hint = update.get("line_hint")
    located = locate(text, anchor, line_hint if isinstance(line_hint, int) else 0)
    if located["resolution"] != UNIQUE:
        raise OpError(
            "anchor {anchor!r} is {resolution} ({matches} matches, line_hint {hint})".format(
                anchor=anchor,
                resolution=located["resolution"],
                matches=located["matches"],
                hint=line_hint,
            )
        )
    return apply_op(
        text,
        str(update.get("op")),
        update.get("payload") or {},
        located["start"],
        located["end"],
    )


def locate(text: str, anchor: str, line_hint: int = 0) -> Dict:
    lines = text.split("\n")
    if not anchor.strip():
        return {"resolution": MISSING, "start": 0, "end": 0, "matches": 0}

    matches = [index for index, line in enumerate(lines) if anchor in line]
    if len(matches) == 1:
        start = matches[0]
        return {"resolution": UNIQUE, "start": start, "end": block_end(lines, start), "matches": 1}
    if len(matches) > 1:
        return {"resolution": AMBIGUOUS, "start": 0, "end": 0, "matches": len(matches)}
    return {"resolution": MISSING, "start": 0, "end": 0, "matches": 0}


def block_end(lines: List[str], start: int) -> int:
    depth = 0
    opened = False
    for index in range(start, len(lines)):
        line = lines[index]
        depth += line.count("{") - line.count("}")
        if "{" in line:
            opened = True
        if opened and depth <= 0:
            return index
    return start


def apply_op(text: str, op: str, payload: Dict, start: int, end: int) -> str:
    if op not in OPS:
        raise OpError("unknown op: " + str(op))
    _require_payload(op, payload)

    lines = text.split("\n")
    if start >= len(lines):
        raise OpError("resolved range starts after the end of the file")

    handler = {
        "add_interface_method": _add_interface_method,
        "add_struct_field": _add_struct_field,
        "add_route": _add_route,
        "add_di_registration": _add_di_registration,
        "add_import": _add_import,
        "replace_symbol_body": _replace_symbol_body,
    }[op]
    return handler(lines, start, end, payload)


def _require_payload(op: str, payload: Dict) -> None:
    if not isinstance(payload, dict):
        raise OpError("payload must be an object")
    allowed = PAYLOADS[op]
    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise OpError(
            "payload has unknown fields for {op}: {unknown}".format(op=op, unknown=", ".join(unknown))
        )
    for field in REQUIRED[op]:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise OpError("{op} requires a non-empty string payload.{field}".format(op=op, field=field))


def _closing_brace(lines: List[str], start: int, end: int) -> int:
    if end <= start:
        raise OpError("the resolved range is a single line; the declaration has no block")
    if lines[end].strip() != "}":
        raise OpError("the resolved range does not end with a closing brace")
    return end


def _member_indent(lines: List[str], start: int, end: int) -> str:
    for index in range(start + 1, end):
        line = lines[index]
        if line.strip():
            return line[: len(line) - len(line.lstrip())]
    return "\t"


def _require_delimiter(lines: List[str], start: int, pattern, what: str) -> None:
    if not pattern.match(lines[start]):
        raise OpError(
            "the resolved declaration is not {what}: {line!r}".format(what=what, line=lines[start].strip())
        )


def _add_interface_method(lines: List[str], start: int, end: int, payload: Dict) -> str:
    _require_delimiter(lines, start, INTERFACE, "an interface")
    closing = _closing_brace(lines, start, end)
    indent = _member_indent(lines, start, closing)
    signature = payload["signature"].strip()
    if "\n" in signature:
        raise OpError("add_interface_method takes one signature on one line")
    lines.insert(closing, indent + signature)
    return "\n".join(lines)


def _add_struct_field(lines: List[str], start: int, end: int, payload: Dict) -> str:
    _require_delimiter(lines, start, STRUCT, "a struct")
    closing = _closing_brace(lines, start, end)
    indent = _member_indent(lines, start, closing)
    name = payload["name"].strip()
    kind = payload["type"].strip()
    tag = str(payload.get("tag") or "").strip()
    if tag and not (tag.startswith("`") or tag.startswith('"')):
        tag = "`" + tag + "`"
    if not re.match(r"^[A-Za-z_]\w*$", name):
        raise OpError("add_struct_field name is not a Go identifier: " + name)

    run = []
    for index in range(start + 1, closing):
        line = lines[index]
        match = FIELD.match(line)
        if match and match.group(1) == indent and not line.rstrip().endswith("{"):
            run.append((index, match))
        elif run:
            break

    width = max([len(match.group(2)) for _, match in run] + [len(name)]) + 1
    for index, match in run:
        lines[index] = indent + match.group(2).ljust(width) + match.group(4)
    field = indent + name.ljust(width) + kind
    if tag:
        field = field + " " + tag
    lines.insert(closing, field)
    return "\n".join(lines)


def _add_route(lines: List[str], start: int, end: int, payload: Dict) -> str:
    return _add_statement(lines, start, end, payload["statement"], "add_route")


def _add_di_registration(lines: List[str], start: int, end: int, payload: Dict) -> str:
    _require_delimiter(lines, start, FUNCTION, "a function")
    closing = _closing_brace(lines, start, end)
    indent = _member_indent(lines, start, closing)
    statement = payload["statement"].strip()
    if "\n" in statement:
        raise OpError("add_di_registration takes one statement on one line")
    insertion = closing
    for index in range(start + 1, closing):
        if lines[index].strip().startswith("return "):
            insertion = index
            break
    lines.insert(insertion, indent + statement)
    return "\n".join(lines)


def _add_statement(lines: List[str], start: int, end: int, statement: str, op: str) -> str:
    _require_delimiter(lines, start, FUNCTION, "a function")
    closing = _closing_brace(lines, start, end)
    indent = _member_indent(lines, start, closing)
    statement = statement.strip()
    if "\n" in statement:
        raise OpError("{op} takes one statement on one line".format(op=op))
    lines.insert(closing, indent + statement)
    return "\n".join(lines)


def _add_import(lines: List[str], start: int, end: int, payload: Dict) -> str:
    path = payload["path"].strip().strip('"')
    alias = str(payload.get("alias") or "").strip()
    if not path:
        raise OpError("add_import path is empty")
    entry = '{alias}"{path}"'.format(alias=(alias + " ") if alias else "", path=path)

    package_line = next((index for index, line in enumerate(lines) if PACKAGE.match(line)), None)
    if package_line is None:
        raise OpError("add_import needs a package clause in the file")

    block_start = next((index for index, line in enumerate(lines) if IMPORT_BLOCK.match(line)), None)
    if block_start is not None:
        block_end_index = next(
            (index for index in range(block_start, len(lines)) if lines[index].strip() == ")"),
            None,
        )
        if block_end_index is None:
            raise OpError("unterminated import block")
        existing = [lines[index] for index in range(block_start + 1, block_end_index) if lines[index].strip()]
        if any(path == target for line in existing for target in QUOTED.findall(line)):
            raise OpError("import already present: " + path)
        indent = existing[0][: len(existing[0]) - len(existing[0].lstrip())] if existing else "\t"
        position = block_end_index
        for index in range(block_start + 1, block_end_index):
            found = QUOTED.findall(lines[index])
            if found and found[0] > path:
                position = index
                break
        lines.insert(position, indent + entry)
        return "\n".join(lines)

    single = next(
        ((index, match) for index, line in enumerate(lines) for match in [IMPORT_SINGLE.match(line)] if match),
        None,
    )
    if single is not None:
        index, match = single
        alias = match.group(1) or ""
        current = ((alias + " ") if alias else "") + match.group(2)
        if any(path == target for target in QUOTED.findall(match.group(2))):
            raise OpError("import already present: " + path)
        replacement = ["import ("]
        for value in sorted([current, entry], key=lambda value: QUOTED.findall(value)[0]):
            replacement.append("\t" + value)
        replacement.append(")")
        lines[index:index + 1] = replacement
        return "\n".join(lines)

    lines[package_line:package_line + 1] = [
        lines[package_line],
        "",
        "import " + entry,
    ]
    return "\n".join(lines)


def _replace_symbol_body(lines: List[str], start: int, end: int, payload: Dict) -> str:
    _require_delimiter(lines, start, FUNCTION, "a function")
    closing = _closing_brace(lines, start, end)
    indent = _member_indent(lines, start, closing) if closing > start + 1 else "\t"
    if "{" not in lines[start]:
        raise OpError("the resolved function declares its body on a later line")
    body = payload["body"].strip("\n")
    if not body.strip():
        raise OpError("replace_symbol_body body is empty")
    replacement = [
        (indent + line) if line.strip() else "" for line in body.split("\n")
    ]
    lines[start + 1:closing] = replacement
    return "\n".join(lines)
