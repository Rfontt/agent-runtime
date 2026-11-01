"""Run the guideline eval against a governed project.

Usage: python3 .agent-runtime/guidelines/eval/run.py [--target <root>]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

EVAL_ROOT = Path(__file__).resolve().parent
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

import guideline_rules  # noqa: E402
from harness import run  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="governed project root")
    args = parser.parse_args()
    guideline_rules.configure(Path(args.target))
    run(guideline_rules.RULES)


if __name__ == "__main__":
    main()
