"""The guideline eval itself lives with the catalog.

Seeding a project seeds its eval, so the rules travel with the guidelines they judge. This family only
proves the runtime-side eval runs and passes against this repository, keeping a single command for CI.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from .harness import expect

REPO_ROOT = Path(__file__).resolve().parents[5]
EVAL = REPO_ROOT / "src" / "adapters" / "skills" / "guideline" / "scripts" / "eval.py"


def guideline_eval_passes() -> Optional[str]:
    if not EVAL.is_file():
        return f"{EVAL} is missing"
    completed = subprocess.run(
        ["python3", str(EVAL), "--target", str(REPO_ROOT)],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode == 0:
        return None
    return "the guideline eval failed: " + completed.stdout.strip()[-400:]


RULES = (
    (
        "GATE-GDL-01",
        "the runtime-side guideline eval passes against this repository",
        guideline_eval_passes,
    ),
)
