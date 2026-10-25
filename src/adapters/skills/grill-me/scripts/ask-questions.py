"""Select questions based on detected triggers."""

import json
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "references" / "grill.json"


def main():
    args = sys.argv[1:]
    trigger_arg = next((a for a in args if a.startswith("--trigger=")), "")
    triggers = trigger_arg.replace("--trigger=", "").split(",") if trigger_arg else []

    config = json.loads(CONFIG_PATH.read_text())
    questions = list(config["common_questions"])

    for trigger in triggers:
        branch = config["branches"].get(trigger, [])
        questions.extend(branch)

    print(json.dumps({"questions": questions}, indent=2))


if __name__ == "__main__":
    main()