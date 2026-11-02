from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from checks import support


Check = Tuple[str, str, object]


def _rule_01(target: Path):
    violations: List[str] = []
    for root in support.aggregate_roots(target):
        expected = f"internal/domain/{root['slug']}/{root['slug']}.go"
        if root["path"] != expected:
            violations.append(f"{root['path']}: aggregate {root['name']} must be in {expected}")
        elif support.package_name(root["text"]) != root["slug"]:
            violations.append(f"{root['path']}: package must be {root['slug']}")
    return support.result("DOMAIN-AGGREGATE-01", violations)


def _id_type_is_aggregate(root, all_text: str) -> bool:
    fields = support.struct_fields(root["text"], root["name"])
    id_field = next((field for field in fields if field[0] == "ID"), None)
    if id_field is None:
        return False
    if id_field[1] == "domain.AggregateID":
        return True
    alias = support.type_alias_target(all_text, id_field[1])
    return alias == "domain.AggregateID"


def _rule_02(target: Path):
    violations: List[str] = []
    for root in support.aggregate_roots(target):
        package_text = "\n".join(support.read(target, path) for path in support.aggregate_package_files(target, root["slug"]))
        fields = support.struct_fields(root["text"], root["name"])
        if not any(field[0] == "ID" for field in fields):
            violations.append(f"{root['path']}: aggregate {root['name']} has no exported ID field")
        elif not _id_type_is_aggregate(root, package_text):
            violations.append(f"{root['path']}: aggregate ID must resolve to domain.AggregateID")
    return support.result("DOMAIN-AGGREGATE-02", violations)


def _rule_03(target: Path):
    violations: List[str] = []
    for root in support.aggregate_roots(target):
        factory = next(
            (function for function in support.functions(root["text"]) if function["name"] == f"New{root['name']}"),
            None,
        )
        if factory is None:
            violations.append(f"{root['path']}: missing New{root['name']} factory")
            continue
        params = support.split_params(factory["params"])
        first_type = support.param_type(params[0]) if params else ""
        expected_type = root["name"] + "ID"
        if first_type not in (expected_type, "ID", "domain.AggregateID"):
            violations.append(f"{root['path']}: New{root['name']} must take the aggregate ID first")
        if re.sub(r"\s+", "", factory["returns"]) != f"(*{root['name']},error)":
            violations.append(f"{root['path']}: New{root['name']} must return (*{root['name']}, error)")
    return support.result("DOMAIN-AGGREGATE-03", violations)


def _rule_05(target: Path):
    violations: List[str] = []
    for root in support.aggregate_roots(target):
        for path in support.aggregate_package_files(target, root["slug"]):
            text = support.read(target, path)
            for function in support.functions(text):
                if function["receiver"] == root["name"] and re.fullmatch(r"Set[A-Z][A-Za-z0-9_]*", function["name"]):
                    violations.append(f"{path}:{function['line']}: aggregate exposes public setter {function['name']}")
    return support.result("DOMAIN-AGGREGATE-05", violations)


def _rule_07(target: Path):
    violations: List[str] = []
    for path in support.production_go_files(target):
        if not path.startswith("internal/domain/"):
            continue
        text = support.read(target, path)
        error_types = {name for name in support.declared_types(text) if name.endswith("Error")}
        if not error_types:
            continue
        implementations = {
            function["receiver"] for function in support.functions(text)
            if function["name"] == "Error" and "string" in function["returns"]
        }
        for name in sorted(error_types - implementations):
            violations.append(f"{path}: domain error {name} has no Error() string method")
    return support.result("DOMAIN-AGGREGATE-07", violations)


def _rule_08(target: Path):
    violations: List[str] = []
    for root in support.aggregate_roots(target):
        for alias, path in support.imports(root["text"]).items():
            if path == "time" or path in ("log", "database/sql", "net/http") or any(
                marker in path for marker in ("/adapters/", "/repository")
            ):
                violations.append(f"{root['path']}: aggregate imports forbidden dependency {path}")
    return support.result("DOMAIN-AGGREGATE-08", violations)


