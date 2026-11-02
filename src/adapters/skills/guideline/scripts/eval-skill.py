#!/usr/bin/env python3
"""Evaluate the guideline skill's deterministic contract and gate wiring."""

from __future__ import annotations

import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from evals import rules  # noqa: E402
from evals.harness import run  # noqa: E402

if __name__ == "__main__":
    run(rules())
