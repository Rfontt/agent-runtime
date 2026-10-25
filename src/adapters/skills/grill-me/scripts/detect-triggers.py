"""Detect vocabulary triggers from a user prompt."""

import json
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "references" / "grill.json"

PATTERNS = {
    "command": ["command", "handler", "create", "update", "delete"],
    "event": ["event", "publish", "subscribe", "domain event"],
    "aggregate": ["aggregate", "entity", "root", "value object"],
    "repository": ["repository", "port", "interface", "persist"],
    "downstream": ["downstream", "integration", "external", "client", "rest", "http", "endpoint"],
    "read_model": ["read model", "projection", "query", "view"],
    "migration": ["migration", "schema", "ddl", "database"],
    "tests": ["test", "spec", "unit test", "integration test"],
}


def main():
    prompt = sys.argv[1] if len(sys.argv) > 1 else ""
    if not prompt:
        print("Usage: python detect-triggers.py \"<prompt>\"", file=sys.stderr)
        sys.exit(1)

    config = json.loads(CONFIG_PATH.read_text())
    vocabulary = config["meta"]["vocabulary"]
    prompt_lower = prompt.lower()

    triggers = []
    for term, keywords in PATTERNS.items():
        if term in vocabulary:
            if any(kw in prompt_lower for kw in keywords):
                triggers.append(term)

    print(",".join(triggers))


if __name__ == "__main__":
    main()