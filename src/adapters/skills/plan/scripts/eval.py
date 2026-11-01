"""Evaluate the plan skill: the contracts, the knowledge CLIs and the design rules.

The rules live in ../evals, one module per family (`*_rules.py`). This entrypoint only
bootstraps the import path and delegates: adding a rule never touches this file and no
two families share a file. Output follows the skill family format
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
