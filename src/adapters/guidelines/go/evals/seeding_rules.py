"""Does `setup-guidelines` place the catalog correctly, and only once?"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from harness import expect
from support import copy_catalog, files_under, kinds, run_setup, run_validator


def orphan_dir_is_rejected() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        orphan = target / ".agent-runtime" / "guidelines" / "go" / "domain" / "invoice"
        orphan.mkdir(parents=True)
        (orphan / "guideline.md").write_text("# invoice\n", encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "does not match any kind" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


def setup_is_idempotent() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "project"
        first = run_setup(target)
        if first.returncode != 0:
            return f"first run failed: {first.stderr.strip()}"
        before = files_under(target)
        second = run_setup(target)
        created = [line for line in second.stdout.splitlines() if line.startswith("created ")]
        return expect(
            second.returncode == 0 and not created and before == files_under(target),
            "second run changed the target",
        )


def setup_places_the_tree() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "project"
        completed = run_setup(target)
        if completed.returncode != 0:
            return f"setup failed: {completed.stderr.strip()}"
        runtime = target / ".agent-runtime"
        failures = []
        for entry in kinds():
            if not (runtime / "guidelines" / entry["guideline"] / "guideline.md").is_file():
                failures.append(f"{entry['kind']}: not seeded at {entry['guideline']}")
        for expected in ("planning.json", "validate-guidelines.py"):
            if not (runtime / expected).is_file():
                failures.append(f"{expected} is not seeded")
        for layer in ("", "domain", "application", "adapters"):
            eval_root = runtime / "guidelines" / "go" / layer / "evals"
            if not eval_root.is_dir() or not any(eval_root.rglob("*_rules.py")):
                failures.append(f"{eval_root.relative_to(runtime)} is not seeded with an eval family")
        stray = sorted(path.name for path in (runtime / "guidelines").glob("*.md"))
        if stray:
            failures.append(f"files left at the guidelines root: {stray}")
        return expect(not failures, "; ".join(failures))


RULES = (
    ("GDL-04", "a kind directory absent from planning.json is rejected", orphan_dir_is_rejected),
    ("GDL-07", "setup-guidelines creates nothing on a second run", setup_is_idempotent),
    ("GDL-08", "setup-guidelines seeds the tree, the validator and the eval", setup_places_the_tree),
)
