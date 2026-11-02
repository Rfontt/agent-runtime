"""Canonical layer names, aliases, and execution order."""

from __future__ import annotations

import argparse
from typing import Iterable

LAYER_ORDER = ("domain", "application", "adapters")

ALIASES = {
    "domain": "domain",
    "application": "application",
    "adapters": "adapters",
    "adapter": "adapters",
    "http": "adapters",
    "adapters/http": "adapters",
}


def normalize_layer(value: str) -> str:
    normalized = value.strip().lower()
    if normalized not in ALIASES:
        raise argparse.ArgumentTypeError(f"unknown layer: {value}")
    return ALIASES[normalized]


def ordered_layers(values: Iterable[str] | None) -> tuple[str, ...]:
    selected = {normalize_layer(value) for value in values or ()}
    if not selected:
        return LAYER_ORDER
    return tuple(layer for layer in LAYER_ORDER if layer in selected)


def config_matches_layer(config_name: str, layer: str) -> bool:
    return config_name == layer or config_name.startswith(f"{layer}-")


def layer_from_catalog_path(parts: Iterable[str]) -> str | None:
    remaining = tuple(parts)
    if remaining and remaining[0] == "go":
        remaining = remaining[1:]
    if remaining and remaining[0] in LAYER_ORDER:
        return remaining[0]
    return None
