from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from checks import support


Check = Tuple[str, str, object]


def _command_files(target: Path):
    for path in support.production_go_files(target):
        if re.fullmatch(r"internal/application/[^/]+/command/[^/]+\.go", path):
            yield path, support.read(target, path)


def _handler_files(target: Path):
    for path, text in _command_files(target):
        if path.endswith("_command_handler.go"):
            yield path, text


def _rule_01(target: Path):
    violations: List[str] = []
    for path, text in _command_files(target):
        for name in support.declared_types(text):
            if not name.endswith("Command") or name.endswith("CommandHandler") or not support.type_is_struct(text, name):
                continue
            expected_name = support.snake_case(name) + ".go"
            if posixpath.basename(path) != expected_name:
                violations.append(f"{path}: command {name} must live in {expected_name}")
            if support.package_name(text) != "command":
                violations.append(f"{path}: command {name} must use package command")
    return support.result("APPLICATION-COMMAND-01", violations)


def _plain_types(target: Path):
    for path, text in _command_files(target):
        for name in support.declared_types(text):
            if (name.endswith("Command") and not name.endswith("CommandHandler")) or name.endswith("Result"):
                yield path, text, name


def _rule_02(target: Path):
    violations: List[str] = []
    for path, text, name in _plain_types(target):
        if not support.type_is_struct(text, name):
            violations.append(f"{path}: {name} must be a plain data struct")
            continue
        for field_name, _field_type, _tag in support.struct_fields(text, name):
            if field_name[:1].islower():
                violations.append(f"{path}: {name}.{field_name} must be exported")
        for function in support.functions(text):
            if function["receiver"] == name:
                violations.append(f"{path}:{function['line']}: {name} must have no methods")
    return support.result("APPLICATION-COMMAND-02", violations)


def _rule_03(target: Path):
    violations: List[str] = []
    for path, text in _handler_files(target):
        for handler in support.declared_types(text):
            if not handler.endswith("CommandHandler") or not support.type_is_struct(text, handler):
                continue
            prefix = handler[:-len("CommandHandler")]
            required = {prefix + "Result", prefix + "UseCase"}
            declared = set(support.declared_types(text))
            for name in sorted(required - declared):
                violations.append(f"{path}: handler {handler} is missing {name} in its handler file")
            functions = {function["name"] for function in support.functions(text)}
            if "New" + handler not in functions:
                violations.append(f"{path}: handler {handler} is missing New{handler} in its handler file")
            if "Handle" not in functions:
                violations.append(f"{path}: handler {handler} is missing Handle in its handler file")
    return support.result("APPLICATION-COMMAND-03", violations)


def _rule_04(target: Path):
    violations: List[str] = []
    for path, text in _command_files(target):
        for interface in support.declared_types(text):
            if not interface.endswith("UseCase") or not support.type_is_interface(text, interface):
                continue
            prefix = interface[:-len("UseCase")]
            body = re.sub(r"\s+", " ", support.type_bodies(text).get(interface, "")).strip()
            expected = f"Handle(ctx context.Context, cmd {prefix}Command) (*{prefix}Result, error)"
            if body != expected:
                violations.append(f"{path}: {interface}.Handle must be {expected}")
    return support.result("APPLICATION-COMMAND-04", violations)


def _rule_05(target: Path):
    violations: List[str] = []
    context_methods = {
        "Add", "All", "ByID", "Create", "Delete", "Exists", "Find", "Get", "List",
        "Load", "Publish", "Save", "Store", "Update",
    }
    for path, text in _handler_files(target):
        for function in support.functions(text):
            if function["name"] != "Handle" or function["receiver"] is None:
                continue
            params = support.split_params(function["params"])
            if not params or support.param_type(params[0]) != "context.Context":
                violations.append(f"{path}:{function['line']}: Handle must take context.Context first")
            receiver_name = function["receiver_name"]
            for call in re.finditer(
                rf"\b{re.escape(receiver_name)}\.[A-Za-z_][A-Za-z0-9_]*\.([A-Z][A-Za-z0-9_]*)\s*\(([^)]*)\)",
                support.mask(function["body"]),
            ):
                if call.group(1) not in context_methods:
                    continue
                arguments = [part.strip() for part in call.group(2).split(",") if part.strip()]
                if not arguments or not re.search(r"\bctx\b", arguments[0]):
                    violations.append(f"{path}:{function['line']}: port call {call.group(1)} must forward ctx first")
    return support.result("APPLICATION-COMMAND-05", violations)


