"""Evaluate the grill-me contract and its deterministic rules.

The rules live in ../evals, one module per family (contract, answer, team, trigger,
question, integration). This entrypoint only bootstraps the import path and delegates:
adding a rule never touches this file. Output follows the skill family format
{"results": [...], "passed": n, "failed": n, "total": n}, exit 1 on failures.
"""

from __future__ import annotations

import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from evals import rules, run  # noqa: E402

if __name__ == "__main__":
    run(rules())
