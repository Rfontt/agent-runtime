"""Filesystem, planning, Go import and declaration helpers for validations."""

from __future__ import annotations

import json
import os
import posixpath
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

_target: Optional[Path] = None
_planning: Optional[dict] = None
_walk: Optional[tuple[str, ...]] = None
_module: Optional[str] = None
_imports: Optional[dict[str, frozenset[str]]] = None


def configure(value: str | Path) -> None:
    global _target, _planning, _walk, _module, _imports
    path = Path(value).expanduser().resolve()
    if not path.is_dir():
        raise NotADirectoryError(f"target is not a directory: {path}")
    _target = path
    _planning = None
    _walk = None
    _module = None
    _imports = None


def target() -> Path:
    if _target is None:
        raise RuntimeError("support.configure(target) must be called first")
    return _target


def file_walk() -> tuple[str, ...]:
    global _walk
    if _walk is None:
        paths: list[str] = []
        for current, directories, files in os.walk(target()):
            directories[:] = sorted(name for name in directories if name != ".git")
            for name in sorted(files):
                paths.append(Path(current, name).relative_to(target()).as_posix())
        _walk = tuple(sorted(paths))
    return _walk


def go_files() -> tuple[str, ...]:
    return tuple(path for path in file_walk() if path.endswith(".go"))


def read(path: str | Path) -> str:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = target() / candidate
    return candidate.read_text(encoding="utf-8")


def package_files(relative_dir: str) -> tuple[str, ...]:
    directory = "" if relative_dir in ("", ".") else relative_dir.rstrip("/")
    prefix = f"{directory}/" if directory else ""
    return tuple(
        path for path in go_files()
        if path.startswith(prefix)
        and "/" not in path[len(prefix):]
        and not path.endswith("_test.go")
    )


def planning() -> dict:
    global _planning
    if _planning is None:
        target_planning = target() / ".agent-runtime/planning.json"
        planning_path = target_planning
        if not planning_path.is_file():
            for parent in Path(__file__).resolve().parents:
                candidate = parent / ".agent-runtime" / "planning.json"
                if candidate.is_file():
                    planning_path = candidate
                    break
        if not planning_path.is_file():
            raise FileNotFoundError(f"{target_planning} is missing")
        _planning = json.loads(planning_path.read_text(encoding="utf-8"))
    return _planning


def kind(kind_name: str) -> dict:
    for entry in planning().get("kinds", []):
        if entry.get("kind") == kind_name:
            return entry
    raise KeyError(f"planning kind not found: {kind_name}")


def role_template(kind_name: str, role: str) -> str:
    for entry in kind(kind_name).get("files", []):
        if entry.get("role") == role:
            return entry["path"]
    raise KeyError(f"planning role not found: {kind_name}.{role}")


