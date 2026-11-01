#!/usr/bin/env python3
"""Validate governed artifact guidelines against the planning layout."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable, Optional, Sequence

ROOT = Path(__file__).resolve().parents[5]
REQUIRED_SECTIONS = (
    "When to use",
    "Where it lives",
    "Shape",
    "Rules",
    "Example",
    "Anti-patterns",
    "Test shape",
)
RULE_TOKEN = re.compile(r"(?<![A-Za-z0-9-])RULE-[A-Za-z0-9-]+")
PATH_TOKEN = re.compile(
    r"(?<![\w./-])((?:[\w.{}<>-]+/)+[\w.{}<>-]+\.(?:go|md|json|sql|ya?ml|tmpl))(?![\w.-])"
)
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$", re.MULTILINE)
SECTION = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guidelines", nargs="*", help="Guideline files to check")
    parser.add_argument(
        "--target",
        default=str(ROOT),
        help="Governed project root (default: this repository root)",
    )
    return parser.parse_args(argv)


def read_planning(target: Path) -> tuple[Optional[dict], list[str]]:
    path = target / ".agent-runtime" / "planning.json"
    if not path.is_file():
        return None, [f"{path}: missing planning.json"]
    try:
        planning = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return None, [f"{path}: invalid planning.json: {error}"]
    if not isinstance(planning, dict) or not isinstance(planning.get("kinds"), list):
        return None, [f"{path}: planning.json must contain a kinds array"]
    violations = []
    seen = set()
    for index, entry in enumerate(planning["kinds"]):
        if not isinstance(entry, dict):
            violations.append(f"{path}: kinds[{index}] must be an object")
            continue
        missing = [key for key in ("kind", "layer", "path", "guideline") if not entry.get(key)]
        if missing:
            violations.append(f"{path}: kinds[{index}] missing {', '.join(missing)}")
            continue
        kind = entry["kind"]
        if kind in seen:
            violations.append(f"{path}: duplicate kind {kind}")
        seen.add(kind)
        if entry["guideline"] != f"{kind}.md":
            violations.append(f"{path}: kind {kind} must name {kind}.md as its guideline")
    return planning, violations


def section_content(text: str) -> tuple[dict[str, str], list[str]]:
    matches = list(SECTION.finditer(text))
    sections = {}
    duplicates = []
    for index, match in enumerate(matches):
        name = match.group(1).strip()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        if name in sections:
            duplicates.append(name)
        sections[name] = text[match.end():end]
    return sections, duplicates


def first_heading(text: str) -> Optional[str]:
    match = HEADING.search(text)
    if match is None or len(match.group(1)) != 1:
        return None
    return match.group(2).strip()


def fenced_blocks(content: str) -> list[tuple[str, str]]:
    blocks = []
    language = ""
    code = []
    active = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            if active:
                blocks.append((language, "\n".join(code)))
                code = []
                active = False
            else:
                language = stripped[3:].strip()
                active = True
            continue
        if active:
            code.append(line)
    if active:
        blocks.append((language, "\n".join(code)))
    return blocks


def shape_body_lines(content: str) -> list[str]:
    violations = []
    for language, block in fenced_blocks(content):
        if language and language not in {"go", "golang"}:
            continue
        lines = block.splitlines()
        for index, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue
            if re.match(r"^func\b", stripped):
                next_line = next((item.strip() for item in lines[index + 1:] if item.strip()), "")
                signature = re.sub(r"\{[A-Za-z_][A-Za-z0-9_]*\}", "", stripped)
                if "{" in signature or next_line == "{":
                    violations.append(stripped)
                    continue
            if re.match(r"^(return|if|for|switch|select|defer|go|panic)\b", stripped):
                violations.append(stripped)
                continue
            if ":=" in stripped:
                violations.append(stripped)
    return violations


def expected_rule_prefix(kind: str) -> str:
    return f"RULE-{kind.upper()}-"


def rule_violations(text: str, kind: str) -> list[str]:
    violations = []
    seen = set()
    prefix = expected_rule_prefix(kind)
    tokens = RULE_TOKEN.findall(text)
    if not tokens:
        violations.append(f"missing a rule id with prefix {prefix}")
    for token in tokens:
        suffix = token[len(prefix):] if token.startswith(prefix) else ""
        if not token.startswith(prefix) or re.fullmatch(r"\d{2}", suffix) is None:
            violations.append(f"malformed rule id {token}; expected {prefix}NN")
        if token in seen:
            violations.append(f"duplicate rule id {token}")
        seen.add(token)
    return violations


def path_regex(pattern: str) -> re.Pattern[str]:
    placeholders = {
        "{slug}": r"[a-z0-9]+(?:-[a-z0-9]+)*",
        "{name_snake}": r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",
        "{name}": r"[A-Z][A-Za-z0-9]*",
    }
    parts = re.split(r"(\{slug\}|\{name_snake\}|\{name\})", pattern)
    expression = []
    for part in parts:
        expression.append(placeholders.get(part, re.escape(part)))
    return re.compile("".join(expression))


def named_paths(text: str) -> set[str]:
    return {match.group(1) for match in PATH_TOKEN.finditer(text)}


def path_violations(text: str, planning: dict) -> list[str]:
    paths = []
    for entry in planning.get("kinds", []):
        if isinstance(entry, dict) and isinstance(entry.get("path"), str):
            paths.append(entry["path"])
    layouts = planning.get("paths", [])
    if isinstance(layouts, list):
        for entry in layouts:
            if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                paths.append(entry["path"])
            elif isinstance(entry, str):
                paths.append(entry)
    patterns = [(path, path_regex(path)) for path in paths]
    violations = []
    for named in sorted(named_paths(text)):
        if any(named == pattern or regex.fullmatch(named) for pattern, regex in patterns):
            continue
        violations.append(named)
    return violations


def validate_document(
    path: Path,
    text: str,
    planning: Optional[dict],
) -> list[str]:
    kind = path.stem
    violations = []
    heading = first_heading(text)
    if heading != kind:
        violations.append(
            f"[GDL-KIND-01] first heading is {heading!r}, want '# {kind}'"
        )
    sections, duplicates = section_content(text)
    for name in REQUIRED_SECTIONS:
        if name not in sections:
            violations.append(f"[GDL-SECTION-01] missing ## {name}")
    for name in sorted(set(duplicates)):
        violations.append(f"[GDL-SECTION-01] duplicate ## {name}")
    if "Shape" in sections:
        for body in shape_body_lines(sections["Shape"]):
            violations.append(f"[GDL-BODY-01] Shape contains a body: {body}")
    for violation in rule_violations(text, kind):
        violations.append(f"[GDL-RULE-01] {violation}")
    if "Example" in sections:
        examples = fenced_blocks(sections["Example"])
        if len(examples) != 1:
            violations.append(
                f"[GDL-EXAMPLE-01] Example must contain exactly one fenced file, found {len(examples)}"
            )
        else:
            language, code = examples[0]
            if language != "go" or not code.lstrip().startswith("package "):
                violations.append("[GDL-EXAMPLE-01] Example must be a complete Go file")
    if planning is None:
        return violations
    kinds = {
        entry.get("kind"): entry
        for entry in planning.get("kinds", [])
        if isinstance(entry, dict) and entry.get("kind")
    }
    if kind not in kinds:
        violations.append(f"[GDL-KIND-01] kind {kind} is absent from planning.json")
    else:
        guideline = kinds[kind].get("guideline")
        if guideline != path.name:
            violations.append(
                f"[GDL-KIND-01] planning.json maps {kind} to {guideline!r}, want {path.name!r}"
            )
    for named in path_violations(text, planning):
        violations.append(
            f"[GDL-PATH-01] path {named} does not match a kinds[].path pattern"
        )
    return violations


def guideline_paths(target: Path, selected: Iterable[str]) -> list[Path]:
    chosen = list(selected)
    if chosen:
        return [Path(item).resolve() for item in chosen]
    return sorted((target / ".agent-runtime" / "guidelines").glob("*.md"))


def validate_target(target: Path, selected: Iterable[str] = ()) -> list[str]:
    planning, violations = read_planning(target)
    paths = guideline_paths(target, selected)
    if not paths:
        violations.append(f"{target}: no guidelines found")
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            violations.append(f"{path}: cannot read guideline: {error}")
            continue
        for message in validate_document(path, text, planning):
            violations.append(f"{path}: {message}")
    if planning is not None:
        for entry in planning.get("kinds", []):
            if not isinstance(entry, dict) or not entry.get("kind"):
                continue
            guideline = target / ".agent-runtime" / "guidelines" / f"{entry['kind']}.md"
            if not guideline.is_file():
                violations.append(f"{guideline}: missing guideline for kind {entry['kind']}")
    return violations


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    target = Path(args.target).resolve()
    violations = validate_target(target, args.guidelines)
    for violation in violations:
        print(violation)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
