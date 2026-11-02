"""The HTTP adapter decides nothing and touches no domain object.

The command handler in this project *is* the use case (RULE-COMMAND-HANDLER-08: it delegates business
rules to the aggregate and persists the result), so the prohibition applies one layer out: the HTTP
handler maps the request into a command, calls the use-case interface and maps the answer back.
"""

from __future__ import annotations

import re

from .... import support

_STRUCT = re.compile(r"type\s+(\w+)\s+struct\s*\{(.*?)\n\}", re.S)
_REPOSITORY_FIELD = re.compile(r"^\s*\w+\s+[\w\.\*]*Repository\b", re.M)


def _evaluate():
    aggregates = [name for _path, name, _captures in support.aggregate_roots()]
    for path, _captures in support.instances("http-endpoint", "handler"):
        text = support.read(path)

        for name, body in _STRUCT.findall(text):
            if _REPOSITORY_FIELD.search(body):
                return f"{path}: {name} holds a repository; the HTTP handler takes use-case interfaces only"

        for body in support.func_bodies(text):
            for aggregate in aggregates:
                if re.search(rf"\b(?:[A-Za-z_][A-Za-z0-9_]*\.)?New{re.escape(aggregate)}\s*\(", body):
                    return f"{path}: the HTTP handler constructs {aggregate}; delegate it to the use case"
    return None


RULES = ((
    "ADAPTERS-HTTP-DESIGN-02",
    "RULE-HTTP-ENDPOINT-02, RULE-HTTP-ENDPOINT-03, RULE-HTTP-ENDPOINT-04",
    "the HTTP handler decides nothing: no aggregate construction, no repository, no business rules",
    _evaluate,
),)
