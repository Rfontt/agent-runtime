#!/usr/bin/env python3
"""Run the deterministic rule checks that ship beside the catalog kinds."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from scripts.catalog_eval import support  # noqa: E402
from scripts.contract import annotate, emit, failure, summarize  # noqa: E402
from scripts.layers import LAYER_ORDER, normalize_layer, ordered_layers  # noqa: E402

RUNNER = Path("checks") / "run.py"


def _aggregators(root: Path, layers: tuple[str, ...]) -> list[tuple[str, Path]]:
    if not root.is_dir():
        return []
    found = []
    for language in sorted(path for path in root.iterdir() if path.is_dir()):
        for layer in layers:
            candidate = language / layer / RUNNER
            if candidate.is_file():
                found.append((layer, candidate))
    return found


def collect(target: str | Path, layers: tuple[str, ...] = ()) -> list[dict]:
    support.configure(target, layers)
    root = support.catalog_root()
    selected = layers or LAYER_ORDER
    aggregators = _aggregators(root, selected)
    if not aggregators:
        return [
            failure(
                "CHECKS-DISCOVERY-01",
                "at least one rule check aggregator exists",
                f"no {RUNNER} under {root}",
                concern="checks",
            )
        ]
    results: list[dict] = []
    for layer, path in aggregators:
        completed = subprocess.run(
            [sys.executable, str(path), "--target", str(support.TARGET)],
            capture_output=True,
            text=True,
            check=False,
        )
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError:
            evidence = completed.stderr.strip() or completed.stdout.strip()
            results.append(
                failure(
                    f"CHECKS-{layer.upper()}-01",
                    "the rule checks did not print the contract",
                    evidence[-300:],
                    concern="checks",
                    layer=layer,
                )
            )
            continue
        results.extend(annotate(payload.get("results", []), "checks", layer))
    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="repository or governed project root")
    parser.add_argument("--layer", action="append", type=normalize_layer, help="repeatable layer filter")
    parser.add_argument("--json", action="store_true", help="print the result contract")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    layers = ordered_layers(args.layer) if args.layer else ()
    payload = summarize(collect(args.target, layers))
    emit(payload, True)
    return 1 if payload["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
