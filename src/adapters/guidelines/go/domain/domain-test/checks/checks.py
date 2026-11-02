from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from checks import support


Check = Tuple[str, str, object]


def _domain_test_files(target: Path):
    for path in support.test_go_files(target):
        match = re.fullmatch(r"internal/domain/([^/]+)/[^/]+_test\.go", path)
        if match:
            yield path, match.group(1), support.read(target, path)


def _rule_01(target: Path):
    violations: List[str] = []
    for path, slug, text in _domain_test_files(target):
        if support.package_name(text) != slug:
            violations.append(f"{path}: domain test package must be {slug}")
    return support.result("DOMAIN-TEST-01", violations)


def _rule_02(target: Path):
    violations: List[str] = []
    for path, _slug, text in _domain_test_files(target):
        cleaned = support.mask(text)
        for match in re.finditer(r"\b(?:Mock|Fake|Stub|Spy)[A-Za-z0-9_]*\b|\b(?:mock|fake|stub|spy)[A-Z][A-Za-z0-9_]*\b", cleaned):
            violations.append(f"{path}:{support.line_of(text, match.start())}: domain test uses test double {match.group(0)}")
    return support.result("DOMAIN-TEST-02", violations)


def _rule_06(target: Path):
    violations: List[str] = []
    pattern = re.compile(r"\.Error\(\)\s*(?:==|!=)|\b(?:Equal|NotEqual)\s*\([^\n]*\.Error\(\)")
    for path, _slug, text in _domain_test_files(target):
        match = pattern.search(support.mask(text))
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: compare errors with errors.Is or errors.As")
    return support.result("DOMAIN-TEST-06", violations)


def _rule_08(target: Path):
    violations: List[str] = []
    for path, _slug, text in _domain_test_files(target):
        match = re.search(r"\buuid\.(?:New|NewRandom|MustParse)\s*\(", support.mask(text))
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: use a fixed UUID constant in the fixtures file")
        for function in support.functions(text):
            if re.fullmatch(r"an?[A-Z][A-Za-z0-9_]*", function["name"]) and not path.endswith("_test_fixtures_test.go"):
                violations.append(f"{path}:{function['line']}: fixture builder {function['name']} must live in {_fixture_path(path)}")
    return support.result("DOMAIN-TEST-08", violations)


def _fixture_path(test_path: str) -> str:
    directory = test_path.rsplit("/", 1)[0]
    return directory + "/" + directory.rsplit("/", 1)[-1] + "_test_fixtures_test.go"


def _rule_09(target: Path):
    violations: List[str] = []
    for path in support.test_go_files(target):
        if not path.startswith("internal/domain/") or not path.endswith("_test_fixtures_test.go"):
            continue
        text = support.read(target, path)
        for function in support.functions(text):
            if not re.fullmatch(r"an?[A-Z][A-Za-z0-9_]*", function["name"]):
                continue
            body = support.mask(function["body"])
            if re.search(r"\b(?:if|switch|for)\b", body):
                violations.append(f"{path}:{function['line']}: fixture builder {function['name']} contains branching or a loop")
            if re.search(r"\bNew[A-Z][A-Za-z0-9_]*\s*\(", body):
                violations.append(f"{path}:{function['line']}: fixture builder {function['name']} calls a domain constructor")
    return support.result("DOMAIN-TEST-09", violations)


def _rule_10(target: Path):
    violations: List[str] = []
    for path, _slug, text in _domain_test_files(target):
        cleaned = support.mask(text)
        match = re.search(r"\bswitch\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: test contains a switch")
        match = re.search(r"\bfor\b[^\n{]*\brange\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: test loops over cases instead of using t.Run")
        match = re.search(r"\b(?:expected|want)[A-Za-z0-9_]*\s*:?=[^\n]*\b(?:got|result|actual|response)\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: expected value is derived from the actual result")
    return support.result("DOMAIN-TEST-10", violations)


RULES = (
    ("DOMAIN-TEST-01", "RULE-DOMAIN-TEST-01", _rule_01),
    ("DOMAIN-TEST-02", "RULE-DOMAIN-TEST-02", _rule_02),
    ("DOMAIN-TEST-06", "RULE-DOMAIN-TEST-06", _rule_06),
    ("DOMAIN-TEST-08", "RULE-DOMAIN-TEST-08", _rule_08),
    ("DOMAIN-TEST-09", "RULE-DOMAIN-TEST-09", _rule_09),
    ("DOMAIN-TEST-10", "RULE-DOMAIN-TEST-10", _rule_10),
)

