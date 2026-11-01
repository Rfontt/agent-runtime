#!/usr/bin/env python3
"""Run the layer lint of a governed project, one golangci-lint run per layer.

Each layer has its own config (`.agent-runtime/lint/<layer>.yml`) and its own packages, so a violation
names the layer it belongs to and a layer can be re-run alone.

Usage: python3 .agent-runtime/lint/run.py [--target <root>] [--layer domain] [--json]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

LINT_DIR = Path(".agent-runtime/lint")


def layers(lint_dir: Path) -> Dict[str, dict]:
    mapping = lint_dir / "layers.json"
    if not mapping.is_file():
        raise SystemExit(f"{mapping} is missing; run generate.py --target <root>")
    return json.loads(mapping.read_text(encoding="utf-8"))


def payloads(stdout: str) -> List[dict]:
    """golangci-lint prints one JSON document, compact or pretty; accept both."""
    text = stdout.strip()
    if not text:
        return []
    try:
        return [json.loads(text)]
    except json.JSONDecodeError:
        documents = []
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                documents.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return documents


def run_layer(target: Path, lint_dir: Path, name: str, entry: dict) -> dict:
    command = [
        "golangci-lint",
        "run",
        "--config",
        str(lint_dir / entry["config"]),
        "--output.json.path=stdout",
        "--output.text.path=stderr",
        "--output.text.colors=false",
        *entry["packages"],
    ]
    completed = subprocess.run(command, cwd=target, capture_output=True, text=True, check=False)
    issues: List[dict] = []
    for payload in payloads(completed.stdout):
        for issue in payload.get("Issues") or []:
            issues.append(
                {
                    "layer": name,
                    "linter": issue.get("FromLinter", ""),
                    "path": str(issue.get("Pos", {}).get("Filename", "")).lstrip("./").replace("../../", ""),
                    "line": issue.get("Pos", {}).get("Line", 0),
                    "text": issue.get("Text", ""),
                }
            )
    if completed.returncode not in (0, 1) and not issues:
        return {"id": f"LINT-{name}", "status": "fail", "evidence": (completed.stderr or completed.stdout).strip()[:600]}
    return {
        "id": f"LINT-{name}",
        "status": "pass" if not issues else "fail",
        "evidence": "ok" if not issues else f"{len(issues)} issue(s)",
        "issues": issues,
    }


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
