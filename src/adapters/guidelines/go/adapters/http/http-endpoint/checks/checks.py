from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Dict, List, Tuple

from checks import support


Check = Tuple[str, str, object]


def _http_production_files(target: Path):
    for path in support.production_go_files(target):
        if re.fullmatch(r"internal/adapters/http/(?:handler/)?[^/]+\.go", path):
            yield path, support.read(target, path)


def _handler_files(target: Path):
    for path, text in _http_production_files(target):
        if path.startswith("internal/adapters/http/handler/") and path.endswith("_http_handler.go"):
            yield path, text


def _rule_01(target: Path):
    violations: List[str] = []
    handler_names = set()
    for path, _text in _handler_files(target):
        handler_names.add(posixpath.basename(path)[:-len("_http_handler.go")])
    for slug in sorted(handler_names):
        expected = f"internal/adapters/http/{slug}_http_handler_test.go"
        if not (target / expected).is_file():
            violations.append(f"internal/adapters/http/handler/{slug}_http_handler.go: missing {expected}")
    for path in support.test_go_files(target):
        if path.startswith("internal/adapters/http/") and not re.fullmatch(r"internal/adapters/http/[^/]+_http_handler_test.go", path):
            violations.append(f"{path}: HTTP handler tests belong at internal/adapters/http/<slug>_http_handler_test.go")
        if path.startswith("internal/adapters/http/") and support.package_name(support.read(target, path)) != "http":
            violations.append(f"{path}: HTTP test package must be http")
    return support.result("ADAPTERS-HTTP-ENDPOINT-01", violations)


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
    if field_type.startswith("*"):
        return False
    if name in support.declared_types(text) and support.type_is_interface(text, name):
        return True
    return name in index


def _rule_02(target: Path):
    violations: List[str] = []
    index = _interface_index(target)
    for path, text in _handler_files(target):
        functions = support.functions(text)
        names = {function["name"] for function in functions}
        for handler in support.declared_types(text):
            if not handler.endswith("HTTPHandler") or not support.type_is_struct(text, handler):
                continue
            for field_name, field_type, _tag in support.struct_fields(text, handler):
                if not _is_interface_type(field_type, text, index):
                    violations.append(f"{path}: {handler}.{field_name} stores concrete type {field_type}")
            if "New" + handler not in names:
                violations.append(f"{path}: handler {handler} has no New{handler} constructor")
    return support.result("ADAPTERS-HTTP-ENDPOINT-02", violations)


def _rule_04(target: Path):
    forbidden_imports = (
        "database/sql", "os", "io/ioutil", "gorm.io/", "go.mongodb.org/", "github.com/jmoiron/sqlx",
        "entgo.io/", "github.com/uptrace/bun", "/postgres", "/repository",
    )
    violations: List[str] = []
    for path, text in _handler_files(target):
        for imported in support.imports(text).values():
            if imported in forbidden_imports or imported.startswith(forbidden_imports):
                violations.append(f"{path}: HTTP handler imports forbidden dependency {imported}")
        for handler in support.declared_types(text):
            if not handler.endswith("HTTPHandler") or not support.type_is_struct(text, handler):
                continue
            for field_name, field_type, _tag in support.struct_fields(text, handler):
                if re.search(r"(?:Repository|Database|DB|Client|FileSystem)$", field_type):
                    violations.append(f"{path}: {handler}.{field_name} accesses {field_type} directly")
    return support.result("ADAPTERS-HTTP-ENDPOINT-04", violations)


def _snake(value: str) -> str:
    return support.snake_case(value)


def _rule_05(target: Path):
    violations: List[str] = []
    for path in support.production_go_files(target):
        if not path.startswith("internal/adapters/http/request/"):
            continue
        text = support.read(target, path)
        for name in support.declared_types(text):
            if not name.endswith("Request") or not support.type_is_struct(text, name):
                continue
            prefix = name[:-len("Request")]
            expected = f"internal/adapters/http/request/{_snake(prefix)}_request.go"
            if path != expected:
                violations.append(f"{path}: request {name} must live in {expected}")
            for field_name, _field_type, tag in support.struct_fields(text, name):
                json_tag = re.search(r'json:"([^"]+)"', tag)
                if json_tag is None or json_tag.group(1) != _snake(field_name):
                    violations.append(f"{path}: {name}.{field_name} needs snake_case json tag")
                if not re.search(r'binding:"[^"]*\brequired\b', tag):
                    violations.append(f"{path}: {name}.{field_name} needs a required binding tag")
    return support.result("ADAPTERS-HTTP-ENDPOINT-05", violations)


