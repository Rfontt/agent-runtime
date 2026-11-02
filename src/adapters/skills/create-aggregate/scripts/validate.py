"""Validate inputs for create-aggregate skill."""

import argparse
import json
import os
import re
import sys

GO_IDENTIFIER = re.compile(r"^[A-Z][a-zA-Z0-9]*$")
ALLOWED_TYPES = {"string", "int", "int64", "float64", "bool", "time.Time"}


def validate_name(name: str) -> list[str]:
    errors = []
    if not GO_IDENTIFIER.match(name):
        errors.append(f"name '{name}' is not a valid Go identifier (PascalCase required)")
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
            errors.append(f"duplicate field name '{fname}' (case-insensitive)")
        seen.add(fname.lower())
        if ftype not in ALLOWED_TYPES:
            errors.append(
                f"field '{fname}' has unsupported type '{ftype}'. Allowed: {sorted(ALLOWED_TYPES)}"
            )
    return errors


def validate_target(target_dir: str, name: str) -> list[str]:
    errors = []
    domain_dir = os.path.join(target_dir, "internal", "domain")
    if not os.path.isdir(domain_dir):
        errors.append(f"domain directory not found: {domain_dir}")
    agg_id_file = os.path.join(domain_dir, "aggregate_id.go")
    if not os.path.isfile(agg_id_file):
        errors.append(f"aggregate_id.go not found at: {agg_id_file}")
    dest = os.path.join(domain_dir, name.lower())
    if os.path.exists(dest):
        errors.append(f"aggregate directory already exists: {dest}")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--fields", required=True)
    args = parser.parse_args()

    try:
        fields = json.loads(args.fields)
    except json.JSONDecodeError as e:
        print(json.dumps({"valid": False, "errors": [f"invalid fields JSON: {e}"]}))
        sys.exit(1)

    errors = []
    errors.extend(validate_name(args.name))
    errors.extend(validate_fields(fields))
    errors.extend(validate_target(args.target_dir, args.name))

    if errors:
        print(json.dumps({"valid": False, "errors": errors}))
        sys.exit(1)

    print(json.dumps({"valid": True}))
    sys.exit(0)


if __name__ == "__main__":
    main()