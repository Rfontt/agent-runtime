"""Shared helpers for the plan knowledge CLIs.

The three read-only commands use this module for the governed-project checks, the
planning layout, git reads, Go package discovery and the artifact inventory. Nothing
here writes to the project.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

EXIT_OK = 0
EXIT_NOT_GOVERNED = 2
EXIT_UNKNOWN_KIND = 3
EXIT_GUIDELINE_MISSING = 4
EXIT_PLANNING_MISSING = 5

PLACEHOLDER_RE = re.compile(r"\{(slug|name|name_snake)\}")
IDENTIFIER = re.compile(r"[A-Za-z_]\w*")


class KnowledgeError(Exception):
    """A contract failure: a stable code, an exit status and a human message."""

    def __init__(self, code: str, exit_code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code
        self.message = message


def emit_error(error: KnowledgeError) -> None:
    print(json.dumps({"error": error.code, "message": error.message}))
    print(error.message, file=sys.stderr)
    raise SystemExit(error.exit_code)


def run_main(main) -> None:
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(EXIT_OK)
    except KnowledgeError as error:
        emit_error(error)


class JsonArgumentParser(argparse.ArgumentParser):
    """ArgumentParser whose failures keep the JSON-on-stdout contract."""

    def error(self, message: str) -> None:
        emit_error(KnowledgeError("USAGE", EXIT_NOT_GOVERNED, message))


def resolve_target(value: str) -> Path:
    return Path(value).expanduser().resolve()


def planning_file(target: Path) -> Path:
    return target / ".agent-runtime" / "planning.json"


def load_planning(target: Path) -> dict:
    path = planning_file(target)
    if not path.is_file():
        raise KnowledgeError(
            "PLANNING_MISSING",
            EXIT_PLANNING_MISSING,
            "{path} is missing; run setup-guidelines {target}".format(
                path=path, target=target
            ),
        )
    try:
        planning = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise KnowledgeError(
            "INVALID_PLANNING",
            EXIT_NOT_GOVERNED,
            "cannot read {path}: {error}".format(path=path, error=error),
        )
    if not isinstance(planning, dict) or not isinstance(planning.get("kinds"), list):
        raise KnowledgeError(
            "INVALID_PLANNING",
            EXIT_NOT_GOVERNED,
            "{path} must contain a kinds array".format(path=path),
        )
    return planning


def run_command(args: Sequence[str], cwd: Path, timeout: int = 120):
    """Run a command and capture text output without a shell."""

    argv = [str(part) for part in args]
    try:
        return subprocess.run(
            argv,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        raise KnowledgeError(
            "COMMAND_NOT_FOUND",
            EXIT_NOT_GOVERNED,
            "command not found: {command}".format(command=argv[0]),
        )
    except OSError as error:
        raise KnowledgeError(
            "COMMAND_NOT_FOUND",
            EXIT_NOT_GOVERNED,
            "cannot run {command}: {error}".format(command=argv[0], error=error),
        )
    except subprocess.TimeoutExpired:
        raise KnowledgeError(
            "COMMAND_TIMEOUT",
            EXIT_NOT_GOVERNED,
            "command timed out: {command}".format(command=" ".join(argv)),
        )


def ensure_governed(target: Path) -> None:
    """Require go.mod, a git repository and the target being its workspace root."""

    if not (target / "go.mod").is_file():
        raise KnowledgeError(
            "NOT_GOVERNED",
            EXIT_NOT_GOVERNED,
            "{target} is not a governed Go project: go.mod is missing".format(
                target=target
            ),
        )
    if not (target / ".git").exists():
        raise KnowledgeError(
            "NOT_GOVERNED",
            EXIT_NOT_GOVERNED,
            "{target} is not a governed project: git metadata is missing".format(
                target=target
            ),
        )
    result = run_command(["git", "rev-parse", "--show-toplevel"], target)
    if result.returncode != 0:
        raise KnowledgeError(
            "NOT_GOVERNED",
            EXIT_NOT_GOVERNED,
            "{target} is not a git workspace: {detail}".format(
                target=target, detail=_last_line(result.stderr)
            ),
        )
    root = Path(result.stdout.strip()).resolve()
    if root != target.resolve():
        raise KnowledgeError(
            "NOT_GOVERNED",
            EXIT_NOT_GOVERNED,
            "{target} is not the workspace root ({root})".format(
                target=target, root=root
            ),
        )


def head_commit(target: Path) -> str:
    result = run_command(["git", "rev-parse", "HEAD"], target)
    if result.returncode != 0:
        raise KnowledgeError(
            "NOT_GOVERNED",
            EXIT_NOT_GOVERNED,
            "cannot resolve HEAD in {target}: {detail}".format(
                target=target, detail=_last_line(result.stderr)
            ),
        )
    return result.stdout.strip()


def head_files(target: Path) -> List[str]:
    result = run_command(
        ["git", "ls-tree", "-r", "--name-only", "-z", "HEAD"], target
    )
    if result.returncode != 0:
        raise KnowledgeError(
            "NOT_GOVERNED",
            EXIT_NOT_GOVERNED,
            "cannot list HEAD in {target}: {detail}".format(
                target=target, detail=_last_line(result.stderr)
            ),
        )
    return sorted(name for name in result.stdout.split("\0") if name)


def generated_at() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def kind_index(planning: dict) -> Dict[str, dict]:
    index: Dict[str, dict] = {}
    for entry in planning.get("kinds", []):
        if isinstance(entry, dict) and isinstance(entry.get("kind"), str):
            index.setdefault(entry["kind"], entry)
    return index


def guideline_relative(entry: dict) -> str:
    return ".agent-runtime/guidelines/{name}".format(name=entry["guideline"])


def guideline_path(target: Path, entry: dict) -> Path:
    return target / guideline_relative(entry)


def guideline_provided(target: Path, entry: dict) -> bool:
    """A kind is provided when its directory carries the entry file the planner reads first."""
    return (guideline_path(target, entry) / "guideline.md").is_file()


def guideline_files(target: Path, entry: dict) -> List[str]:
    """Every file the planner may read for this kind, relative to the kind directory."""
    directory = guideline_path(target, entry)
    if not directory.is_dir():
        return []
    return sorted(
        path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file()
    )


def require_kind(target: Path, planning: dict, kind: str) -> dict:
    entry = kind_index(planning).get(kind)
    if entry is None:
        raise KnowledgeError(
            "UNKNOWN_KIND",
            EXIT_UNKNOWN_KIND,
            "unknown kind: {kind}; known kinds: {known}".format(
                kind=kind, known=", ".join(sorted(kind_index(planning)))
            ),
        )
    if not guideline_provided(target, entry):
        raise KnowledgeError(
            "GUIDELINE_MISSING",
            EXIT_GUIDELINE_MISSING,
            "guideline for {kind} is missing: {path}/guideline.md".format(
                kind=kind, path=guideline_relative(entry)
            ),
        )
    return entry


def match_pattern(pattern: str, path: str) -> Optional[Dict[str, str]]:
    """Match a planning path pattern and return its placeholder values."""

    pieces: List[str] = []
    names: List[str] = []
    position = 0
    for match in PLACEHOLDER_RE.finditer(pattern):
        pieces.append(re.escape(pattern[position : match.start()]))
        pieces.append("([^/]+)")
        names.append(match.group(1))
        position = match.end()
    pieces.append(re.escape(pattern[position:]))
    found = re.fullmatch("".join(pieces), path)
    if found is None:
        return None
    values: Dict[str, str] = {}
    for name, value in zip(names, found.groups()):
        if name in values and values[name] != value:
            return None
        values[name] = value
    return values


def apply_pattern(pattern: str, values: Dict[str, str]) -> str:
    return PLACEHOLDER_RE.sub(
        lambda match: values.get(match.group(1), match.group(0)), pattern
    )


def family(entry: dict) -> List[dict]:
    """The declared files of a kind; one entry per role."""

    roles = entry.get("files")
    if not isinstance(roles, list):
        return []
    return [role for role in roles if isinstance(role, dict)]


def match_role(entry: dict, path: str) -> Optional[str]:
    """Return the role whose path pattern matches a concrete path, if any."""

    for role in family(entry):
        pattern = role.get("path")
        name = role.get("role")
        if isinstance(pattern, str) and isinstance(name, str):
            if match_pattern(pattern, path) is not None:
                return name
    return None


def artifact_entries(planning: dict) -> Iterable[dict]:
    """Yield one artifact entry per (kind, role), before HEAD enrichment."""

    for entry in planning.get("kinds", []):
        if not isinstance(entry, dict) or not isinstance(entry.get("kind"), str):
            continue
        for role in family(entry):
            yield {
                "kind": entry["kind"],
                "role": role.get("role", ""),
                "path": role.get("path", ""),
                "testPath": role.get("testPath", ""),
                "optional": bool(role.get("optional", False)),
            }


def build_artifacts(planning: dict, files: Sequence[str]) -> List[dict]:
    """Inventory every role at HEAD, with one row per (kind, role)."""

    existing = set(files)
    artifacts: List[dict] = []
    for entry in artifact_entries(planning):
        pattern = entry["path"]
        test_pattern = entry["testPath"]
        values_found: List[Dict[str, str]] = []
        for path in files:
            values = match_pattern(pattern, path)
            if values is not None:
                values_found.append(values)
        test_exists = bool(
            test_pattern
            and any(
                apply_pattern(test_pattern, values) in existing
                for values in values_found
            )
        )
        artifacts.append(
            {
                "kind": entry["kind"],
                "role": entry["role"],
                "path": pattern,
                "exists": bool(values_found),
                "testPath": test_pattern,
                "testExists": test_exists,
                "optional": entry["optional"],
            }
        )
    return artifacts


def list_go_packages(target: Path, limit: int = 200) -> Tuple[List[dict], bool]:
    """Walk `go list ./...` and collect exported signatures, never bodies."""

    if shutil.which("go") is None:
        raise KnowledgeError(
            "GO_MISSING",
            EXIT_NOT_GOVERNED,
            "go is not on PATH; install the Go toolchain to index a Go project",
        )
    result = run_command(["go", "list", "-json", "./..."], target, timeout=180)
    if result.returncode != 0:
        raise KnowledgeError(
            "GO_LIST_FAILED",
            EXIT_NOT_GOVERNED,
            "go list ./... failed: {detail}".format(
                detail=_last_line(result.stderr or result.stdout)
            ),
        )

    packages: List[dict] = []
    truncated = False
    for listed in _json_stream(result.stdout):
        go_files = sorted(
            set(listed.get("GoFiles") or []) | set(listed.get("CgoFiles") or [])
        )
        if not go_files:
            continue
        directory = Path(listed.get("Dir") or target)
        opened = go_files[: max(1, limit)]
        if len(go_files) > len(opened):
            truncated = True
        types: List[dict] = []
        funcs: List[dict] = []
        for filename in opened:
            source = read_text(directory / filename)
            if source is None:
                continue
            found_types, found_funcs = extract_signatures(source)
            types.extend(found_types)
            funcs.extend(found_funcs)
        packages.append(
            {
                "name": listed.get("Name", ""),
                "importPath": listed.get("ImportPath", ""),
                "dir": relative_posix(directory, target),
                "types": sorted(
                    _dedupe(types), key=lambda item: (item["name"], item["signature"])
                ),
                "funcs": sorted(
                    _dedupe(funcs), key=lambda item: (item["name"], item["signature"])
                ),
            }
        )
    packages.sort(key=lambda item: item["importPath"])
    return packages, truncated


def relative_posix(path: Path, target: Path) -> str:
    try:
        relative = path.resolve().relative_to(target.resolve())
    except ValueError:
        return path.as_posix()
    return relative.as_posix() or "."


def read_text(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _dedupe(items: Sequence[dict]) -> List[dict]:
    seen = set()
    unique = []
    for item in items:
        key = (item.get("name"), item.get("signature"))
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _last_line(text: str) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[-1] if lines else "unknown error"


def _json_stream(text: str) -> Iterable[dict]:
    decoder = json.JSONDecoder()
    position = 0
    while position < len(text):
        while position < len(text) and text[position].isspace():
            position += 1
        if position >= len(text):
            break
        value, position = decoder.raw_decode(text, position)
        if isinstance(value, dict):
            yield value


def extract_signatures(source: str) -> Tuple[List[dict], List[dict]]:
    types: List[dict] = []
    funcs: List[dict] = []
    for block in _declaration_blocks(source):
        if block.startswith("type "):
            parsed = _parse_type(block)
            if parsed is not None:
                types.append(parsed)
        elif block.startswith("func "):
            parsed = _parse_func(block)
            if parsed is not None:
                funcs.append(parsed)
    return types, funcs


def _declaration_blocks(source: str) -> List[str]:
    blocks: List[str] = []
    index = 0
    parens = brackets = braces = 0
    while index < len(source):
        if source.startswith("//", index) or source.startswith("/*", index):
            index = _skip_comment(source, index)
            continue
        char = source[index]
        if char in "\"'`":
            index = _skip_string(source, index)
            continue
        if char == "(":
            parens += 1
        elif char == ")":
            parens = max(0, parens - 1)
        elif char == "[":
            brackets += 1
        elif char == "]":
            brackets = max(0, brackets - 1)
        elif char == "{":
            braces += 1
        elif char == "}":
            braces = max(0, braces - 1)
        elif parens == 0 and brackets == 0 and braces == 0:
            if _word_at(source, index, "type"):
                entries, index = _read_type_decl(source, index)
                blocks.extend(entries)
                continue
            if _word_at(source, index, "func"):
                block, index = _read_func_decl(source, index)
                if block:
                    blocks.append(block)
                continue
        index += 1
    return blocks


def _read_type_decl(source: str, index: int) -> Tuple[List[str], int]:
    position = _skip_space_and_comments(source, index + len("type"))
    if position < len(source) and source[position] == "(":
        close = _find_matching(source, position, "(", ")")
        if close < 0:
            close = len(source)
        body = _remove_comments(source[position + 1 : close])
        entries = [
            "type " + part.strip()
            for part in _split_top_level(body)
            if part.strip()
        ]
        return entries, close + 1
    end = _declaration_end(source, position)
    block = _remove_comments(source[index:end]).strip()
    return ([block] if block else []), end


def _read_func_decl(source: str, index: int) -> Tuple[str, int]:
    position = index + len("func")
    parens = brackets = 0
    closed_type_literal = False
    while position < len(source):
        if source.startswith("//", position) or source.startswith("/*", position):
            position = _skip_comment(source, position)
            continue
        char = source[position]
        if char in "\"'`":
            position = _skip_string(source, position)
            continue
        if char == "(":
            parens += 1
            closed_type_literal = False
        elif char == ")":
            parens = max(0, parens - 1)
        elif char == "[":
            brackets += 1
            closed_type_literal = False
        elif char == "]":
            brackets = max(0, brackets - 1)
        elif parens == 0 and brackets == 0:
            if char == "{":
                if not closed_type_literal:
                    previous = _previous_identifier(source, position)
                else:
                    previous = ""
                if previous in ("struct", "interface"):
                    close = _find_matching(source, position, "{", "}")
                    position = len(source) if close < 0 else close + 1
                    closed_type_literal = True
                    continue
                block = _remove_comments(source[index:position]).strip()
                close = _find_matching(source, position, "{", "}")
                return block, len(source) if close < 0 else close + 1
            if char in "\n;":
                block = _remove_comments(source[index:position]).strip()
                return block, position + 1
        if not char.isspace():
            closed_type_literal = False
        position += 1
    return _remove_comments(source[index:]).strip(), len(source)


def _parse_type(block: str) -> Optional[dict]:
    match = re.match(r"^type\s+([A-Za-z_]\w*)([\s\S]*)$", block)
    if match is None:
        return None
    name = match.group(1)
    if not name[:1].isupper():
        return None
    tail = match.group(2).strip()
    params = ""
    if tail.startswith("["):
        close = _find_matching(tail, 0, "[", "]")
        if close >= 0:
            params = tail[: close + 1]
            tail = tail[close + 1 :].strip()
    if tail.startswith("struct") or tail.startswith("interface"):
        keyword = "struct" if tail.startswith("struct") else "interface"
        brace = tail.find("{")
        if brace >= 0:
            close = _find_matching(tail, brace, "{", "}")
            body = tail[brace + 1 : close if close >= 0 else len(tail)]
            fields = [_normalize_ws(field) for field in _split_top_level(body)]
            fields = [field for field in fields if field]
            formatted = (
                "{keyword} {{ {fields} }}".format(
                    keyword=keyword, fields="; ".join(fields)
                )
                if fields
                else "{keyword} {{}}".format(keyword=keyword)
            )
        else:
            formatted = _normalize_ws(tail)
        kind = keyword
    else:
        kind = "alias" if tail.startswith("=") else "named"
        formatted = _normalize_ws(tail)
    signature = _normalize_ws(
        "type {name}{params} {tail}".format(
            name=name, params=params, tail=formatted
        )
    )
    return {"name": name, "kind": kind, "signature": signature}


def _parse_func(block: str) -> Optional[dict]:
    match = re.match(r"^func\s*(?:\(([\s\S]*?)\)\s*)?([A-Za-z_]\w*)", block)
    if match is None:
        return None
    receiver = match.group(1)
    name = match.group(2)
    if not name[:1].isupper():
        return None
    exported_name = name
    if receiver is not None:
        cleaned = re.sub(r"\[[^\]]*\]", "", receiver)
        identifiers = IDENTIFIER.findall(cleaned)
        receiver_type = identifiers[-1] if identifiers else ""
        if receiver_type:
            exported_name = receiver_type + "." + name
    return {"name": exported_name, "signature": _tidy_signature(block)}


def _tidy_signature(signature: str) -> str:
    tidied = _normalize_ws(signature)
    tidied = re.sub(r"([\(\[])\s+", r"\1", tidied)
    tidied = re.sub(r"\s+([\)\]])", r"\1", tidied)
    tidied = re.sub(r"\s*,\s*", ", ", tidied)
    tidied = re.sub(r",\s*([\)\]])", r"\1", tidied)
    return tidied.strip()


def _word_at(source: str, index: int, word: str) -> bool:
    if not source.startswith(word, index):
        return False
    before = source[index - 1] if index > 0 else ""
    after_index = index + len(word)
    after = source[after_index] if after_index < len(source) else ""
    return not _identifier_char(before) and not _identifier_char(after)


def _identifier_char(char: str) -> bool:
    return bool(char) and (char.isalnum() or char == "_")


def _previous_identifier(source: str, index: int) -> str:
    position = index - 1
    while position >= 0 and source[position].isspace():
        position -= 1
    end = position + 1
    while position >= 0 and _identifier_char(source[position]):
        position -= 1
    return source[position + 1 : end]


def _skip_space_and_comments(source: str, index: int) -> int:
    while index < len(source):
        if source[index].isspace():
            index += 1
        elif source.startswith("//", index) or source.startswith("/*", index):
            index = _skip_comment(source, index)
        else:
            break
    return index


def _skip_comment(source: str, index: int) -> int:
    if source.startswith("//", index):
        newline = source.find("\n", index + 2)
        return len(source) if newline < 0 else newline + 1
    end = source.find("*/", index + 2)
    return len(source) if end < 0 else end + 2


def _skip_string(source: str, index: int) -> int:
    quote = source[index]
    position = index + 1
    while position < len(source):
        char = source[position]
        if quote != "`" and char == "\\":
            position += 2
            continue
        if char == quote:
            return position + 1
        position += 1
    return position


def _find_matching(source: str, index: int, opening: str, closing: str) -> int:
    depth = 0
    position = index
    while position < len(source):
        if source.startswith("//", position) or source.startswith("/*", position):
            position = _skip_comment(source, position)
            continue
        char = source[position]
        if char in "\"'`":
            position = _skip_string(source, position)
            continue
        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return position
        position += 1
    return -1


def _remove_comments(source: str) -> str:
    output: List[str] = []
    position = 0
    while position < len(source):
        if source.startswith("//", position) or source.startswith("/*", position):
            if source.startswith("//", position):
                output.append("\n")
            else:
                output.append(" ")
            position = _skip_comment(source, position)
            continue
        char = source[position]
        if char in "\"'`":
            end = _skip_string(source, position)
            output.append(source[position:end])
            position = end
            continue
        output.append(char)
        position += 1
    return "".join(output)


def _normalize_ws(source: str) -> str:
    output: List[str] = []
    pending_space = False
    position = 0
    while position < len(source):
        char = source[position]
        if char in "\"'`":
            if pending_space and output:
                output.append(" ")
            pending_space = False
            end = _skip_string(source, position)
            output.append(source[position:end])
            position = end
            continue
        if char.isspace():
            pending_space = True
            position += 1
            continue
        if pending_space and output:
            output.append(" ")
        pending_space = False
        output.append(char)
        position += 1
    return "".join(output).strip()


def _split_top_level(source: str) -> List[str]:
    parts: List[str] = []
    start = 0
    position = 0
    parens = brackets = braces = 0
    while position < len(source):
        if source.startswith("//", position) or source.startswith("/*", position):
            position = _skip_comment(source, position)
            continue
        char = source[position]
        if char in "\"'`":
            position = _skip_string(source, position)
            continue
        if char == "(":
            parens += 1
        elif char == ")":
            parens = max(0, parens - 1)
        elif char == "[":
            brackets += 1
        elif char == "]":
            brackets = max(0, brackets - 1)
        elif char == "{":
            braces += 1
        elif char == "}":
            braces = max(0, braces - 1)
        elif char in "\n;" and parens == 0 and brackets == 0 and braces == 0:
            part = source[start:position].strip()
            if part:
                parts.append(part)
            start = position + 1
        position += 1
    tail = source[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def _declaration_end(source: str, index: int) -> int:
    parens = brackets = braces = 0
    position = index
    while position < len(source):
        if source.startswith("//", position) or source.startswith("/*", position):
            position = _skip_comment(source, position)
            continue
        char = source[position]
        if char in "\"'`":
            position = _skip_string(source, position)
            continue
        if char == "(":
            parens += 1
        elif char == ")":
            parens = max(0, parens - 1)
        elif char == "[":
            brackets += 1
        elif char == "]":
            brackets = max(0, brackets - 1)
        elif char == "{":
            braces += 1
        elif char == "}":
            braces = max(0, braces - 1)
        elif char in "\n;" and parens == 0 and brackets == 0 and braces == 0:
            return position
        position += 1
    return len(source)
