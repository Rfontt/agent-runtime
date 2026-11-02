from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import List, Tuple

from checks import support


Check = Tuple[str, str, object]


def _http_test_files(target: Path):
    for path in support.test_go_files(target):
        if path.startswith("internal/adapters/http/"):
            yield path, support.read(target, path)


def _fixture_path(test_path: str) -> str:
    slug = posixpath.basename(test_path)[:-len("_http_handler_test.go")]
    return f"internal/adapters/http/{slug}_http_fixtures_test.go"


def _rule_01(target: Path):
    violations: List[str] = []
    for path, text in _http_test_files(target):
        if re.fullmatch(r"internal/adapters/http/[^/]+_http_handler_test\.go", path) is None:
            violations.append(f"{path}: HTTP tests belong at internal/adapters/http/<slug>_http_handler_test.go")
        if support.package_name(text) != "http":
            violations.append(f"{path}: HTTP test package must be http")
    return support.result("ADAPTERS-HTTP-TEST-01", violations)


def _rule_04(target: Path):
    violations: List[str] = []
    io_call = re.compile(
        r"\b(?:os\.(?:Open|OpenFile|Create|ReadFile|WriteFile|Mkdir|MkdirAll)|ioutil\.(?:ReadFile|WriteFile|TempFile|TempDir))\s*\(([^)]*)\)"
    )
    for path, text in _http_test_files(target):
        cleaned = support.strip_comments(text)
        for match in io_call.finditer(cleaned):
            argument = match.group(1)
            absolute = re.search(r'"((?:/|[A-Za-z]:\\)).*?"', argument)
            if absolute:
                violations.append(f"{path}:{support.line_of(text, match.start())}: writable paths must start under t.TempDir()")
        if "t.TempDir()" in cleaned and "t.Cleanup(" not in cleaned:
            violations.append(f"{path}: t.TempDir() fixtures must be cleaned up with t.Cleanup")
    return support.result("ADAPTERS-HTTP-TEST-04", violations)


def _rule_05(target: Path):
    violations: List[str] = []
    read_call = re.compile(
        r"\b(?:os|ioutil)\.(?:ReadFile|Open|OpenFile)\s*\(([^)]*)\)|os\.WriteFile\s*\(([^)]*)\)"
    )
    for path, text in _http_test_files(target):
        cleaned = support.strip_comments(text)
        for match in read_call.finditer(cleaned):
            arguments = match.group(1) or match.group(2) or ""
            literal = re.search(r'"([^"]+)"', arguments)
            if literal is None:
                continue
            name = literal.group(1)
            if name.startswith("testdata/"):
                continue
            if name.endswith((".json", ".golden", ".yaml", ".yml", ".csv", ".txt")):
                violations.append(f"{path}:{support.line_of(text, match.start())}: golden and payload files belong under testdata")
            if match.group(2) and "testdata/" in arguments:
                violations.append(f"{path}:{support.line_of(text, match.start())}: tests must not write under testdata")
    return support.result("ADAPTERS-HTTP-TEST-05", violations)


def _rule_07(target: Path):
    violations: List[str] = []
    files = list(_http_test_files(target))
    test_main = False
    for _path, text in files:
        for function in support.functions(text):
            if function["name"] == "TestMain":
                test_main = "gin.SetMode(gin.TestMode)" in support.mask(function["body"])
    if files and not test_main:
        violations.append("HTTP tests need TestMain calling gin.SetMode(gin.TestMode)")
    for path, text in files:
        cleaned = support.mask(text)
        if "ServeHTTP(" in cleaned:
            if "httptest.NewRecorder()" not in cleaned:
                violations.append(f"{path}: ServeHTTP tests must use httptest.NewRecorder")
            if not re.search(r"Header\.Set\s*\(\s*\"Content-Type\"\s*,\s*\"application/json\"\s*\)", support.strip_comments(text)):
                violations.append(f"{path}: set Content-Type: application/json explicitly")
    return support.result("ADAPTERS-HTTP-TEST-07", violations)


def _rule_08(target: Path):
    violations: List[str] = []
    for path, text in _http_test_files(target):
        cleaned = support.mask(text)
        if re.search(r"(?:DeepEqual|ObjectsAreEqual)\s*\([^\n]*recorder\.Result\s*\(", cleaned):
            violations.append(f"{path}: never deep-compare recorder.Result(); decode the response DTO")
        if "httptest.NewRecorder()" in cleaned and "json.Unmarshal(" not in cleaned and "json.NewDecoder(" not in cleaned:
            violations.append(f"{path}: decode the successful HTTP body into the response DTO")
    return support.result("ADAPTERS-HTTP-TEST-08", violations)


def _rule_11(target: Path):
    violations: List[str] = []
    for path, text in _http_test_files(target):
        cleaned = support.mask(text)
        match = re.search(r"\bswitch\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: test contains a switch")
        match = re.search(r"\bfor\b[^\n{]*\brange\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: test loops over data instead of using named cases")
        match = re.search(r"\b(?:expected|want)[A-Za-z0-9_]*\s*:?=[^\n]*\b(?:got|response|actual)\b", cleaned)
        if match:
            violations.append(f"{path}:{support.line_of(text, match.start())}: expected value is derived from the actual response")
    return support.result("ADAPTERS-HTTP-TEST-11", violations)


def _rule_15(target: Path):
    violations: List[str] = []
    by_directory = {}
    for path, text in _http_test_files(target):
        by_directory.setdefault(posixpath.dirname(path), []).append((path, text))
    for directory, files in by_directory.items():
        names = [path for path, _text in files if path.endswith("_http_fixtures_test.go")]
        for path, text in files:
            if path.endswith("_http_fixtures_test.go"):
                continue
            for function in support.functions(text):
                returns = re.sub(r"\s+", "", function["returns"])
                if re.search(r"(?:Request|Response|Result)\b", returns):
                    violations.append(f"{path}:{function['line']}: payload and result builders belong in {directory}/<slug>_http_fixtures_test.go")
            if re.search(r"`\s*\{[\s\S]*?\"", text) and not names:
                violations.append(f"{path}: inline payload fixture must live in {directory}/<slug>_http_fixtures_test.go")
    return support.result("ADAPTERS-HTTP-TEST-15", violations)


RULES = (
    ("ADAPTERS-HTTP-TEST-01", "RULE-HTTP-ENDPOINT-TEST-01", _rule_01),
    ("ADAPTERS-HTTP-TEST-04", "RULE-HTTP-ENDPOINT-TEST-04", _rule_04),
    ("ADAPTERS-HTTP-TEST-05", "RULE-HTTP-ENDPOINT-TEST-05", _rule_05),
    ("ADAPTERS-HTTP-TEST-07", "RULE-HTTP-ENDPOINT-TEST-07", _rule_07),
    ("ADAPTERS-HTTP-TEST-08", "RULE-HTTP-ENDPOINT-TEST-08", _rule_08),
    ("ADAPTERS-HTTP-TEST-11", "RULE-HTTP-ENDPOINT-TEST-11", _rule_11),
    ("ADAPTERS-HTTP-TEST-15", "RULE-HTTP-ENDPOINT-TEST-15", _rule_15),
)

