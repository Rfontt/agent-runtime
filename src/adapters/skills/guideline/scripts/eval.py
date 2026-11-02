#!/usr/bin/env python3
"""Run the catalog eval families that belong to the selected layer or layers."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from scripts.catalog_eval import support  # noqa: E402
from scripts.catalog_eval.discovery import discover  # noqa: E402
from scripts.catalog_eval.loader import collect as collect_rules  # noqa: E402
from scripts.contract import emit, failure, summarize  # noqa: E402
from scripts.layers import normalize_layer, ordered_layers  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="repository or governed project root")
    parser.add_argument("--layer", action="append", type=normalize_layer, help="repeatable layer filter")
    parser.add_argument("--json", action="store_true", help="print the result contract")
    return parser.parse_args(argv)


def collect(target: str | Path, layers: tuple[str, ...] = ()) -> list[dict]:
    support.configure(target, layers)
    root = support.catalog_root()
    families = discover(root, layers)
    if not families:
        return [
            failure(
                "EVAL-DISCOVERY-01",
                "at least one catalog eval family exists",
                f"no *_rules.py module found under {root}",
                concern="eval",
            )
        ]
    return collect_rules(root, families, layers)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    layers = ordered_layers(args.layer) if args.layer else ()
    try:
        results = collect(args.target, layers)
    except Exception as error:
        results = [
            failure(
                "EVAL-SETUP",
                "catalog eval could not start",
                f"{type(error).__name__}: {error}",
                concern="eval",
            )
        ]
    payload = summarize(results)
    emit(payload, True)
    return 1 if payload["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
