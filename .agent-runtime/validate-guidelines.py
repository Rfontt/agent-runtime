#!/usr/bin/env python3
"""Validate the guideline tree of a governed project.

A kind is a directory under the language catalog, `src/adapters/guidelines/<language>/<layer>/<kind>/`
in the runtime and `.agent-runtime/guidelines/<language>/<layer>/<kind>/` in a seeded project, holding
an entry file, one template and example per role, and one file per concern (rules, anti-patterns, test
shape). The planner reads the entry first and then only the files it needs, so a missing or misplaced
concern is a hard failure now rather than a surprise at plan time.

Output is `path: line: message` or `path: message`; exit 1 when there is any violation, 0 when clean.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
SOURCE_GUIDELINES = Path("src") / "adapters" / "guidelines"
REQUIRED_FILES = ("guideline.md", "rules.md", "anti-patterns.md", "test-shape.md")
ENTRY_HEADINGS = ("## When to use", "## Where it lives", "## Contents")
MAX_ENTRY_LINES = 60
RULE_LINE = re.compile(r"^\s*-\s+(RULE-[A-Z0-9-]+-\d{2})\b")
STATEMENT = re.compile(r"^\s*(?:return|if|for|switch|select|defer|go|panic)\b|:=")
PATH_TOKEN = re.compile(
    r"(?<![\w./-])((?:[\w.{}<>-]+/)+[\w.{}<>-]+\.(?:go|md|json|sql|ya?ml|tmpl))(?![w.-])"
)
PLACEHOLDERS = {
    "{slug}": r"[a-z0-9]+(?:-[a-z0-9]+)*",
    "{name_snake}": r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",
    "{name}": r"[A-Z][A-Za-z0-9]*",
}


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guidelines", nargs="*", help="Kind directories to check (default: from planning.json)")
    parser.add_argument("--target", default=str(ROOT), help="Governed project root (default: this repository)")
    return parser.parse_args(argv)


def path_regex(pattern: str) -> "re.Pattern[str]":
    parts = re.split(r"(\{slug\}|\{name_snake\}|\{name\})", pattern)
    return re.compile("".join(PLACEHOLDERS.get(part, re.escape(part)) for part in parts))


def read_planning(target: Path) -> Tuple[Optional[dict], List[str]]:
    path = target / ".agent-runtime" / "planning.json"
    if not path.is_file():
        return None, [f"{path}: missing planning.json"]
    try:
        planning = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return None, [f"{path}: invalid planning.json: {error}"]
    if not isinstance(planning, dict) or not isinstance(planning.get("kinds"), list):
        return None, [f"{path}: planning.json must contain a kinds array"]
    violations: List[str] = []
    seen: Set[str] = set()
    for index, entry in enumerate(planning["kinds"]):
        if not isinstance(entry, dict):
            violations.append(f"{path}: kinds[{index}] must be an object")
            continue
        missing = [key for key in ("kind", "layer", "files", "guideline") if not entry.get(key)]
        if missing:
            violations.append(f"{path}: kinds[{index}] missing {', '.join(missing)}")
            continue
        kind = entry["kind"]
        if kind in seen:
            violations.append(f"{path}: duplicate kind {kind}")
        seen.add(kind)
        guideline = entry["guideline"]
        parts = guideline.split("/")
        if len(parts) < 3 or parts[1] != entry["layer"] or parts[-1] != kind:
            violations.append(
                f"{path}: kind {kind} must name '<language>/{entry['layer']}/…/{kind}' as its guideline, got {guideline!r}"
            )
        files = entry["files"]
        if not isinstance(files, list) or not files:
            violations.append(f"{path}: kind {kind} must declare a non-empty files array")
            continue
        roles: Set[str] = set()
        for file_index, file_entry in enumerate(files):
            if not isinstance(file_entry, dict):
                violations.append(f"{path}: kind {kind} files[{file_index}] must be an object")
                continue
            file_missing = [key for key in ("role", "path") if not file_entry.get(key)]
            if file_missing:
                violations.append(
                    f"{path}: kind {kind} files[{file_index}] missing {', '.join(file_missing)}"
                )
                continue
            role = file_entry["role"]
            if role in roles:
                violations.append(f"{path}: kind {kind} repeats role {role}")
            roles.add(role)
            if not re.fullmatch(r"[a-z][a-z0-9-]{1,31}", role):
                violations.append(f"{path}: kind {kind} has invalid role {role!r}")
            if "optional" in file_entry and not isinstance(file_entry["optional"], bool):
                violations.append(f"{path}: kind {kind} role {role} optional must be boolean")
    return planning, violations


def body_lines(text: str) -> List[str]:
    """A template carries signatures, never statements.

    The whole file is scanned, fences included, because a body pasted outside a fence is still a body.
    """
    problems: List[str] = []
    lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "//", "/*", "*", "-", "|")):
            continue
        if STATEMENT.search(stripped):
            problems.append(stripped)
            continue
        if stripped.startswith("func "):
            following = next((item.strip() for item in lines[index + 1:] if item.strip()), "")
            signature = re.sub(r"\{[A-Za-z_][A-Za-z0-9_]*\}", "", stripped)
            if "{" in signature or following == "{":
                problems.append(stripped)
    return problems


def check_kind(
    directory: Path,
    kind: str,
    layouts: Sequence[str],
    roles: Sequence[str],
    role_paths: Sequence[Tuple[str, str]],
) -> List[str]:
    violations: List[str] = []
    if not directory.is_dir():
        return [f"{directory}: missing kind directory"]

    for name in REQUIRED_FILES:
        candidate = directory / name
        if not candidate.is_file():
            violations.append(f"{candidate}: missing required file")
    if violations:
        return violations

    examples_dir = directory / "examples"
    examples = [path for path in sorted(examples_dir.glob("*")) if path.is_file()] if examples_dir.is_dir() else []
    if not examples:
        violations.append(f"{examples_dir}: missing an example file")
    expected_examples = {f"{role}.go" for role in roles}
    actual_examples = {path.name for path in examples}
    for missing_example in sorted(expected_examples - actual_examples):
        violations.append(f"{examples_dir}: missing example for role {missing_example.removesuffix('.go')}")
    for extra_example in sorted(actual_examples - expected_examples):
        violations.append(f"{examples_dir}: {extra_example} does not map to a declared role")

    templates_dir = directory / "templates"
    templates = [path for path in sorted(templates_dir.glob("*")) if path.is_file()] if templates_dir.is_dir() else []
    if not templates_dir.is_dir():
        violations.append(f"{templates_dir}: missing templates directory")
    expected_templates = {f"{role}.md" for role in roles}
    actual_templates = {path.name for path in templates}
    for missing_template in sorted(expected_templates - actual_templates):
        violations.append(f"{templates_dir}: missing template for role {missing_template.removesuffix('.md')}")
    for extra_template in sorted(actual_templates - expected_templates):
        violations.append(f"{templates_dir}: {extra_template} does not map to a declared role")

    entry_path = directory / "guideline.md"
    entry = entry_path.read_text(encoding="utf-8")
    lines = entry.splitlines()
    if not lines or lines[0].strip() != f"# {kind}":
        violations.append(f"{entry_path}:1: first heading must be '# {kind}'")
    for heading in ENTRY_HEADINGS:
        if heading not in entry:
            violations.append(f"{entry_path}: missing {heading}")
    if len(lines) > MAX_ENTRY_LINES:
        violations.append(f"{entry_path}: entry must stay under {MAX_ENTRY_LINES} lines, has {len(lines)}")
    for role, path_pattern in role_paths:
        if f"`{role}`" not in entry:
            violations.append(f"{entry_path}: role {role} is not named")
        if path_pattern not in entry:
            violations.append(f"{entry_path}: role {role} path {path_pattern} is not named")

    contents = entry.split("## Contents", 1)[-1] if "## Contents" in entry else ""
    for role in roles:
        role_lines = [
            line
            for line in contents.splitlines()
            if f"`templates/{role}.md`" in line and f"`examples/{role}.go`" in line
        ]
        if len(role_lines) != 1:
            violations.append(
                f"{entry_path}: role {role} needs one Contents line naming "
                f"templates/{role}.md and examples/{role}.go, found {len(role_lines)}"
            )

    listed = set(re.findall(r"`([^`]+)`", contents))
    expected_listed = (
        list(REQUIRED_FILES[1:])
        + [f"templates/{template.name}" for template in templates]
        + [f"examples/{example.name}" for example in examples]
    )
    for sibling in expected_listed:
        if sibling not in listed:
            violations.append(f"{entry_path}: {sibling} is not listed under Contents")
    for item in sorted(listed):
        if item in REQUIRED_FILES or item.startswith(("templates/", "examples/")):
            if not (directory / item).is_file():
                violations.append(f"{entry_path}: lists {item}, which does not exist")

    for template_path in sorted(templates_dir.glob("*.md")):
        for body in body_lines(template_path.read_text(encoding="utf-8")):
            violations.append(f"{template_path}: [GDL-BODY-01] template carries a body: {body[:70]}")

    rules_path = directory / "rules.md"
    prefix = f"RULE-{kind.upper()}-"
    seen: Set[str] = set()
    for number, line in enumerate(rules_path.read_text(encoding="utf-8").splitlines(), start=1):
        match = RULE_LINE.match(line)
        if match is None:
            continue
        rule_id = match.group(1)
        if not rule_id.startswith(prefix) or re.fullmatch(r"\d{2}", rule_id[len(prefix):]) is None:
            violations.append(f"{rules_path}:{number}: [GDL-RULE-01] malformed rule id {rule_id}; expected {prefix}NN")
        if rule_id in seen:
            violations.append(f"{rules_path}:{number}: [GDL-RULE-01] duplicate rule id {rule_id}")
        seen.add(rule_id)
    if not seen:
        violations.append(f"{rules_path}: [GDL-RULE-01] no {prefix}NN rule found")

    literals = {item for item in layouts if item}
    patterns = [path_regex(item) for item in literals]
    for document in sorted(directory.rglob("*.md")):
        for number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), start=1):
            for mention in PATH_TOKEN.findall(line):
                if not mention.startswith(("internal/", "cmd/", "pkg/")):
                    continue
                if mention in literals or any(pattern.fullmatch(mention) for pattern in patterns):
                    continue
                violations.append(f"{document}:{number}: [GDL-PATH-01] path {mention} is not in the layout")
    return violations


def catalog_root(target: Path) -> Path:
    source = target / SOURCE_GUIDELINES
    if source.is_dir():
        return source
    return target / ".agent-runtime" / "guidelines"


def validate_target(target: Path, selected: Iterable[str] = ()) -> List[str]:
    planning, violations = read_planning(target)
    if planning is None:
        return violations

    guidelines_root = catalog_root(target)
    layouts: List[str] = []
    kind_files = {}
    for entry in planning.get("kinds", []):
        if not isinstance(entry, dict):
            continue
        files = entry.get("files", [])
        file_roles = []
        for item in files:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            path = item.get("path")
            if isinstance(role, str) and isinstance(path, str):
                file_roles.append((role, path))
            for key in ("path", "testPath"):
                if isinstance(item.get(key), str):
                    layouts.append(item[key])
        kind_files[entry.get("kind")] = file_roles

    chosen = list(selected)
    if chosen:
        directories = [Path(item).resolve() for item in chosen]
        entries = [(directory.name, directory) for directory in directories]
    else:
        entries = []
        for entry in planning.get("kinds", []):
            if not isinstance(entry, dict) or not entry.get("guideline"):
                continue
            entries.append((entry["kind"], guidelines_root / entry["guideline"]))

    if not entries:
        violations.append(f"{guidelines_root}: no kinds to check")
    for kind, directory in entries:
        file_roles = kind_files.get(kind, [])
        violations.extend(check_kind(directory, kind, layouts, [role for role, _ in file_roles], file_roles))

    known = {entry.get("guideline") for entry in planning.get("kinds", []) if isinstance(entry, dict)}
    for directory in sorted(guidelines_root.rglob("*")):
        if not directory.is_dir() or directory.name in {"examples", "templates", "eval"}:
            continue
        looks_like_kind = (directory / "guideline.md").is_file()
        if looks_like_kind and directory.relative_to(guidelines_root).as_posix() not in known:
            violations.append(f"{directory}: directory does not match any kind in planning.json")
    return violations


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    violations = validate_target(Path(args.target).resolve(), args.guidelines)
    for violation in violations:
        print(violation)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
