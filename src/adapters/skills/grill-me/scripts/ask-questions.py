"""Select the grill questions for a set of triggers.

Questions are returned in configuration order (common questions first, then each
trigger in the order declared in references/grill.json), deduplicated by id, so the
same question never reaches the user twice.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grill_rules import GrillRuleError, load_config, questions_for_triggers, trigger_terms


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Select grill questions for triggers.")
    parser.add_argument("--trigger", default="", help="comma-separated trigger terms")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    triggers = [term.strip() for term in args.trigger.split(",") if term.strip()]
    config = load_config()

    try:
        questions = questions_for_triggers(triggers, config)
    except GrillRuleError as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)

    print(json.dumps({"questions": questions}, indent=2))


if __name__ == "__main__":
    main()
