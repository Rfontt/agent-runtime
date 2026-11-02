from __future__ import annotations

import re

from ... import support


def _exists(relative_path: str) -> bool:
    return (support.target() / relative_path).is_file()


def _is_package_stub(text: str) -> bool:
    without_package = re.sub(r"(?m)^\s*package\s+[A-Za-z_][A-Za-z0-9_]*\s*$", "", text)
    return not without_package.strip()


def _evaluate_command_handler_split():
    for path, captures in support.instances("command-handler", "handler"):
        command_path = support.planned_path("command-handler", "command", captures)
        if not _exists(command_path):
            return f"{path}: command file is missing at {command_path}"
        text = support.read(path)
        command_name = f"{support.pascal_case(captures.get('name_snake', ''))}Command"
        if support.declares_type(text, command_name):
            return f"{path}: handler file also declares command type {command_name}"
    return None


def _evaluate_one_type_per_file():
    for path, _captures in support.instances("command-handler", "handler"):
        text = support.read(path)
        if _is_package_stub(text):
            continue
        handlers = [name for name in support.declared_types(text) if name.endswith("Handler")]
        if len(handlers) != 1:
            return f"{path}: expected exactly one handler type, found {len(handlers)}"
    for path, _captures in support.instances("command-handler", "command"):
        text = support.read(path)
        if _is_package_stub(text):
            continue
        commands = [name for name in support.declared_types(text) if name.endswith("Command")]
        if len(commands) != 1:
            return f"{path}: expected exactly one command type, found {len(commands)}"
    return None


RULES = (
    (
        "APPLICATION-STRUCT-01",
        "RULE-COMMAND-HANDLER-01, RULE-COMMAND-HANDLER-03",
        "every command handler has its command in a separate planned file",
        _evaluate_command_handler_split,
    ),
    (
        "APPLICATION-STRUCT-02",
        "RULE-COMMAND-HANDLER-01, RULE-COMMAND-HANDLER-03",
        "a handler file declares one handler type and a command file declares one command type",
        _evaluate_one_type_per_file,
    ),
)
