#!/usr/bin/env python3
"""Generate or run the governed project's golangci-lint layer boundaries."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from scripts.contract import emit, failure, summarize  # noqa: E402
from scripts.layers import normalize_layer, ordered_layers  # noqa: E402
from scripts.lint_runner import generate  # noqa: E402
from scripts.lint_runner.run import collect  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="governed project root")
    parser.add_argument("--layer", action="append", type=normalize_layer, help="repeatable layer filter")
    parser.add_argument("--json", action="store_true", help="print the result contract")
    parser.add_argument("--generate", action="store_true", help="write the layer lint configs")
    parser.add_argument("--check", action="store_true", help="fail when generated configs are stale")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.generate or args.check:
        generated = ["--target", args.target]
        if args.check:
            generated.append("--check")
        return generate.main(generated)

    layers = ordered_layers(args.layer) if args.layer else None
    try:
        results = collect(args.target, layers)
    except Exception as error:
        results = [
            failure(
                "LINT-SETUP",
                "lint runner could not start",
                f"{type(error).__name__}: {error}",
                concern="lint",
            )
        ]
    payload = summarize(results)
    emit(payload, args.json)
    return 1 if payload["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
