#!/usr/bin/env python3
"""Write one golangci-lint config per layer of a governed project.

The layer boundaries live in `planning.json` (a kind knows its layer), so the linter policy is derived
from the same source the planner reads — never a third copy of the truth. One file per layer, because a
layer is judged on its own packages with its own import policy.

    domain.yml · application.yml · adapters-http-request.yml · adapters-http-response.yml
    layers.json      layer → {config, packages}

Usage: python3 .agent-runtime/lint/generate.py [--target <root>] [--check]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .policy import CONFIGS, SCOPE
from .project import layers, module_path, planning
from .template import render

LINT_DIR = Path(".agent-runtime") / "lint"


def write(path: Path, content: str, check: bool, written: list, stale: list) -> None:
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        return
    if check:
        stale.append(str(path))
        return
    path.write_text(content, encoding="utf-8")
    written.append(str(path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="governed project root")
    parser.add_argument("--check", action="store_true", help="fail instead of writing when a file is stale")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    module = module_path(target)
    out_dir = target / LINT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    written: list = []
    stale: list = []
    mapping: dict = {}
    for layer in layers(planning(target)):
        for name in CONFIGS.get(layer, []):
            mapping[name] = {"config": f"{name}.yml", "packages": SCOPE[name]["run"]}
            write(out_dir / f"{name}.yml", render(name, module), args.check, written, stale)

    payload = json.dumps(mapping, indent=2, sort_keys=True) + "\n"
    write(out_dir / "layers.json", payload, args.check, written, stale)

    if stale:
        print("stale: " + ", ".join(stale), file=sys.stderr)
        return 1
    for path in written:
        print(f"wrote {path}")
    if not written:
        print("lint configs are up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
