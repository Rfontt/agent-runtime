from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


SKIP_DIRECTORIES = {".git", ".agent-runtime", "node_modules", "vendor"}


def walk(root: Path) -> Tuple[str, ...]:
    paths: List[str] = []
    for current, directories, files in os.walk(root):
        directories[:] = sorted(name for name in directories if name not in SKIP_DIRECTORIES)
        for name in sorted(files):
            paths.append(Path(current, name).relative_to(root).as_posix())
    return tuple(sorted(paths))


def files_with(root: Path, suffix: str) -> Tuple[str, ...]:
    return tuple(path for path in walk(root) if path.endswith(suffix))


def go_files(root: Path) -> Tuple[str, ...]:
    return files_with(root, ".go")


def read(root: Path, relative: str) -> str:
    return (root / relative).read_text(encoding="utf-8")


def package_name(text: str) -> Optional[str]:
    match = re.search(r"(?m)^\s*package\s+([A-Za-z_][A-Za-z0-9_]*)", mask(text))
    return match.group(1) if match else None


def mask(text: str) -> str:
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


def strip_comments(text: str) -> str:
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


def imports(text: str) -> Dict[str, str]:
    cleaned = strip_comments(text)
    found: Dict[str, str] = {}

    def add(alias: str, path: str) -> None:
        found[alias or path.rsplit("/", 1)[-1]] = path

    for match in re.finditer(r"\bimport[ \t]+(?:([._A-Za-z][A-Za-z0-9_]*)[ \t]+)?\"([^\"]+)\"", cleaned):
        add(match.group(1) or "", match.group(2))
    for block in re.finditer(r"\bimport[ \t]*\((.*?)\)", cleaned, re.DOTALL):
        original = text[block.start(1):block.end(1)]
        for line in original.splitlines():
            match = re.match(r"\s*(?:([._A-Za-z][A-Za-z0-9_]*)\s+)?\"([^\"]+)\"", line)
            if match:
                add(match.group(1) or "", match.group(2))
    return found


def declared_types(text: str) -> Tuple[str, ...]:
    cleaned = mask(text)
    names: List[str] = []
    for match in re.finditer(r"(?m)^[ \t]*type[ \t]+([A-Za-z_][A-Za-z0-9_]*)\b", cleaned):
        names.append(match.group(1))
    for block in re.finditer(r"(?ms)^[ \t]*type[ \t]*\((.*?)^[ \t]*\)[ \t]*$", cleaned):
        for line in block.group(1).splitlines():
            match = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\b", line)
            if match:
                names.append(match.group(1))
    return tuple(dict.fromkeys(names))


def type_bodies(text: str) -> Dict[str, str]:
    cleaned = mask(text)
    bodies: Dict[str, str] = {}
    for match in re.finditer(r"(?m)^[ \t]*type[ \t]+([A-Za-z_][A-Za-z0-9_]*)\b", cleaned):
        line_end = cleaned.find("\n", match.end())
        if line_end == -1:
            line_end = len(cleaned)
        opening = cleaned.find("{", match.end(), line_end)
        if opening == -1:
            continue
        depth = 0
        closing = -1
        for index in range(opening, len(cleaned)):
            if cleaned[index] == "{":
                depth += 1
            elif cleaned[index] == "}":
                depth -= 1
                if depth == 0:
                    closing = index
                    break
        if closing != -1:
            bodies[match.group(1)] = text[opening + 1:closing]
    return bodies


def type_is_struct(text: str, name: str) -> bool:
    return re.search(
        rf"(?m)^[ \t]*type[ \t]+{re.escape(name)}(?:\[[^\]]*\])?[ \t]+struct\b",
        mask(text),
    ) is not None


def type_is_interface(text: str, name: str) -> bool:
    return re.search(
        rf"(?m)^[ \t]*type[ \t]+{re.escape(name)}(?:\[[^\]]*\])?[ \t]+interface\b",
        mask(text),
    ) is not None


def type_alias_target(text: str, name: str) -> Optional[str]:
    match = re.search(
        rf"(?m)^[ \t]*type[ \t]+{re.escape(name)}(?:\[[^\]]*\])?[ \t]*=?[ \t]*([^\n]+)",
        mask(text),
    )
    return match.group(1).strip() if match else None


