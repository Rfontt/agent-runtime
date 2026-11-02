"""Does every adapter entry file stay small enough for progressive disclosure?"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from harness import expect
from support import copy_catalog, kinds_for_layer, run_validator


def entry_stays_small() -> Optional[str]:
    entries = kinds_for_layer("adapters")
    if not entries:
        return "no adapters kind is declared"
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        entry = entries[0]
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
    ("GDL-06", "the entry file stays under 60 lines", entry_stays_small),
)
