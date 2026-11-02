"""Is the domain guideline content well formed?"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Optional

from harness import expect
from support import copy_catalog, kinds_for_layer, run_validator


def template_body_is_rejected() -> Optional[str]:
    entries = kinds_for_layer("domain")
    if not entries:
        return "no domain kind is declared"
    with tempfile.TemporaryDirectory() as directory:
        target = copy_catalog(Path(directory) / "project")
        entry = entries[0]
        kind_path = target / ".agent-runtime" / "guidelines" / entry["guideline"]
        path = kind_path / "templates" / f"{entry['files'][0]['role']}.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n\tif err != nil {\n", encoding="utf-8")
        completed = run_validator(target)
        return expect(
            completed.returncode == 1 and "GDL-BODY-01" in completed.stdout,
            f"returncode={completed.returncode}, stdout={completed.stdout.strip()[:300]}",
        )


RULES = (
    ("GDL-03", "a role template carrying a body is rejected", template_body_is_rejected),
)
