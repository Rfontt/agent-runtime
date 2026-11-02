from __future__ import annotations

import posixpath
import re

from ... import support


def _evaluate():
    for path, name, _captures in support.aggregate_roots():
        directory = posixpath.dirname(path)
        package_text = "\n".join(support.read(file) for file in support.package_files(directory))
        factory = re.search(rf"(?m)^\s*func\s+New{re.escape(name)}\s*\(", package_text)
        if factory is None:
            return f"{path}: aggregate {name} has no New{name} factory"
        validation = re.search(
            rf"(?m)^\s*func\s*\(\s*[A-Za-z_][A-Za-z0-9_]*\s+\*?{re.escape(name)}(?:\[[^\]]*\])?\s*\)\s+validate[A-Za-z0-9_]*\s*\(",
            package_text,
        )
        if validation is None:
            return f"{path}: aggregate {name} has no unexported validation method"
        for file in support.package_files(directory):
            text = support.read(file)
            setter = re.search(
                rf"(?m)^\s*func\s*\(\s*[A-Za-z_][A-Za-z0-9_]*\s+\*?{re.escape(name)}(?:\[[^\]]*\])?\s*\)\s+Set[A-Z][A-Za-z0-9_]*\s*\(",
                text,
            )
            if setter:
                return f"{file}:{support.line_of(text, setter.start())}: aggregate {name} exposes a field-mutating setter"
    return None


RULES = ((
    "DOMAIN-DESIGN-01",
    "RULE-AGGREGATE-03, RULE-AGGREGATE-04, RULE-AGGREGATE-05",
    "every aggregate has New<Name> and an unexported validation method, with no exported setters",
    _evaluate,
),)