def _template_pattern(template: str) -> re.Pattern[str]:
    pieces: list[str] = []
    seen: set[str] = set()
    cursor = 0
    for match in re.finditer(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", template):
        pieces.append(re.escape(template[cursor:match.start()]))
        name = match.group(1)
        if name in seen:
            pieces.append(f"(?P={name})")
        else:
            pieces.append(f"(?P<{name}>[^/]+)")
            seen.add(name)
        cursor = match.end()
    pieces.append(re.escape(template[cursor:]))
    return re.compile(r"^" + "".join(pieces) + r"$")


def instances(kind_name: str, role: str) -> tuple[tuple[str, dict[str, str]], ...]:
    pattern = _template_pattern(role_template(kind_name, role))
    found: list[tuple[str, dict[str, str]]] = []
    for path in file_walk():
        match = pattern.fullmatch(path)
        if match:
            found.append((path, match.groupdict()))
    return tuple(found)


def planned_path(kind_name: str, role: str, captures: dict[str, str]) -> str:
    try:
        return role_template(kind_name, role).format(**captures)
    except KeyError as error:
        raise KeyError(f"missing capture {error.args[0]} for {kind_name}.{role}") from error


def layer_prefix(layer: str) -> str:
    prefixes: list[str] = []
    for entry in planning().get("kinds", []):
        if entry.get("layer") != layer:
            continue
        for file_entry in entry.get("files", []):
            template = file_entry.get("path", "")
            prefix = template.split("{", 1)[0].rstrip("/")
            if prefix:
                prefixes.append(prefix)
    if not prefixes:
        raise KeyError(f"layer not found in planning: {layer}")
    return posixpath.commonpath(prefixes)


def module_path() -> str:
    global _module
    if _module is None:
        for line in read("go.mod").splitlines():
            match = re.match(r"\s*module\s+(\S+)\s*$", line)
            if match:
                _module = match.group(1)
                break
        if _module is None:
            raise ValueError("go.mod has no module directive")
    return _module


def package_import_path(relative_dir: str) -> str:
    directory = "" if relative_dir in ("", ".") else relative_dir.strip("/")
    if not directory:
        return module_path()
    return f"{module_path()}/{directory}"


def _run_go_list() -> dict[str, frozenset[str]]:
    environment = os.environ.copy()
    if not environment.get("GOCACHE"):
        cache = Path(tempfile.gettempdir(), "agent-runtime-validations-go-cache")
        cache.mkdir(parents=True, exist_ok=True)
        environment["GOCACHE"] = str(cache)
    completed = subprocess.run(
        ["go", "list", "-f", '{{.ImportPath}} {{join .Imports " "}}', "./..."],
        cwd=target(),
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"go list failed: {detail}")
    parsed: dict[str, frozenset[str]] = {}
    for line in completed.stdout.splitlines():
        fields = line.split()
        if fields:
            parsed[fields[0]] = frozenset(fields[1:])
    return parsed


def import_snapshot() -> dict[str, frozenset[str]]:
    global _imports
    if _imports is None:
        _imports = _run_go_list()
    return _imports


def imports_of(import_path: str) -> frozenset[str]:
    return import_snapshot().get(import_path, frozenset())


def relative_dir_for_import(import_path: str) -> str:
    module = module_path()
    if import_path == module:
        return "."
    prefix = f"{module}/"
    if import_path.startswith(prefix):
        return import_path[len(prefix):]
    return import_path


def layer_package_imports(layer: str) -> tuple[str, ...]:
    prefix = layer_prefix(layer)
    module = module_path()
    root = f"{module}/{prefix}"
    return tuple(sorted(
        import_path for import_path in import_snapshot()
        if import_path == root or import_path.startswith(f"{root}/")
    ))


def _mask_non_code(text: str) -> str:
    output = list(text)
    index = 0
    while index < len(text):
        if text.startswith("//", index):
            end = text.find("\n", index)
            end = len(text) if end == -1 else end
            for position in range(index, end):
                output[position] = " "
            index = end
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            end = len(text) if end == -1 else end + 2
            for position in range(index, end):
                if output[position] != "\n":
                    output[position] = " "
            index = end
            continue
        character = text[index]
        if character in ('"', "'", "`"):
            quote = character
            index += 1
            while index < len(text):
                if quote != "`" and text[index] == "\\":
                    output[index] = " "
                    if index + 1 < len(text) and output[index + 1] != "\n":
                        output[index + 1] = " "
                    index += 2
                    continue
                if text[index] == quote:
                    break
                if output[index] != "\n":
                    output[index] = " "
                index += 1
            index += 1
            continue
        index += 1
    return "".join(output)


def _strip_comments(text: str) -> str:
    output = list(text)
    index = 0
    while index < len(text):
        if text.startswith("//", index):
            end = text.find("\n", index)
            end = len(text) if end == -1 else end
            for position in range(index, end):
                output[position] = " "
            index = end
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            end = len(text) if end == -1 else end + 2
            for position in range(index, end):
                if output[position] != "\n":
                    output[position] = " "
            index = end
            continue
        if text[index] in ('"', "'", "`"):
            quote = text[index]
            index += 1
            while index < len(text):
                if quote != "`" and text[index] == "\\":
                    index += 2
                    continue
                if text[index] == quote:
                    break
                index += 1
        index += 1
    return "".join(output)


def declared_types(text: str) -> tuple[str, ...]:
    masked = _mask_non_code(text)
    names: list[str] = []
    for match in re.finditer(r"(?m)^[ \t]*type[ \t]+([A-Za-z_][A-Za-z0-9_]*)\b", masked):
        names.append(match.group(1))
    for block in re.finditer(r"(?ms)^[ \t]*type[ \t]*\((.*?)^[ \t]*\)[ \t]*$", masked):
        for line in block.group(1).splitlines():
            match = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\b", line)
            if match:
                names.append(match.group(1))
    return tuple(dict.fromkeys(names))


def declares_type(text: str, name: str) -> bool:
    return name in declared_types(text)


def declare_kind(text: str, name: str) -> Optional[str]:
    masked = _mask_non_code(text)
    pattern = rf"(?m)^[ \t]*type[ \t]+{re.escape(name)}(?:\[[^\]]*\])?[ \t]+(struct|interface)\b"
    match = re.search(pattern, masked)
    if match:
        return match.group(1)
    if re.search(rf"(?m)^[ \t]*type[ \t]+{re.escape(name)}(?:\[[^\]]*\])?[ \t]*=", masked):
        return "alias"
    return None


def type_bodies(text: str) -> dict[str, str]:
    masked = _mask_non_code(text)
    bodies: dict[str, str] = {}
    for match in re.finditer(r"(?m)^[ \t]*type[ \t]+([A-Za-z_][A-Za-z0-9_]*)\b", masked):
        line_end = masked.find("\n", match.end())
        if line_end == -1:
            line_end = len(masked)
        opening = masked.find("{", match.end(), line_end)
        if opening == -1:
            continue
        depth = 0
        closing = -1
        for index in range(opening, len(masked)):
            if masked[index] == "{":
                depth += 1
            elif masked[index] == "}":
                depth -= 1
                if depth == 0:
                    closing = index
                    break
        if closing != -1:
            bodies[match.group(1)] = text[opening + 1:closing]
    return bodies


def func_bodies(text: str) -> tuple[str, ...]:
    masked = _mask_non_code(text)
    bodies: list[str] = []
    for match in re.finditer(r"(?m)^[ \t]*func\b", masked):
        opening = masked.find("{", match.end())
        if opening == -1:
            continue
        depth = 0
        for index in range(opening, len(masked)):
            if masked[index] == "{":
                depth += 1
            elif masked[index] == "}":
                depth -= 1
                if depth == 0:
                    bodies.append(text[opening + 1:index])
                    break
    return tuple(bodies)


def imports_in_file(text: str) -> dict[str, str]:
    masked = _strip_comments(text)
    imports: dict[str, str] = {}

    def add(alias: str, path: str) -> None:
        name = alias or path.rsplit("/", 1)[-1]
        imports[name] = path

    for match in re.finditer(r"\bimport[ \t]+(?:([._A-Za-z][A-Za-z0-9_]*)[ \t]+)?\"([^\"]+)\"", masked):
        add(match.group(1) or "", match.group(2))
    for block in re.finditer(r"\bimport[ \t]*\((.*?)\)", masked, re.DOTALL):
        for line in block.group(1).splitlines():
            match = re.match(r"\s*(?:([._A-Za-z][A-Za-z0-9_]*)\s+)?\"([^\"]+)\"", line)
            if match:
                add(match.group(1) or "", match.group(2))
    return imports


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, max(offset, 0)) + 1


def pascal_case(value: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in re.split(r"[^A-Za-z0-9]+", value) if part)


def aggregate_roots() -> tuple[tuple[str, str, dict[str, str]], ...]:
    roots: list[tuple[str, str, dict[str, str]]] = []
    for path, captures in instances("aggregate", "aggregate"):
        text = read(path)
        bodies = type_bodies(text)
        candidates = [
            name for name in declared_types(text)
            if declare_kind(text, name) == "struct"
            and re.search(r"(?m)^\s*ID\s+\S", bodies.get(name, ""))
        ]
        if not candidates:
            expected = pascal_case(captures.get("slug", ""))
            if declare_kind(text, expected) == "struct":
                candidates = [expected]
            else:
                candidates = [
                    name for name in declared_types(text)
                    if name[:1].isupper()
                    and declare_kind(text, name) == "struct"
                    and not name.endswith(("Error", "Event", "Request", "Response"))
                ][:1]
        if candidates:
            roots.append((path, candidates[0], captures))
    return tuple(roots)
