#!/usr/bin/env python3
"""Find the closest existing instances of a planning kind or of a pattern."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from plan_knowledge import (  # noqa: E402
    EXIT_NOT_GOVERNED,
    EXIT_UNKNOWN_KIND,
    JsonArgumentParser,
    KnowledgeError,
    ensure_governed,
    family,
    head_files,
    load_planning,
    match_pattern,
    match_role,
    read_text,
    require_kind,
    resolve_target,
    run_main,
)

ROUTE_CALL = re.compile(
    r"(?:\b|\.)(?:HandleFunc|Handle|Get|Post|Put|Patch|Delete|Options|Head|Route|Mount)\s*\(",
    re.IGNORECASE,
)


def parse_args() -> argparse.Namespace:
    parser = JsonArgumentParser(
        description="Show how an edit of a kind is done in this project."
    )
    parser.add_argument("--target", required=True, help="project root")
    parser.add_argument("--kind", required=True, help="planning kind")
    parser.add_argument("--role", help="narrow the search to one role of the kind family")
    parser.add_argument("--path", help="search only this file")
    parser.add_argument("--pattern", help="regular expression inside a file")
    parser.add_argument("--max", type=int, default=5, help="maximum results (default 5)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    target = resolve_target(args.target)
    planning = load_planning(target)
    ensure_governed(target)
    entry = require_kind(target, planning, args.kind)
    roles = _selected_roles(entry, args.role)

    files = head_files(target)
    pattern = None
    if args.pattern:
        try:
            pattern = re.compile(args.pattern)
        except re.error as error:
            raise KnowledgeError(
                "INVALID_PATTERN",
                EXIT_NOT_GOVERNED,
                "invalid regular expression: {error}".format(error=error),
            )

    results: List[dict] = []
    if args.path:
        relative = _relative_to_target(target, args.path)
        if relative is None:
            print(
                "find-examples: {path} is outside the target".format(path=args.path),
                file=sys.stderr,
            )
        else:
            role = match_role(entry, relative)
            if role is None:
                print(
                    "find-examples: {path} is not in the {kind} family".format(
                        path=relative, kind=entry["kind"]
                    ),
                    file=sys.stderr,
                )
            elif args.role and role != args.role:
                print(
                    "find-examples: {path} has role {role}, not {wanted}".format(
                        path=relative, role=role, wanted=args.role
                    ),
                    file=sys.stderr,
                )
            elif read_text(target / relative) is None:
                print(
                    "find-examples: {path} does not exist".format(path=relative),
                    file=sys.stderr,
                )
            elif pattern is not None:
                results = _pattern_results(
                    target, entry["kind"], [(role, relative)], pattern, 1.0
                )
            else:
                results = _kind_results(
                    target, entry, [(role, relative)], forced_score=1.0
                )
    else:
        candidates = _family_files(entry, roles, files)
        if pattern is not None:
            results = _pattern_results(target, entry["kind"], candidates, pattern, 0.9)
        else:
            results = _kind_results(target, entry, candidates)

    results = _dedupe_results(results)
    results.sort(key=lambda item: (-item["score"], item["path"], item["anchor"]))
    results = results[: max(0, args.max)]
    print(json.dumps(results, indent=2, ensure_ascii=False))
    print(
        "find-examples: {count} result(s) for {kind}".format(
            count=len(results), kind=args.kind
        ),
        file=sys.stderr,
    )


def _selected_roles(entry: dict, wanted: Optional[str]) -> List[dict]:
    roles = family(entry)
    if wanted is None:
        return roles
    for role in roles:
        if role.get("role") == wanted:
            return [role]
    raise KnowledgeError(
        "UNKNOWN_ROLE",
        EXIT_UNKNOWN_KIND,
        "unknown role: {wanted}; roles of {kind}: {known}".format(
            wanted=wanted,
            kind=entry["kind"],
            known=", ".join(role.get("role", "") for role in roles),
        ),
    )


def _relative_to_target(target: Path, value: str) -> Optional[str]:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = target / candidate
    candidate = candidate.resolve()
    try:
        return candidate.relative_to(target).as_posix()
    except ValueError:
        return None


def _family_files(
    entry: dict, roles: Sequence[dict], files: Sequence[str]
) -> List[Tuple[str, str]]:
    candidates: List[Tuple[str, str]] = []
    claimed = set()
    for role in roles:
        name = role.get("role", "")
        pattern = role.get("path", "")
        if not isinstance(name, str) or not isinstance(pattern, str):
            continue
        for path in files:
            if path in claimed:
                continue
            if match_pattern(pattern, path) is not None:
                candidates.append((name, path))
                claimed.add(path)
    return sorted(candidates, key=lambda item: (item[1], item[0]))


def _pattern_results(
    target: Path,
    kind: str,
    candidates: Sequence[Tuple[str, str]],
    pattern: "re.Pattern[str]",
    score: float,
) -> List[dict]:
    results: List[dict] = []
    for role, path in candidates:
        source = read_text(target / path)
        if source is None:
            continue
        lines = source.splitlines()
        for index, line in enumerate(lines):
            if pattern.search(line):
                results.append(
                    _result(
                        kind,
                        role,
                        path,
                        lines,
                        index,
                        score,
                        "pattern {pattern} matched in {path}".format(
                            pattern=pattern.pattern, path=path
                        ),
                    )
                )
    return results


def _kind_results(
    target: Path,
    entry: dict,
    candidates: Sequence[Tuple[str, str]],
    forced_score: Optional[float] = None,
) -> List[dict]:
    kind = entry["kind"]
    results: List[dict] = []
    for role, path in candidates:
        source = read_text(target / path)
        if source is None:
            continue
        lines = source.splitlines()
        if kind == "http-endpoint" and role == "router":
            for index, line in enumerate(lines):
                if _is_route_registration(line):
                    results.append(
                        _result(
                            kind,
                            role,
                            path,
                            lines,
                            index,
                            forced_score if forced_score is not None else 0.98,
                            "route registration, same kind, adapter layer",
                        )
                    )
            continue
        anchor = _generic_anchor(lines, kind, role)
        if anchor is None:
            continue
        index, declaration = anchor
        results.append(
            _result(
                kind,
                role,
                path,
                lines,
                index,
                forced_score
                if forced_score is not None
                else (0.9 if declaration else 0.75),
                "same kind, {shape} in {path}".format(
                    shape="declaration" if declaration else "file", path=path
                ),
            )
        )
    return results


def _is_route_registration(line: str) -> bool:
    stripped = line.strip()
    if stripped.startswith(("func ", "//", "/*", "*")):
        return False
    if ROUTE_CALL.search(line) is None:
        return False
    return '"' in line or "`" in line


def _generic_anchor(lines: Sequence[str], kind: str, role: str) -> Optional[tuple]:
    patterns = _anchor_patterns(kind, role)
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "/*", "*")):
            continue
        if any(re.search(pattern, line) is not None for pattern in patterns):
            return index, True
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith(("package ", "import ", "//", "/*", "*")):
            continue
        return index, False
    return None


def _anchor_patterns(kind: str, role: str) -> List[str]:
    if role in ("request", "response", "dto"):
        return [r"^\s*type\s+[A-Z]\w*", r"^\s*func\s+New[A-Z]\w*"]
    if role == "handler":
        return [
            r"^\s*type\s+[A-Z]\w*",
            r"^\s*func\s+New[A-Z]\w*",
            r"^\s*func\s+\(.*\)\s+[A-Z]\w*",
        ]
    if "aggregate" in kind or role == "aggregate":
        return [
            r"^\s*type\s+[A-Z]\w*\s+struct\b",
            r"^\s*func\s+New[A-Z]\w*",
            r"^\s*func\s+\(.*\)\s+[A-Z]\w*",
        ]
    if "command" in kind or "query" in kind:
        return [
            r"^\s*type\s+[A-Z]\w*(?:Command|Query|Handler)\b",
            r"^\s*func\s+New[A-Z]\w*",
            r"^\s*func\s+\(.*\)\s+Handle\b",
        ]
    if "test" in kind or "test" in role:
        return [r"^\s*func\s+Test", r"^\s*func\s+Benchmark"]
    if "endpoint" in kind:
        return [r"^\s*func\s+New[A-Z]\w*", r"^\s*func\s+\(.*\)\s+[A-Z]\w*"]
    return [r"^\s*(?:type|func|const|var)\s+[A-Z]"]


def _result(
    kind: str,
    role: str,
    path: str,
    lines: Sequence[str],
    index: int,
    score: float,
    why: str,
) -> dict:
    return {
        "kind": kind,
        "role": role,
        "path": path,
        "anchor": lines[index].strip(),
        "snippet": _snippet(lines, index),
        "score": round(score, 2),
        "why": why,
    }


def _snippet(lines: Sequence[str], index: int) -> str:
    start = max(0, index - 4)
    end = min(len(lines), start + 12)
    if index >= end:
        start = max(0, index - 11)
        end = index + 1
    return "\n".join(lines[start:end])


def _dedupe_results(results: Sequence[dict]) -> List[dict]:
    seen = set()
    unique: List[dict] = []
    for result in results:
        key = (result["role"], result["path"], result["anchor"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(result)
    return unique


if __name__ == "__main__":
    run_main(main)
