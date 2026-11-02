"""Discover and combine the guideline skill's rule families by filename."""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Tuple

from .harness import Rule


def rules() -> Tuple[Rule, ...]:
    families = sorted(path.stem for path in Path(__file__).parent.glob("*_rules.py"))
    combined = []
    for family in families:
        module = importlib.import_module(f"{__name__}.{family}")
        combined.extend(module.RULES)
    return tuple(combined)


__all__ = ["rules"]
