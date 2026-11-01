"""Rules for the guideline tree of a governed project.

These live with the catalog, not with a skill: seeding a project seeds its eval too, so any project can
prove its own guidelines are complete, small, body-free and consistent with its layout.

The target is configured by run.py; every path below is derived from it.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional

from harness import expect

TARGET = Path(".")
REQUIRED = ("guideline.md", "rules.md", "anti-patterns.md", "test-shape.md")


def configure(target: Path) -> None:
    global TARGET
    TARGET = target.resolve()


def catalog():
    return TARGET / ".agent-runtime"


def guidelines_root() -> Path:
    return catalog() / "guidelines"


def planning_path() -> Path:
    return catalog() / "planning.json"


def setup_path() -> Path:
    return catalog() / "setup-guidelines"


def validator_path() -> Path:
    return catalog() / "validate-guidelines.py"


def planning() -> dict:
    return json.loads(planning_path().read_text(encoding="utf-8"))


def kind_dirs() -> list[Path]:
    directories = set()
    for entry in planning().get("kinds", []):
        if isinstance(entry, dict) and entry.get("guideline"):
            directories.add(guidelines_root() / entry["guideline"])
    return sorted(directories)


def copy_catalog(target: Path) -> Path:
    (target / ".agent-runtime").mkdir(parents=True, exist_ok=True)
    shutil.copytree(guidelines_root(), target / ".agent-runtime" / "guidelines")
    shutil.copy2(planning_path(), target / ".agent-runtime" / "planning.json")
    return target


def run_validator(target: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["python3", str(validator_path()), "--target", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )


def tree_is_complete() -> Optional[str]:
    failures = []
    for entry in planning().get("kinds", []):
        if not isinstance(entry, dict) or not entry.get("guideline"):
            continue
        directory = guidelines_root() / entry["guideline"]
        roles = [item.get("role") for item in entry.get("files", []) if isinstance(item, dict) and item.get("role")]
        missing = [name for name in REQUIRED if not (directory / name).is_file()]
        if missing:
            failures.append(f"{directory.name}: missing {missing}")
        examples = [path for path in (directory / "examples").glob("*") if path.is_file()]
        if not examples:
            failures.append(f"{directory.name}: no example")
        templates = [path for path in (directory / "templates").glob("*") if path.is_file()]
        expected_templates = {f"{role}.md" for role in roles}
        actual_templates = {path.name for path in templates}
        missing_templates = sorted(expected_templates - actual_templates)
        extra_templates = sorted(actual_templates - expected_templates)
        if missing_templates:
            failures.append(f"{directory.name}: missing role templates {missing_templates}")
        if extra_templates:
            failures.append(f"{directory.name}: templates without a declared role {extra_templates}")
    return expect(not failures, "; ".join(failures))


def roles_are_complete() -> Optional[str]:
    failures = []
    for entry in planning().get("kinds", []):
        if not isinstance(entry, dict) or not entry.get("guideline"):
            continue
        kind = entry.get("kind", "")
        files = entry.get("files", [])
        roles = [item.get("role") for item in files if isinstance(item, dict) and item.get("role")]
        if not roles:
            failures.append(f"{kind}: no roles declared")
            continue
        if len(roles) != len(set(roles)):
            failures.append(f"{kind}: duplicate declared role")
        directory = guidelines_root() / entry["guideline"]
        guideline = (directory / "guideline.md").read_text(encoding="utf-8")
        where = guideline.split("## Where it lives", 1)[-1].split("## Contents", 1)[0]
        named_roles = set()
        for line in where.splitlines():
            tokens = re.findall(r"`([^`]+)`", line)
            if line.lstrip().startswith("- ") and tokens:
                named_roles.add(tokens[0])
        missing_named = sorted(set(roles) - named_roles)
        extra_named = sorted(named_roles - set(roles))
        if missing_named:
            failures.append(f"{kind}: guideline does not name roles {missing_named}")
        if extra_named:
            failures.append(f"{kind}: guideline names undeclared roles {extra_named}")
        expected_examples = {f"{role}.go" for role in roles}
        examples_dir = directory / "examples"
        actual_examples = {path.name for path in examples_dir.glob("*") if path.is_file()}
        missing_examples = sorted(expected_examples - actual_examples)
        extra_examples = sorted(actual_examples - expected_examples)
        if missing_examples:
            failures.append(f"{kind}: missing role examples {missing_examples}")
        if extra_examples:
            failures.append(f"{kind}: examples without a declared role {extra_examples}")
        expected_templates = {f"{role}.md" for role in roles}
        templates_dir = directory / "templates"
        actual_templates = {path.name for path in templates_dir.glob("*") if path.is_file()}
        missing_templates = sorted(expected_templates - actual_templates)
        extra_templates = sorted(actual_templates - expected_templates)
        if missing_templates:
            failures.append(f"{kind}: missing role templates {missing_templates}")
        if extra_templates:
            failures.append(f"{kind}: templates without a declared role {extra_templates}")
    return expect(not failures, "; ".join(failures))


def rule_ids_are_well_formed() -> Optional[str]:
    failures = []
    for directory in kind_dirs():
        kind = directory.name
        prefix = f"RULE-{kind.upper()}-"
        text = (directory / "rules.md").read_text(encoding="utf-8")
        ids = [line.split()[1] for line in text.splitlines() if line.strip().startswith("- RULE-")]
        if not ids:
            failures.append(f"{kind}: no rule")
        if len(ids) != len(set(ids)):
            failures.append(f"{kind}: duplicate rule id")
        for rule_id in ids:
            if not rule_id.startswith(prefix) or not rule_id[len(prefix):].isdigit():
                failures.append(f"{kind}: {rule_id} is not {prefix}NN")
    return expect(not failures, "; ".join(failures))


def template_body_is_rejected() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        template = target / ".agent-runtime" / "guidelines" / "domain" / "aggregate" / "templates" / "aggregate.md"
        template.write_text(template.read_text(encoding="utf-8") + "\n\tif err != nil {\n", encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "GDL-BODY-01" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


def orphan_dir_is_rejected() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        orphan = target / ".agent-runtime" / "guidelines" / "domain" / "invoice"
        orphan.mkdir(parents=True)
        (orphan / "guideline.md").write_text("# invoice\n", encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "does not match any kind" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


def unknown_path_is_rejected() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        path = target / ".agent-runtime" / "guidelines" / "domain" / "aggregate" / "rules.md"
        path.write_text(
            path.read_text(encoding="utf-8") + "\n- RULE-AGGREGATE-99 Lives at `internal/legacy/product.go`.\n",
            encoding="utf-8",
        )
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "GDL-PATH-01" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


def entry_stays_small() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        entry = target / ".agent-runtime" / "guidelines" / "domain" / "aggregate" / "guideline.md"
        entry.write_text(entry.read_text(encoding="utf-8") + "".join(f"\nline {n}\n" for n in range(30)), encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "under 60 lines" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


def setup_is_idempotent() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "project"
        first = subprocess.run(["bash", str(setup_path()), str(target)], capture_output=True, text=True, check=False)
        if first.returncode != 0:
            return f"first run failed: {first.stderr.strip()}"
        before = sorted(str(path.relative_to(target)) for path in target.rglob("*") if path.is_file())
        second = subprocess.run(["bash", str(setup_path()), str(target)], capture_output=True, text=True, check=False)
        after = sorted(str(path.relative_to(target)) for path in target.rglob("*") if path.is_file())
        created = [line for line in second.stdout.splitlines() if line.startswith("created ")]
        return expect(second.returncode == 0 and not created and before == after, "second run changed the target")


def setup_places_the_tree() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "project"
        completed = subprocess.run(["bash", str(setup_path()), str(target)], capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            return f"setup failed: {completed.stderr.strip()}"
        runtime = target / ".agent-runtime"
        failures = []
        for entry in planning()["kinds"]:
            directory_path = runtime / "guidelines" / entry["guideline"]
            if not (directory_path / "guideline.md").is_file():
                failures.append(f"{entry['kind']}: not seeded at {entry['guideline']}")
        if not (runtime / "planning.json").is_file():
            failures.append("planning.json is not at .agent-runtime/planning.json")
        if not (runtime / "validate-guidelines.py").is_file():
            failures.append("the validator is not seeded at .agent-runtime/validate-guidelines.py")
        if not (runtime / "guidelines" / "eval" / "run.py").is_file():
            failures.append("the guideline eval is not seeded at .agent-runtime/guidelines/eval/run.py")
        stray = sorted(path.name for path in (runtime / "guidelines").glob("*.md"))
        if stray:
            failures.append(f"files left at the guidelines root: {stray}")
        return expect(not failures, "; ".join(failures))


def test_kinds_carry_fixtures() -> Optional[str]:
    """A test kind is only usable if the builders its example calls actually exist."""
    problems = []
    for entry in planning().get("kinds", []):
        if not str(entry.get("kind", "")).endswith("-test"):
            continue
        directory = guidelines_root() / entry["guideline"]
        fixtures = directory / "examples" / "fixtures.go"
        if not fixtures.is_file():
            problems.append(f"{entry['kind']}: examples/fixtures.go is missing")
            continue
        template = directory / "templates" / "fixtures.md"
        if not template.is_file():
            problems.append(f"{entry['kind']}: templates/fixtures.md is missing")
            continue
        if "examples/fixtures.go" not in template.read_text(encoding="utf-8"):
            problems.append(f"{entry['kind']}: templates/fixtures.md does not point at examples/fixtures.go")
    return expect(not problems, "; ".join(problems))


RULES = (
    ("GDL-ROLE-01", "every declared role is named and has one template and example", roles_are_complete),
    ("GDL-01", "every kind directory carries the required files, role templates, and an example", tree_is_complete),
    ("GDL-02", "rule ids are RULE-<KIND>-NN, unique per kind", rule_ids_are_well_formed),
    ("GDL-03", "a role template carrying a body is rejected", template_body_is_rejected),
    ("GDL-04", "a kind directory absent from planning.json is rejected", orphan_dir_is_rejected),
    ("GDL-05", "a path absent from the layout is rejected", unknown_path_is_rejected),
    ("GDL-06", "the entry file stays under 60 lines", entry_stays_small),
    ("GDL-07", "setup-guidelines creates nothing on a second run", setup_is_idempotent),
    ("GDL-08", "setup-guidelines seeds the tree at .agent-runtime/guidelines/<layer>/<kind>", setup_places_the_tree),
    ("GDL-09", "every test kind ships the fixture builders its example calls", test_kinds_carry_fixtures),
)