def _interface_index(target: Path) -> Dict[str, set]:
    index: Dict[str, set] = {}
    for path in support.production_go_files(target):
        text = support.read(target, path)
        for name in support.declared_types(text):
            if support.type_is_interface(text, name):
                index.setdefault(name, set()).add(path)
    return index


def _is_interface_type(field_type: str, text: str, index: Dict[str, set]) -> bool:
    clean = field_type.lstrip("*")
    name = clean.rsplit(".", 1)[-1]
    if clean.startswith("*"):
        return False
    if name in support.declared_types(text) and support.type_is_interface(text, name):
        return True
    return name in index


def _rule_06(target: Path):
    violations: List[str] = []
    index = _interface_index(target)
    for path, text in _handler_files(target):
        for handler in support.declared_types(text):
            if not handler.endswith("CommandHandler") or not support.type_is_struct(text, handler):
                continue
            for name, field_type, _tag in support.struct_fields(text, handler):
                if not _is_interface_type(field_type, text, index):
                    violations.append(f"{path}: {handler}.{name} stores concrete type {field_type}")
    return support.result("APPLICATION-COMMAND-06", violations)


def _rule_07(target: Path):
    violations: List[str] = []
    for path, text in _handler_files(target):
        for handler in support.declared_types(text):
            if not handler.endswith("CommandHandler") or not support.type_is_struct(text, handler):
                continue
            expected = "New" + handler
            for function in support.functions(text):
                if function["receiver"] is not None:
                    continue
                constructs = re.search(rf"&?{re.escape(handler)}\s*\{{", support.mask(function["body"]))
                if constructs and function["name"] != expected:
                    violations.append(f"{path}:{function['line']}: {handler} must only be constructed by {expected}")
            if expected not in {function["name"] for function in support.functions(text)}:
                violations.append(f"{path}: handler {handler} has no {expected} constructor")
    return support.result("APPLICATION-COMMAND-07", violations)


def _rule_10(target: Path):
    violations: List[str] = []
    for path, text in _handler_files(target):
        for function in support.functions(text):
            if function["name"] != "Handle" or function["receiver"] is None:
                continue
            body = support.mask(function["body"])
            for match in re.finditer(r"\breturn\s+([^,\n]+),\s*([^\n;]+)", body):
                value = match.group(1).strip()
                error = match.group(2).strip()
                if error == "nil":
                    continue
                zero = value == "nil" or re.fullmatch(r"&?[A-Za-z_][A-Za-z0-9_.]*\{\s*\}", value)
                if not zero:
                    violations.append(f"{path}:{function['line']}: Handle must return a zero Result with an error")
    return support.result("APPLICATION-COMMAND-10", violations)


def _rule_11(target: Path):
    violations: List[str] = []
    for path, text in _command_files(target):
        for match in re.finditer(r"(?m)^\s*(?:var\s+)?(Err[A-Z][A-Za-z0-9_]*)\s*=\s*errors\.New\s*\(", support.mask(text)):
            if posixpath.basename(path) != "errors.go":
                violations.append(f"{path}:{support.line_of(text, match.start())}: application sentinel errors belong in errors.go")
    return support.result("APPLICATION-COMMAND-11", violations)


RULES = (
    ("APPLICATION-COMMAND-01", "RULE-COMMAND-HANDLER-01", _rule_01),
    ("APPLICATION-COMMAND-02", "RULE-COMMAND-HANDLER-02", _rule_02),
    ("APPLICATION-COMMAND-03", "RULE-COMMAND-HANDLER-03", _rule_03),
    ("APPLICATION-COMMAND-04", "RULE-COMMAND-HANDLER-04", _rule_04),
    ("APPLICATION-COMMAND-05", "RULE-COMMAND-HANDLER-05", _rule_05),
    ("APPLICATION-COMMAND-06", "RULE-COMMAND-HANDLER-06", _rule_06),
    ("APPLICATION-COMMAND-07", "RULE-COMMAND-HANDLER-07", _rule_07),
    ("APPLICATION-COMMAND-10", "RULE-COMMAND-HANDLER-10", _rule_10),
    ("APPLICATION-COMMAND-11", "RULE-COMMAND-HANDLER-11", _rule_11),
)

