"""Discover catalog eval families from the current and legacy layouts."""

from __future__ import annotations

from pathlib import Path

from ..layers import LAYER_ORDER, layer_from_catalog_path

LEGACY_FAMILIES = ("roles", "tree", "content", "seeding", "fixtures")


def _layer_of(directory: Path, catalog_root: Path) -> str | None:
    try:
        relative = directory.relative_to(catalog_root)
    except ValueError:
        return None
    return layer_from_catalog_path(relative.parts)


def _new_families(catalog_root: Path) -> list[tuple[str | None, Path]]:
    found = []
    for directory in sorted(catalog_root.rglob("evals")):
        if not directory.is_dir():
            continue
        modules = sorted(directory.rglob("*_rules.py"))
        if not modules:
            continue
        layer = _layer_of(directory, catalog_root)
        found.extend((layer, module) for module in modules)
    return found


def _legacy_families(catalog_root: Path) -> list[tuple[str | None, Path]]:
    rules_dir = catalog_root / "eval" / "rules"
    if not rules_dir.is_dir():
        return []
    order = {family: index for index, family in enumerate(LEGACY_FAMILIES)}
    modules = sorted(
        (path for path in rules_dir.glob("*.py") if path.name != "__init__.py"),
        key=lambda path: (order.get(path.stem, len(order)), path.name),
    )
    return [(None, module) for module in modules]


def discover(catalog_root: Path, selected: tuple[str, ...] = ()) -> list[tuple[str | None, Path]]:
    families = _new_families(catalog_root) or _legacy_families(catalog_root)
    chosen = set(selected)
    included = [
        (layer, path)
        for layer, path in families
        if not chosen or layer is None or layer in chosen
    ]
    if all(layer is None for layer, _path in included):
        return included
    requested = selected or LAYER_ORDER
    rank = {layer: index for index, layer in enumerate(requested)}
    return sorted(
        included,
        key=lambda item: (
            -1 if item[0] is None else rank.get(item[0], len(rank)),
            str(item[1]),
        ),
    )