def _rule_09(target: Path):
    violations: List[str] = []
    for root in support.aggregate_roots(target):
        for path in support.aggregate_package_files(target, root["slug"]):
            text = support.read(target, path)
            for function in support.functions(text):
                receiver = function["receiver"]
                receiver_name = function["receiver_name"]
                if receiver is None or receiver_name is None:
                    continue
                if receiver != root["name"]:
                    continue
                mutates = re.search(
                    rf"\b{re.escape(receiver_name)}\.[A-Z][A-Za-z0-9_]*\s*(?::=|\+=|-=|\*=|/=|=(?!=))",
                    support.mask(function["body"]),
                ) is not None
                if mutates and not function["receiver_pointer"]:
                    violations.append(f"{path}:{function['line']}: state-changing method {function['name']} needs a pointer receiver")
                if function["receiver_pointer"] and not mutates:
                    violations.append(f"{path}:{function['line']}: read-only method {function['name']} needs a value receiver")
    return support.result("DOMAIN-AGGREGATE-09", violations)


def _rule_10(target: Path):
    violations: List[str] = []
    for root in support.aggregate_roots(target):
        files = support.aggregate_package_files(target, root["slug"])
        errors = []
        for path in files:
            text = support.read(target, path)
            for name in support.declared_types(text):
                if name.endswith("Error") and support.type_is_struct(text, name):
                    errors.append((path, name))
        if len(errors) > 1:
            for path, name in errors:
                if not path.endswith("_exceptions.go"):
                    violations.append(f"{path}: domain error {name} must live in a *{root['slug']}_exceptions.go family file")
    return support.result("DOMAIN-AGGREGATE-10", violations)


def _rule_11(target: Path):
    violations: List[str] = []
    for path in support.production_go_files(target):
        match = re.fullmatch(r"internal/domain/([^/]+)/[^/]+\.go", path)
        if match is None:
            continue
        slug = match.group(1)
        text = support.read(target, path)
        for name in support.declared_types(text):
            if not name.endswith("Repository") or not support.type_is_interface(text, name):
                continue
            family = support.snake_case(name[:-len("Repository")])
            expected = f"internal/domain/{slug}/{family}_repository.go"
            if path != expected:
                violations.append(f"{path}: repository interface {name} must live in {expected}")
            body = support.type_bodies(text).get(name, "")
            for line in body.splitlines():
                method = re.match(r"\s*([A-Z][A-Za-z0-9_]*)\s*\(([^)]*)\)", line)
                if method is None:
                    continue
                params = support.split_params("(" + method.group(2) + ")")
                if not params or support.param_type(params[0]) != "context.Context":
                    violations.append(f"{path}: repository method {method.group(1)} must take context.Context first")
    return support.result("DOMAIN-AGGREGATE-11", violations)


def _event_like(name: str) -> bool:
    return bool(re.search(r"(?:Created|Updated|Deleted|Succeeded|Failed|Rejected|Changed|Event)$", name))


def _rule_12(target: Path):
    violations: List[str] = []
    for path in support.production_go_files(target):
        match = re.fullmatch(r"internal/domain/([^/]+)/[^/]+\.go", path)
        if match is None:
            continue
        slug = match.group(1)
        text = support.read(target, path)
        events = {name for name in support.declared_types(text) if _event_like(name) and support.type_is_struct(text, name)}
        expected = f"internal/domain/{slug}/{slug}_domain_event.go"
        if events and path != expected:
            for name in sorted(events):
                violations.append(f"{path}: domain event {name} must live in {expected}")
        if path == expected:
            for function in support.functions(text):
                if function["receiver"] in events:
                    violations.append(f"{path}:{function['line']}: domain event {function['receiver']} must have no methods")
    return support.result("DOMAIN-AGGREGATE-12", violations)


RULES = (
    ("DOMAIN-AGGREGATE-01", "RULE-AGGREGATE-01", _rule_01),
    ("DOMAIN-AGGREGATE-02", "RULE-AGGREGATE-02", _rule_02),
    ("DOMAIN-AGGREGATE-03", "RULE-AGGREGATE-03", _rule_03),
    ("DOMAIN-AGGREGATE-05", "RULE-AGGREGATE-05", _rule_05),
    ("DOMAIN-AGGREGATE-07", "RULE-AGGREGATE-07", _rule_07),
    ("DOMAIN-AGGREGATE-08", "RULE-AGGREGATE-08", _rule_08),
    ("DOMAIN-AGGREGATE-09", "RULE-AGGREGATE-09", _rule_09),
    ("DOMAIN-AGGREGATE-10", "RULE-AGGREGATE-10", _rule_10),
    ("DOMAIN-AGGREGATE-11", "RULE-AGGREGATE-11", _rule_11),
    ("DOMAIN-AGGREGATE-12", "RULE-AGGREGATE-12", _rule_12),
)

