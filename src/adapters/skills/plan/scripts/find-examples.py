#!/usr/bin/env python3
"""Find the closest existing instances of a planning kind or of a pattern."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Optional, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from plan_knowledge import (  # noqa: E402
    EXIT_NOT_GOVERNED,
    JsonArgumentParser,
    KnowledgeError,
    ensure_governed,
    head_files,
    load_planning,
    match_pattern,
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
            print("find-examples: {path} is outside the target".format(path=args.path), file=sys.stderr)
        elif read_text(target / relative) is None:
            print("find-examples: {path} does not exist".format(path=relative), file=sys.stderr)
        elif pattern is not None:
            results = _pattern_results(target, entry["kind"], [relative], pattern, 1.0)
        else:
            results = _kind_results(target, entry, [relative], forced_score=1.0)
    else:
        candidates = _candidate_files(entry, files)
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


def _relative_to_target(target: Path, value: str) -> Optional[str]:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = target / candidate
    candidate = candidate.resolve()
    try:
        return candidate.relative_to(target).as_posix()
    except ValueError:
        return None


def _candidate_files(entry: dict, files: Sequence[str]) -> List[str]:
    pattern = entry.get("path", "")
    matching = [path for path in files if match_pattern(pattern, path) is not None]
    candidates = set(matching)
    if entry.get("kind") == "http-endpoint":
        for path in files:
            if not path.endswith(".go") or path.endswith("_test.go"):
                continue
            if path.startswith(("internal/adapters/", "internal/infra/", "cmd/")):
                candidates.add(path)
            elif re.search(r"(?:router|routes|server|handler)", Path(path).stem, re.I):
                candidates.add(path)
    return sorted(candidates)


def _pattern_results(
    target: Path, kind: str, paths: Sequence[str], pattern: "re.Pattern[str]", score: float
) -> List[dict]:
    results: List[dict] = []
    for path in paths:
        source = read_text(target / path)
        if source is None:
            continue
        lines = source.splitlines()
        for index, line in enumerate(lines):
            if pattern.search(line):
                results.append(
                    _result(
                        kind,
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
    target: Path, entry: dict, paths: Sequence[str], forced_score: Optional[float] = None
) -> List[dict]:
    kind = entry["kind"]
    results: List[dict] = []
    for path in paths:
        source = read_text(target / path)
        if source is None:
            continue
        lines = source.splitlines()
        if kind == "http-endpoint":
            for index, line in enumerate(lines):
                if _is_route_registration(line):
                    results.append(
                        _result(
                            kind,
                            path,
                            lines,
                            index,
                            forced_score if forced_score is not None else 0.98,
                            "route registration, same kind, adapter layer",
                        )
                    )
            continue
        anchor = _generic_anchor(lines, kind)
        if anchor is None:
            continue
        index, declaration = anchor
        results.append(
            _result(
                kind,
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


def _generic_anchor(lines: Sequence[str], kind: str) -> Optional[tuple]:
    patterns = _anchor_patterns(kind)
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


def _anchor_patterns(kind: str) -> List[str]:
    if "aggregate" in kind:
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
    if "test" in kind:
        return [r"^\s*func\s+Test", r"^\s*func\s+Benchmark"]
    if "endpoint" in kind:
        return [r"^\s*func\s+New[A-Z]\w*", r"^\s*func\s+\(.*\)\s+[A-Z]\w*"]
    return [r"^\s*(?:type|func|const|var)\s+[A-Z]"]


def _result(
    kind: str, path: str, lines: Sequence[str], index: int, score: float, why: str
) -> dict:
    return {
        "kind": kind,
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
        key = (result["path"], result["anchor"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(result)
    return unique


if __name__ == "__main__":
    run_main(main)