def _rule_06(target: Path):
    violations: List[str] = []
    for path in support.production_go_files(target):
        if not path.startswith("internal/adapters/http/response/"):
            continue
        text = support.read(target, path)
        functions = {function["name"] for function in support.functions(text)}
        for name in support.declared_types(text):
            if not name.endswith("Response") or not support.type_is_struct(text, name):
                continue
            prefix = name[:-len("Response")]
            expected = f"internal/adapters/http/response/{_snake(prefix)}_response.go"
            if path != expected:
                violations.append(f"{path}: response {name} must live in {expected}")
            for field_name, _field_type, tag in support.struct_fields(text, name):
                json_tag = re.search(r'json:"([^"]+)"', tag)
                if json_tag is None or json_tag.group(1) != _snake(field_name):
                    violations.append(f"{path}: {name}.{field_name} needs snake_case json tag")
            if "New" + name not in functions:
                violations.append(f"{path}: response {name} needs New{name} constructor")
    return support.result("ADAPTERS-HTTP-ENDPOINT-06", violations)


def _rule_07(target: Path):
    violations: List[str] = []
    for path, text in _handler_files(target):
        for function in support.functions(text):
            body = support.mask(function["body"])
            source = function["body"]
            if "ShouldBindJSON" not in body and "BindJSON" not in body:
                continue
            if "ctx.Request.Context()" not in body:
                violations.append(f"{path}:{function['line']}: use ctx.Request.Context() for the use case")
            if "http.StatusBadRequest" not in body or 'gin.H{"error":' not in source:
                violations.append(f"{path}:{function['line']}: binding failure must return 400 with the error envelope")
    return support.result("ADAPTERS-HTTP-ENDPOINT-07", violations)


def _rule_08(target: Path):
    violations: List[str] = []
    files = list(_handler_files(target))
    shared_users = [path for path, text in files if "writeError(" in text or "mapError(" in text]
    if len(shared_users) <= 1:
        return support.result("ADAPTERS-HTTP-ENDPOINT-08", violations)
    error_path = target / "internal/adapters/http/handler/error_handler.go"
    if not error_path.is_file():
        violations.append("internal/adapters/http/handler: shared HTTP error mapping must live in error_handler.go")
        return support.result("ADAPTERS-HTTP-ENDPOINT-08", violations)
    error_text = error_path.read_text(encoding="utf-8")
    for function in ("writeError", "mapError"):
        if not re.search(rf"(?m)^\s*func\s+{function}\s*\(", support.mask(error_text)):
            violations.append(f"{error_path.relative_to(target).as_posix()}: missing {function}")
    for path, text in files:
        if path.endswith("error_handler.go"):
            continue
        if re.search(r"(?m)^\s*func\s+(?:writeError|mapError)\s*\(", support.mask(text)):
            violations.append(f"{path}: shared error helper must not be declared with an endpoint handler")
    return support.result("ADAPTERS-HTTP-ENDPOINT-08", violations)


def _rule_09(target: Path):
    violations: List[str] = []
    path = "internal/adapters/http/handler/error_handler.go"
    if not (target / path).is_file():
        return support.result("ADAPTERS-HTTP-ENDPOINT-09", violations)
    text = support.read(target, path)
    function = next((item for item in support.functions(text) if item["name"] == "mapError"), None)
    if function is None:
        return support.result("ADAPTERS-HTTP-ENDPOINT-09", ["error_handler.go has no mapError function"])
    body = support.mask(function["body"])
    codes = re.findall(r"errors\.Is\s*\(\s*err\s*,\s*([A-Za-z_][A-Za-z0-9_.]*)", body)
    for code in sorted({code for code in codes if codes.count(code) > 1}):
        violations.append(f"{path}: error code {code} is mapped more than once")
    if re.search(r"\bdefault\s*:", body) is None:
        violations.append(f"{path}: mapError needs a default 500 branch")
    branches = re.split(r"(?m)^\s*(?:case\b|default\s*:)", body)[1:]
    for branch in branches:
        if len(re.findall(r"\breturn\b", branch)) != 1:
            violations.append(f"{path}: every error branch must return exactly one status and message")
    default = re.search(r"(?ms)\bdefault\s*:(.*)", body)
    if default and "http.StatusInternalServerError" not in default.group(1):
        violations.append(f"{path}: default mapping must use 500")
    return support.result("ADAPTERS-HTTP-ENDPOINT-09", violations)


RULES = (
    ("ADAPTERS-HTTP-ENDPOINT-01", "RULE-HTTP-ENDPOINT-01", _rule_01),
    ("ADAPTERS-HTTP-ENDPOINT-02", "RULE-HTTP-ENDPOINT-02", _rule_02),
    ("ADAPTERS-HTTP-ENDPOINT-04", "RULE-HTTP-ENDPOINT-04", _rule_04),
    ("ADAPTERS-HTTP-ENDPOINT-05", "RULE-HTTP-ENDPOINT-05", _rule_05),
    ("ADAPTERS-HTTP-ENDPOINT-06", "RULE-HTTP-ENDPOINT-06", _rule_06),
    ("ADAPTERS-HTTP-ENDPOINT-07", "RULE-HTTP-ENDPOINT-07", _rule_07),
    ("ADAPTERS-HTTP-ENDPOINT-08", "RULE-HTTP-ENDPOINT-08", _rule_08),
    ("ADAPTERS-HTTP-ENDPOINT-09", "RULE-HTTP-ENDPOINT-09", _rule_09),
)

