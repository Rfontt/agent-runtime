"""Build the grill result contract from the collected answers.

Reads the answers file, validates every answer against references/grill.json,
builds the v2 contract with an empty artifacts list (filled by add-artifacts.py and
confirmed by the user at the gate) and prints the result, validating it against
references/grill-result-v2.schema.json before exiting.
Exit codes: 0 ok, 2 invalid input, 3 the built result violates the contract.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grill_result import validate_result
from grill_rules import (
    build_answers_list,
    load_config,
    validate_answers,
    validate_cross_field,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the grill result contract.")
    parser.add_argument("workflowId")
    parser.add_argument("phaseId")
    parser.add_argument("answers", help="path to the answers JSON file")
    parser.add_argument("--triggers", default="", help="comma-separated triggers from detect-triggers.py")
    return parser.parse_args()


def build_grill_result(workflow_id: str, phase_id: str, answers: dict, triggers: list, config: dict) -> dict:
    return {
        "schemaVersion": 2,
        "workflowId": workflow_id,
        "phaseId": phase_id,
        "answers": build_answers_list(answers, config),
        "artifacts": [],
        "errorCatalog": answers.get("endpoint_errors", []),
        "isolation": config["isolation"].strip(),
        "createdAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "revision": 1,
    }


def main() -> None:
    args = parse_args()
    config = load_config()
    triggers = [term.strip() for term in args.triggers.split(",") if term.strip()]

    try:
        answers = json.loads(Path(args.answers).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print("cannot read answers: " + str(error), file=sys.stderr)
        sys.exit(2)

    errors = validate_answers(answers, config) + validate_cross_field(answers, triggers, config)
    if errors:
        for error in errors:
            print("invalid answers: " + error, file=sys.stderr)
        sys.exit(2)

    result = build_grill_result(args.workflowId, args.phaseId, answers, triggers, config)

    contract_errors = validate_result(result, skip_paths=("root.artifacts",))
    if contract_errors:
        for error in contract_errors:
            print("contract violation: " + error, file=sys.stderr)
        sys.exit(3)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
