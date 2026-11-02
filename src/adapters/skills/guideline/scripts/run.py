#!/usr/bin/env python3
"""Run validations, rule checks, layer lint, and catalog evals as one guideline gate."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from scripts import eval as catalog_eval  # noqa: E402
from scripts import checks, lint, validate  # noqa: E402
from scripts.contract import emit, failure, summarize  # noqa: E402
from scripts.layers import LAYER_ORDER, normalize_layer, ordered_layers  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="governed project root")
    parser.add_argument("--layer", action="append", type=normalize_layer, help="repeatable layer filter")
    parser.add_argument("--json", dest="as_json", action="store_true", default=True, help="print the result contract")
    parser.add_argument("--text", dest="as_json", action="store_false", help="print a human-readable summary")
    return parser.parse_args(argv)


def _concern(name: str, rule_id: str, runner, target: str, layers: tuple[str, ...]) -> list[dict]:
    try:
        return runner(target, layers)
    except Exception as error:
        return [
            failure(
                rule_id,
                f"{name} could not run",
                f"{type(error).__name__}: {error}",
                concern=name,
            )
        ]


def collect(target: str, layers: tuple[str, ...] = LAYER_ORDER) -> list[dict]:
    results = []
    results.extend(_concern("validation", "VALIDATION-SETUP", validate.collect, target, layers))
    results.extend(_concern("checks", "CHECKS-SETUP", checks.collect, target, layers))
    results.extend(_concern("lint", "LINT-SETUP", lint.collect, target, layers))
    results.extend(_concern("eval", "EVAL-SETUP", catalog_eval.collect, target, layers))
    return results


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    layers = ordered_layers(args.layer) if args.layer else LAYER_ORDER
    payload = summarize(collect(args.target, layers))
    emit(payload, args.as_json)
    return 1 if payload["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
