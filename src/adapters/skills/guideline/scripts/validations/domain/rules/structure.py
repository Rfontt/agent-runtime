from __future__ import annotations

import posixpath

from ... import support


def _suffix(kind_name: str, role: str) -> str:
    filename = posixpath.basename(support.role_template(kind_name, role))
    marker = filename.find("}")
    return filename[marker + 1:] if marker != -1 else filename


def _evaluate():
    repository_suffix = _suffix("aggregate", "repository-port")
    exceptions_suffix = _suffix("aggregate", "exceptions")
    for aggregate_path, aggregate_name, _captures in support.aggregate_roots():
        directory = posixpath.dirname(aggregate_path)
        for path in support.package_files(directory):
            text = support.read(path)
            for declared in support.declared_types(text):
                kind = support.declare_kind(text, declared)
                if declared == aggregate_name and path != aggregate_path:
                    return f"{path}: aggregate {aggregate_name} must be declared in {aggregate_path}"
                if kind == "interface" and declared.endswith("Repository") and not path.endswith(repository_suffix):
                    return f"{path}: repository port {declared} must live in a *{repository_suffix} file"
                if declared.endswith("Error") and not path.endswith(exceptions_suffix):
                    return f"{path}: exception {declared} must live in a *{exceptions_suffix} file"
    return None


RULES = ((
    "DOMAIN-STRUCT-01",
    "RULE-AGGREGATE-01, RULE-AGGREGATE-10, RULE-AGGREGATE-11",
    "aggregate, exceptions and repository port are declared in separate planned files",
    _evaluate,
),)
