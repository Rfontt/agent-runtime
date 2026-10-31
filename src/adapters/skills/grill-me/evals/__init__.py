"""Rule modules for the grill-me eval.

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

from . import (
    answer_rules,
    artifact_rules,
    contract_rules,
    integration_rules,
    question_rules,
    trigger_rules,
)
from .harness import Rule, run

__all__ = ["Rule", "rules", "run"]


def rules() -> Tuple[Rule, ...]:
    return (
        tuple(contract_rules.RULES)
        + tuple(artifact_rules.RULES)
        + tuple(answer_rules.RULES)
        + tuple(trigger_rules.RULES)
        + tuple(question_rules.RULES)
        + tuple(integration_rules.RULES)
    )