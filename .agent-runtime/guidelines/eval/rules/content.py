"""Is what the guideline says well formed: rule ids, no bodies, only paths the layout declares?"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from harness import expect
from support import copy_catalog, kind_dirs, kinds, run_validator


def rule_ids_are_well_formed() -> Optional[str]:
    failures = []
    for directory in kind_dirs():
        kind = directory.name
        prefix = f"RULE-{kind.upper()}-"
        ids = [
            line.split()[1]
            for line in (directory / "rules.md").read_text(encoding="utf-8").splitlines()
            if line.strip().startswith("- RULE-")
        ]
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
        entry = kinds()[0]
        kind_path = target / ".agent-runtime" / "guidelines" / entry["guideline"]
        path = kind_path / "templates" / f"{entry['files'][0]['role']}.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n\tif err != nil {\n", encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "GDL-BODY-01" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


def unknown_path_is_rejected() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        entry = next(item for item in kinds() if item["kind"] == "aggregate")
        path = target / ".agent-runtime" / "guidelines" / entry["guideline"] / "rules.md"
        first_rule = next(
            line for line in path.read_text(encoding="utf-8").splitlines() if line.strip().startswith("- RULE-")
        ).split()[1]
        path.write_text(
            path.read_text(encoding="utf-8") + f"\n- {first_rule.replace('-0', '-9')} Lives at `internal/legacy/product.go`.\n",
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
        entry = kinds()[0]
        guideline = target / ".agent-runtime" / "guidelines" / entry["guideline"] / "guideline.md"
        guideline.write_text(
            guideline.read_text(encoding="utf-8") + "".join(f"\nline {n}\n" for n in range(60)),
            encoding="utf-8",
        )
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "under 60 lines" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


RULES = (
    ("GDL-02", "rule ids are RULE-<KIND>-NN, unique per kind", rule_ids_are_well_formed),
    ("GDL-03", "a role template carrying a body is rejected", template_body_is_rejected),
    ("GDL-05", "a path absent from the layout is rejected", unknown_path_is_rejected),
    ("GDL-06", "the entry file stays under 60 lines", entry_stays_small),
)
