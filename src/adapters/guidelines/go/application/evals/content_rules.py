"""Are application guideline paths checked against the declared layout?"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from harness import expect
from support import copy_catalog, kinds_for_layer, run_validator


def unknown_path_is_rejected() -> Optional[str]:
    entries = kinds_for_layer("application")
    if not entries:
        return "no application kind is declared"
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        entry = entries[0]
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


RULES = (
    ("GDL-05", "a path absent from the layout is rejected", unknown_path_is_rejected),
)
