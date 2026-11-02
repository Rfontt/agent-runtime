from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import List, Tuple

from checks import support


Check = Tuple[str, str, object]


def _application_test_files(target: Path):
    for path in support.test_go_files(target):
        if path.startswith("internal/application/"):
            yield path, support.read(target, path)


def _rule_01(target: Path):
    violations: List[str] = []
    for path, text in _application_test_files(target):
        if re.fullmatch(r"internal/application/[^/]+/command/[^/]+_test\.go", path) is None:
            violations.append(f"{path}: application tests belong under internal/application/<slug>/command")
        elif not path.endswith("_command_handler_test.go"):
            violations.append(f"{path}: handler test must be named <name_snake>_command_handler_test.go")
        if support.package_name(text) != "command":
            violations.append(f"{path}: application test package must be command")
    return support.result("APPLICATION-TEST-01", violations)


def _rule_04(target: Path):
    violations: List[str] = []
    for path, text in _application_test_files(target):
        for match in re.finditer(r"\.Handle\s*\(\s*([^,\n]+),", support.mask(text)):
            argument = match.group(1).strip()
            if argument != "context.Background()":
                violations.append(f"{path}:{support.line_of(text, match.start())}: pass context.Background() to every handler call")
    return support.result("APPLICATION-TEST-04", violations)


def _rule_07(target: Path):
    violations: List[str] = []
    pattern = re.compile(r"\.Error\(\)\s*(?:==|!=)|\b(?:Equal|NotEqual)\s*\([^\n]*\.Error\(\)")
    for path, text in _application_test_files(target):
        match = pattern.search(support.mask(text))
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: compare errors with errors.Is or errors.As")
    return support.result("APPLICATION-TEST-07", violations)


def _rule_09(target: Path):
    forbidden = (
        "database/sql", "net/http", "gorm.io/", "go.mongodb.org/", "github.com/jmoiron/sqlx",
        "entgo.io/", "github.com/uptrace/bun", "github.com/go-resty/resty", "github.com/imroc/req",
    )
    violations: List[str] = []
    for path, text in _application_test_files(target):
        for imported in support.imports(text).values():
            if imported == "database/sql" or imported.startswith(forbidden):
                violations.append(f"{path}: application test imports forbidden dependency {imported}")
    return support.result("APPLICATION-TEST-09", violations)


def _returns_fixture_type(returns: str) -> bool:
    compact = re.sub(r"\s+", "", returns)
    return bool(re.search(r"(?:\*|\[\])?[A-Za-z_][A-Za-z0-9_.]*(?:Command|Result)\b", compact))


def _rule_10(target: Path):
    violations: List[str] = []
    for path, text in _application_test_files(target):
        if path.endswith("command_test_fixtures_test.go"):
            continue
        for function in support.functions(text):
            if _returns_fixture_type(function["returns"]):
                expected = posixpath.dirname(path) + "/command_test_fixtures_test.go"
                violations.append(f"{path}:{function['line']}: fixture builder {function['name']} must live in {expected}")
    return support.result("APPLICATION-TEST-10", violations)


def _rule_11(target: Path):
    violations: List[str] = []
    for path, text in _application_test_files(target):
        cleaned = support.mask(text)
        match = re.search(
            r"\b(?:expected|want)[A-Za-z0-9_]*\s*:?=[^\n]*(?:\b(?:cmd|command|result|actual|response)\b|uuid\.New)",
            cleaned,
        )
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: expected Result must be fully hardcoded")
    return support.result("APPLICATION-TEST-11", violations)


def _rule_12(target: Path):
    violations: List[str] = []
    for path, text in _application_test_files(target):
        cleaned = support.mask(text)
        match = re.search(r"\bswitch\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: test contains a switch")
        match = re.search(r"\bfor\b[^\n{]*\brange\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: test loops over data instead of using named cases")
        match = re.search(r"\b(?:expected|want)[A-Za-z0-9_]*\s*:?=[^\n]*\b(?:got|result|actual|response)\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: expected value is derived from the actual result")
    return support.result("APPLICATION-TEST-12", violations)


RULES = (
    ("APPLICATION-TEST-01", "RULE-APPLICATION-TEST-01", _rule_01),
    ("APPLICATION-TEST-04", "RULE-APPLICATION-TEST-04", _rule_04),
    ("APPLICATION-TEST-07", "RULE-APPLICATION-TEST-07", _rule_07),
    ("APPLICATION-TEST-09", "RULE-APPLICATION-TEST-09", _rule_09),
    ("APPLICATION-TEST-10", "RULE-APPLICATION-TEST-10", _rule_10),
    ("APPLICATION-TEST-11", "RULE-APPLICATION-TEST-11", _rule_11),
    ("APPLICATION-TEST-12", "RULE-APPLICATION-TEST-12", _rule_12),
)

