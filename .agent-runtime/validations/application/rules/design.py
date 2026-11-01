from __future__ import annotations

import re

import support


def _evaluate():
    aggregates = support.aggregate_roots()
    for path, _captures in support.instances("command-handler", "handler"):
        text = support.read(path)
        for body in support.func_bodies(text):
            for _aggregate_path, aggregate, _aggregate_captures in aggregates:
                for constructor in re.finditer(
                    rf"\b(?:[A-Za-z_][A-Za-z0-9_]*\.)?New{re.escape(aggregate)}\s*\(",
                    body,
                ):
                    return f"{path}: handler constructs aggregate {aggregate} with New{aggregate}"
    return None


RULES = ((
    "APPLICATION-DESIGN-01",
    "command handlers do not construct domain aggregates",
    _evaluate,
),)
