"""Rule modules for the orchestrate eval.

The eval is split by concern: the harness runs rules, each module owns one family of
rules, and `rules()` is the single place that decides which families run and in which
order. Adding a rule means editing one family module, never the runner.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from . import lane_collect_rules, lane_plan_rules, skill_rules, stage_state_rules
from .harness import Rule, run

__all__ = ["Rule", "rules", "run"]


def rules() -> Tuple[Rule, ...]:
    return (
        tuple(stage_state_rules.RULES)
        + tuple(lane_plan_rules.RULES)
        + tuple(lane_collect_rules.RULES)
        + tuple(skill_rules.RULES)
    )
