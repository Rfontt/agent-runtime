"""Detect the grill triggers of a prompt.

The prompt comes from the first argument (use "-" or no argument to read stdin), so
prompts with quotes or line breaks never depend on shell quoting.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grill_rules import gate, load_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Detect grill triggers for a prompt.")
    parser.add_argument("prompt", nargs="?", default="-", help="prompt text, or - for stdin")
    parser.add_argument(
        "--json",
        action="store_true",
        help="print {triggers, grill, reason, skippedBy} instead of a comma-separated list",
    )
    return parser.parse_args()


def read_prompt(value: str) -> str:
    if value != "-":
        return value
    return sys.stdin.read()


def main() -> None:
    args = parse_args()
    prompt = read_prompt(args.prompt)
    if not prompt.strip():
        print(
            'Usage: detect-triggers.py "<prompt>" | detect-triggers.py - < prompt.txt',
            file=sys.stderr,
        )
        sys.exit(1)

    decision = gate(prompt, load_config())

    if args.json:
        print(json.dumps(decision))
    else:
        print(",".join(decision["triggers"]))

    if decision["reason"] == "trivial":
        print(
            'gate: skipped, prompt declares a trivial change ("{keyword}")'.format(
                keyword=decision["skippedBy"]
            ),
            file=sys.stderr,
        )
    elif decision["reason"] == "no_triggers":
        print("gate: skipped, no trigger term found", file=sys.stderr)


if __name__ == "__main__":
    main()
