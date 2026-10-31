"""Rule modules for the plan eval.

The eval is split by concern: the harness runs rules, each module owns one family of
rules, and `rules()` is the single place that decides which families run and in which
order. Adding a rule means editing one family module, never the runner.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

_spec = importlib.util.spec_from_file_location("plan_rules", SCRIPTS_DIR / "plan_rules.py")
if _spec is None or _spec.loader is None:
    raise ImportError("cannot load " + str(SCRIPTS_DIR / "plan_rules.py"))
_plan_rules = importlib.util.module_from_spec(_spec)
sys.modules["plan_rules"] = _plan_rules
_spec.loader.exec_module(_plan_rules)

from . import (
    contract_rules,
    integration_rules,
    plan_rules,
    team_rules,
)
from .harness import Rule, run

__all__ = ["Rule", "rules", "run"]


def rules() -> Tuple[Rule, ...]:
    return (
        tuple(contract_rules.RULES)
        + tuple(plan_rules.RULES)
        + tuple(team_rules.RULES)
        + tuple(integration_rules.RULES)
    )