def struct_fields(text: str, name: str) -> List[Tuple[str, str, str]]:
    body = type_bodies(text).get(name, "")
    fields: List[Tuple[str, str, str]] = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "/*", "*")):
            continue
        match = re.match(
            r"^([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)\s+([^\s`]+)\s*(`[^`]*`)?",
            stripped,
        )
        if match is None:
            continue
        tag = match.group(3) or ""
        for field_name in re.split(r"\s*,\s*", match.group(1)):
            fields.append((field_name, match.group(2), tag))
    return fields


def _matching_close(text: str, opening: int) -> int:
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    return -1


def functions(text: str) -> List[dict]:
    cleaned = mask(text)
    found: List[dict] = []
    pattern = re.compile(
        r"(?m)^[ \t]*func[ \t]+(?:\((?P<receiver>[^)]*)\)[ \t]+)?"
        r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)[ \t]*(?P<params>\([^)]*\))(?P<returns>[^{]*)"
    )
    for match in pattern.finditer(cleaned):
        opening = cleaned.find("{", match.end())
        if opening == -1:
            continue
        closing = _matching_close(cleaned, opening)
        if closing == -1:
            continue
        receiver = (match.group("receiver") or "").strip()
        receiver_type = None
        receiver_name = None
        receiver_pointer = False
        if receiver:
            receiver_pointer = "*" in receiver
            receiver_parts = receiver.replace("*", " ").split()
            receiver_name = receiver_parts[0] if receiver_parts else None
            receiver_type = receiver_parts[-1] if receiver_parts else None
        found.append({
            "name": match.group("name"),
            "receiver": receiver_type,
            "receiver_name": receiver_name,
            "receiver_pointer": receiver_pointer,
            "params": match.group("params"),
            "returns": match.group("returns").strip(),
            "body": text[opening + 1:closing],
            "masked_body": cleaned[opening + 1:closing],
            "start": match.start(),
            "line": text.count("\n", 0, match.start()) + 1,
        })
    return found


def split_params(params: str) -> List[str]:
    inner = params.strip()[1:-1].strip()
    if not inner:
        return []
    result: List[str] = []
    depth = 0
    start = 0
    for index, character in enumerate(inner):
        if character in "([{<":
            depth += 1
        elif character in ")]}>":
            depth -= 1
        elif character == "," and depth == 0:
            result.append(inner[start:index].strip())
            start = index + 1
    result.append(inner[start:].strip())
    return tuple(part for part in result if part)


def param_type(param: str) -> str:
    parts = param.split()
    return parts[-1] if parts else ""


def pascal_case(value: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in re.split(r"[^A-Za-z0-9]+", value) if part)


def snake_case(value: str) -> str:
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", value)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, max(offset, 0)) + 1


def aggregate_roots(root: Path) -> List[dict]:
    roots: List[dict] = []
    for path in go_files(root):
        if path.endswith("_test.go"):
            continue
        match = re.fullmatch(r"internal/domain/([^/]+)/[^/]+\.go", path)
        if match is None:
            continue
        slug = match.group(1)
        expected = pascal_case(slug)
        text = read(root, path)
        if expected not in declared_types(text) or not type_is_struct(text, expected):
            continue
        roots.append({"path": path, "slug": slug, "name": expected, "text": text})
    return roots


def aggregate_package_files(root: Path, slug: str) -> Tuple[str, ...]:
    prefix = f"internal/domain/{slug}/"
    return tuple(
        path for path in go_files(root)
        if path.startswith(prefix) and not path.endswith("_test.go") and "/" not in path[len(prefix):]
    )


def production_go_files(root: Path) -> Tuple[str, ...]:
    return tuple(path for path in go_files(root) if not path.endswith("_test.go"))


def test_go_files(root: Path) -> Tuple[str, ...]:
    return tuple(path for path in go_files(root) if path.endswith("_test.go"))


def result(rule_id: str, violations: Sequence[str]) -> List[Tuple[str, str, str]]:
    if violations:
        return [(rule_id, "fail", violations[0])]
    return [(rule_id, "pass", "ok")]


def find_type(root: Path, name: str, directories: Iterable[str]) -> Optional[Tuple[str, str]]:
    prefixes = tuple(directories)
    for path in production_go_files(root):
        if not path.startswith(prefixes):
            continue
        text = read(root, path)
        if name in declared_types(text):
            return path, text
    return None


def matching_files(root: Path, pattern: str) -> Tuple[Tuple[str, str], ...]:
    expression = re.compile(pattern)
    return tuple((path, read(root, path)) for path in go_files(root) if expression.fullmatch(path))


def has_pattern(text: str, pattern: str) -> bool:
    return re.search(pattern, mask(text), re.MULTILINE) is not None

