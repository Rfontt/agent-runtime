"""Rule discovery for the plan eval.

Every family lives in its own `*_rules.py` module and exports a `RULES` tuple. `rules()`
discovers them by file name, so three parallel branches can each add a family without
editing this file — the reason discovery is dynamic here and explicit in grill-me.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Tuple

EVALS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = EVALS_DIR.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"

for path in (str(SKILL_ROOT), str(SCRIPTS_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from .harness import Rule, run  # noqa: E402

__all__ = ["Rule", "rules", "run"]


def rules() -> Tuple[Rule, ...]:
    collected: Tuple[Rule, ...] = ()
    for module_path in sorted(EVALS_DIR.glob("*_rules.py")):
        if module_path.name.startswith("_"):
            continue
        module = importlib.import_module("evals." + module_path.stem)
        collected = collected + tuple(getattr(module, "RULES", ()))
    return collected
