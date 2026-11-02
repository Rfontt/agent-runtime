"""Load validation families and evaluate them without exiting the process."""

from __future__ import annotations

import importlib
from pathlib import Path

from ..contract import annotate
from ..layers import LAYER_ORDER
from . import harness, support

LAYER_MODULES = {
    "domain": ("domain.rules.structure", "domain.rules.design"),
    "application": ("application.rules.structure",),
    "adapters": ("adapters.http.rules.structure", "adapters.http.rules.design"),
}


def load_rules(layers: tuple[str, ...] | None = None):
    selected = set(layers or LAYER_ORDER)
    rules = []
    for layer in LAYER_ORDER:
        if layer not in selected:
            continue
        for module_name in LAYER_MODULES[layer]:
            module = importlib.import_module(f"{__package__}.{module_name}")
            rules.extend(module.RULES)
    return tuple(rules)


def rule_layer(rule_id: str) -> str | None:
    if rule_id.startswith("DOMAIN-"):
        return "domain"
    if rule_id.startswith("APPLICATION-"):
        return "application"
    if rule_id.startswith("ADAPTERS-"):
        return "adapters"
    return None


def collect(target: str | Path, layers: tuple[str, ...] | None = None) -> list[dict]:
    support.configure(target)
    rules = load_rules(layers)
    checked = [
        harness.check(rule_id, source, expectation, evaluate)
        for rule_id, source, expectation, evaluate in (harness.unpack(spec) for spec in rules)
    ]
    annotated = annotate(checked, "validation")
    for entry in annotated:
        layer = rule_layer(str(entry.get("id", "")))
        if layer is not None:
            entry["layer"] = layer
    return annotated
