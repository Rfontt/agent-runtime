#!/usr/bin/env python3
"""Run the governed project's structure and design validations."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from scripts.contract import emit, failure, summarize  # noqa: E402
from scripts.layers import normalize_layer, ordered_layers  # noqa: E402
from scripts.validations.runner import collect  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="governed project root")
    parser.add_argument("--layer", action="append", type=normalize_layer, help="repeatable layer filter")
    parser.add_argument("--json", action="store_true", help="print the result contract")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    layers = ordered_layers(args.layer) if args.layer else None
    try:
        results = collect(args.target, layers)
    except Exception as error:
        results = [
            failure(
                "VALIDATION-SETUP",
                "validation runner could not start",
                f"{type(error).__name__}: {error}",
                concern="validation",
            )
        ]
    payload = summarize(results)
    emit(payload, True)
    return 1 if payload["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
