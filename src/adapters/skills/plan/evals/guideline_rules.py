"""Rules for governed guidelines, the planning layout, and guideline seeding."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

from evals.harness import expect, load_module

EVALS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = EVALS_DIR.parent
RUNTIME_ROOT = SKILL_ROOT.parents[3]
GUIDELINES_DIR = RUNTIME_ROOT / ".agent-runtime" / "guidelines"
PLANNING_PATH = RUNTIME_ROOT / ".agent-runtime" / "planning.json"
SETUP_PATH = RUNTIME_ROOT / ".agent-runtime" / "setup-guidelines"
VALIDATOR_PATH = SKILL_ROOT / "scripts" / "validate-guideline.py"


def validator():
    return load_module("validate-guideline.py", SKILL_ROOT / "scripts")


def guideline_paths() -> list[Path]:
    return sorted(GUIDELINES_DIR.glob("*.md"))


def copy_catalog(target: Path) -> None:
    destination = target / ".agent-runtime" / "guidelines"
    destination.mkdir(parents=True)
    for path in guideline_paths():
        shutil.copy2(path, destination / path.name)
    shutil.copy2(PLANNING_PATH, target / ".agent-runtime" / "planning.json")


def run_validator(target: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(VALIDATOR_PATH), "--target", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )


def sections_present() -> Optional[str]:
    module = validator()
    failures = []
    for path in guideline_paths():
        sections, _ = module.section_content(path.read_text(encoding="utf-8"))
        missing = [name for name in module.REQUIRED_SECTIONS if name not in sections]
        if missing:
            failures.append(f"{path.name}: missing {', '.join(missing)}")
    return expect(not failures, "; ".join(failures))


def rule_ids_valid_and_unique() -> Optional[str]:
    module = validator()
    failures = []
    for path in guideline_paths():
        kind = path.stem
        prefix = module.expected_rule_prefix(kind)
        tokens = module.RULE_TOKEN.findall(path.read_text(encoding="utf-8"))
        if not tokens:
            failures.append(f"{path.name}: no rule ids")
        seen = set()
        for token in tokens:
            suffix = token[len(prefix):] if token.startswith(prefix) else ""
            if not token.startswith(prefix) or len(suffix) != 2 or not suffix.isdigit():
                failures.append(f"{path.name}: malformed rule id {token}")
            if token in seen:
                failures.append(f"{path.name}: duplicate rule id {token}")
            seen.add(token)
    return expect(not failures, "; ".join(failures))


def body_fixture_rejected() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory)
        copy_catalog(target)
        path = target / ".agent-runtime" / "guidelines" / "aggregate.md"
        text = path.read_text(encoding="utf-8")
        body = "func Broken() {\n\treturn\n}\n\n"
        path.write_text(text.replace("```go\n", "```go\n" + body, 1), encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "GDL-BODY-01" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()}",
        )


def kinds_and_guidelines_mirror() -> Optional[str]:
    try:
        planning = json.loads(PLANNING_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return f"cannot read planning.json: {error}"
    entries = planning.get("kinds", [])
    kinds = [entry.get("kind") for entry in entries if isinstance(entry, dict)]
    expected = {f"{kind}.md" for kind in kinds if isinstance(kind, str)}
    actual = {path.name for path in guideline_paths()}
    failures = []
    if len(kinds) != len(set(kinds)):
        failures.append("planning.json has duplicate kinds")
    if expected - actual:
        failures.append(f"missing guidelines: {', '.join(sorted(expected - actual))}")
    if actual - expected:
        failures.append(f"orphan guidelines: {', '.join(sorted(actual - expected))}")
    for entry in entries:
        if not isinstance(entry, dict):
            failures.append("planning.json has a non-object kind")
            continue
        if entry.get("guideline") != f"{entry.get('kind')}.md":
            failures.append(f"{entry.get('kind')}: guideline does not match kind")
    return expect(not failures, "; ".join(failures))


def unknown_path_rejected() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory)
        copy_catalog(target)
        path = target / ".agent-runtime" / "guidelines" / "aggregate.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(text + "\nLegacy location: internal/legacy/product.go\n", encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "GDL-PATH-01" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()}",
        )


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def setup_is_idempotent() -> Optional[str]:
    source_count = len(guideline_paths()) + 1
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "project"
        first = subprocess.run(
            ["bash", str(SETUP_PATH), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if first.returncode != 0:
            return f"first run failed: {first.stderr.strip()}"
        before = snapshot(target)
        second = subprocess.run(
            ["bash", str(SETUP_PATH), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        after = snapshot(target)
        second_created = [line for line in second.stdout.splitlines() if line.startswith("created ")]
        first_created = [line for line in first.stdout.splitlines() if line.startswith("created ")]
        return expect(
            second.returncode == 0
            and len(first_created) == source_count
            and len(before) == source_count
            and not second_created
            and before == after,
            "second run created files or the first run was incomplete",
        )


def setup_places_files_correctly() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "project"
        completed = subprocess.run(
            ["bash", str(SETUP_PATH), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            return f"setup failed: {completed.stderr.strip()}"
        runtime = target / ".agent-runtime"
        expected = {path.name for path in guideline_paths()}
        placed = {path.name for path in (runtime / "guidelines").glob("*.md")}
        stray = sorted(path.name for path in runtime.glob("*.md"))
        failures = []
        if placed != expected:
            failures.append(f"guidelines directory has {sorted(placed)}, expected {sorted(expected)}")
        if stray:
            failures.append(f"guidelines left outside guidelines/: {stray}")
        if not (runtime / "planning.json").is_file():
            failures.append("planning.json is not at .agent-runtime/planning.json")
        return expect(not failures, "; ".join(failures))


RULES = (
    ("GDL-01", "every guideline carries the seven required sections", sections_present),
    ("GDL-02", "rule ids are well formed and unique per guideline", rule_ids_valid_and_unique),
    ("GDL-03", "a guideline body under Shape is rejected", body_fixture_rejected),
    ("GDL-04", "kinds and guideline files mirror each other", kinds_and_guidelines_mirror),
    ("GDL-05", "a path absent from the planning layout is rejected", unknown_path_rejected),
    ("GDL-06", "setup-guidelines creates nothing on a second run", setup_is_idempotent),
    (
        "GDL-07",
        "setup-guidelines places guidelines under .agent-runtime/guidelines and the layout at its root",
        setup_places_files_correctly,
    ),
)
