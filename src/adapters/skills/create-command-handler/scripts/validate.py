"""Validate inputs for create-command-handler skill."""

import argparse
import json
import os
import re
import sys

GO_IDENTIFIER = re.compile(r"^[A-Z][a-zA-Z0-9]*$")
ALLOWED_TYPES = {"string", "int", "int64", "float64", "bool", "time.Time"}


def validate_action(action: str) -> list[str]:
    errors = []
    if not GO_IDENTIFIER.match(action):
        errors.append(f"action '{action}' is not a valid Go identifier (PascalCase required)")
    return errors


def validate_aggregate(aggregate: str) -> list[str]:
    errors = []
    if not GO_IDENTIFIER.match(aggregate):
        errors.append(f"aggregate '{aggregate}' is not a valid Go identifier")
    return errors


def validate_fields(fields: list[dict]) -> list[str]:
    errors = []
    seen = set()
    for f in fields:
        fname = f.get("name", "")
        ftype = f.get("type", "")
        if not GO_IDENTIFIER.match(fname):
            errors.append(f"field name '{fname}' is not a valid Go identifier")
        if fname.lower() in seen:
            errors.append(f"duplicate field name '{fname}'")
        seen.add(fname.lower())
        if ftype not in ALLOWED_TYPES:
            errors.append(f"field '{fname}' has unsupported type '{ftype}'")
    return errors


def validate_target(target_dir: str, aggregate: str) -> list[str]:
    errors = []
    app_dir = os.path.join(target_dir, "internal", "application")
    if not os.path.isdir(app_dir):
        errors.append(f"application directory not found: {app_dir}")
    snake = pascal_to_snake(aggregate)
    domain_dir = os.path.join(target_dir, "internal", "domain", snake)
    if not os.path.isdir(domain_dir):
        errors.append(f"aggregate '{aggregate}' not found at: {domain_dir}")
    dest = os.path.join(target_dir, "internal", "application", snake, "command")
    if os.path.exists(dest):
        errors.append(f"handler directory already exists: {dest}")
    return errors


def pascal_to_snake(name: str) -> str:
    result = []
    for i, ch in enumerate(name):
        if ch.isupper():
            if i > 0:
                result.append("_")
            result.append(ch.lower())
        else:
            result.append(ch)
    return "".join(result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", required=True)
    parser.add_argument("--aggregate", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--fields", required=True)
    args = parser.parse_args()

    try:
        fields = json.loads(args.fields)
    except json.JSONDecodeError as e:
        print(json.dumps({"valid": False, "errors": [f"invalid fields JSON: {e}"]}))
        sys.exit(1)

    errors = []
    errors.extend(validate_action(args.action))
    errors.extend(validate_aggregate(args.aggregate))
    errors.extend(validate_fields(fields))
    errors.extend(validate_target(args.target_dir, args.aggregate))

    if errors:
        print(json.dumps({"valid": False, "errors": errors}))
        sys.exit(1)

    print(json.dumps({"valid": True}))
    sys.exit(0)


if __name__ == "__main__":
    main()