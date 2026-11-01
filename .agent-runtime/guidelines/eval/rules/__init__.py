"""The guideline eval, one module per concern.

The order of the tuple is the order rules run and report: roles first (the shape of a kind), then the
tree, then the content, then seeding, then the fixtures a test kind owes.
"""

from __future__ import annotations

from typing import Tuple

from harness import Rule

from . import content, fixtures, roles, seeding, tree

RULES: Tuple[Rule, ...] = (
    tuple(roles.RULES)
    + tuple(tree.RULES)
    + tuple(content.RULES)
    + tuple(seeding.RULES)
    + tuple(fixtures.RULES)
)

__all__ = ["RULES"]
