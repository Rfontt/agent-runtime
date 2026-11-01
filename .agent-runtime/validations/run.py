from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import harness
import support

ROOT = Path(__file__).resolve().parent
LAYER_MODULES = {
    "domain": ("structure", "design"),
    "application": ("structure",),
    "adapters": ("http.rules.structure", "http.rules.design"),
}
LAYER_ORDER = ("domain", "application", "adapters")


def _module_path(layer: str, module: str) -> Path:
    if layer == "adapters":
        return ROOT / "adapters" / f"{module.replace('.', '/')}.py"
    return ROOT / layer / "rules" / f"{module}.py"


def load_rules(layers: tuple[str, ...] | None = None):
    selected = set(layers or LAYER_ORDER)
    rules = []
    for layer in LAYER_ORDER:
        if layer not in selected:
            continue
        for module_name in LAYER_MODULES[layer]:
            path = _module_path(layer, module_name)
            module_key = f"validation_{layer}_{module_name.replace('.', '_')}"
            spec = importlib.util.spec_from_file_location(module_key, path)
            if spec is None or spec.loader is None:
                raise ImportError(f"cannot load validation module {path}")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            rules.extend(module.RULES)
    return tuple(rules)


def _normalize_layer(value: str) -> str:
    normalized = value.strip().lower()
    aliases = {
        "domain": "domain",
        "application": "application",
        "adapters": "adapters",
        "http": "adapters",
        "adapters/http": "adapters",
    }
    if normalized not in aliases:
        raise argparse.ArgumentTypeError(f"unknown layer: {value}")
    return aliases[normalized]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Validate a governed project")
    parser.add_argument("--target", default=".", help="project root to validate")
    parser.add_argument(
        "--layer",
        action="append",
        type=_normalize_layer,
        help="repeatable layer filter: domain, application or adapters",
    )
    arguments = parser.parse_args(argv)
    support.configure(arguments.target)
    layers = tuple(dict.fromkeys(arguments.layer)) if arguments.layer else None
    harness.run(load_rules(layers))


if __name__ == "__main__":
    main()
