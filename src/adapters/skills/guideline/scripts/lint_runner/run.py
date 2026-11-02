#!/usr/bin/env python3
"""Select and run one golangci-lint config per layer without exiting the process."""

from __future__ import annotations

import json
from pathlib import Path

from ..contract import annotate
from ..layers import LAYER_ORDER, config_matches_layer
from .engine import run_layer

LINT_DIR = Path(".agent-runtime/lint")


def layers(lint_dir: Path) -> dict[str, dict]:
    mapping = lint_dir / "layers.json"
    if not mapping.is_file():
        raise FileNotFoundError(f"{mapping} is missing; run lint.py --generate --target <root>")
    return json.loads(mapping.read_text(encoding="utf-8"))


def config_layer(name: str) -> str | None:
    for layer in LAYER_ORDER:
        if config_matches_layer(name, layer):
            return layer
    return None


def selected_names(mapping: dict[str, dict], selected: tuple[str, ...] | None) -> tuple[str, ...]:
    requested = selected or LAYER_ORDER
    names = []
    for layer in LAYER_ORDER:
        if layer not in requested:
            continue
        names.extend(name for name in sorted(mapping) if config_matches_layer(name, layer))
    if not selected:
        names.extend(
            name for name in sorted(mapping)
            if config_layer(name) is None and name not in names
        )
    return tuple(dict.fromkeys(names))


def collect(target_value: str | Path, selected: tuple[str, ...] | None = None) -> list[dict]:
    target = Path(target_value).resolve()
    lint_dir = target / LINT_DIR
    mapping = layers(lint_dir)
    names = selected_names(mapping, selected)
    if not names:
        raise ValueError("no lint configs match the selected layer(s)")
    results = [run_layer(target, lint_dir, name, mapping[name]) for name in names]
    annotated = annotate(results, "lint")
    for entry in annotated:
        layer = config_layer(str(entry.get("id", "")).removeprefix("LINT-"))
        if layer is not None:
            entry["layer"] = layer
    return annotated
