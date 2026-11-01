#!/usr/bin/env python3
"""Run the layer lint of a governed project, one golangci-lint run per layer.

Each layer has its own config (`.agent-runtime/lint/<layer>.yml`) and its own packages, so a violation
names the layer it belongs to and a layer can be re-run alone.

Usage: python3 .agent-runtime/lint/run.py [--target <root>] [--layer domain] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict

from engine import run_layer

LINT_DIR = Path(".agent-runtime/lint")


def layers(lint_dir: Path) -> Dict[str, dict]:
    mapping = lint_dir / "layers.json"
    if not mapping.is_file():
        raise SystemExit(f"{mapping} is missing; run generate.py --target <root>")
    return json.loads(mapping.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="governed project root")
    parser.add_argument("--layer", action="append", default=None, help="only this layer (repeatable)")
    parser.add_argument("--json", action="store_true", help="print the contract only")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    lint_dir = target / LINT_DIR
    mapping = layers(lint_dir)
    selected = args.layer or sorted(mapping)

    results = [run_layer(target, lint_dir, name, mapping[name]) for name in selected]
    failures = [entry for entry in results if entry["status"] == "fail"]

    if args.json:
        print(json.dumps({"results": results, "passed": len(results) - len(failures),
                          "failed": len(failures), "total": len(results)}, indent=2))
    else:
        for entry in results:
            print(f"{entry['id']}: {entry['status']} ({entry['evidence']})")
            for issue in entry.get("issues", [])[:20]:
                print(f"  {issue['path']}:{issue['line']}: {issue['linter']}: {issue['text']}")
        print(f"\n{len(results) - len(failures)} passed, {len(failures)} failed of {len(results)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
