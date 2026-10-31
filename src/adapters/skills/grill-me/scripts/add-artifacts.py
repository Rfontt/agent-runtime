"""Merge validated artifacts into the grill result contract.

Takes a contract JSON (--file or stdin) and --artifacts (a JSON array), validates
each artifact and prints the updated contract to stdout. Exit 2 on violations.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KINDS = ("aggregate", "command", "query", "event", "http_endpoint", "migration")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Merge artifacts into a grill result contract.")
    parser.add_argument("--file", default="-", help="contract JSON file, or - for stdin")
    parser.add_argument("--artifacts", required=True, help="JSON array of artifact objects")
    parser.add_argument("--out", default="", help="write to this file instead of stdout")
    return parser.parse_args()


def pascal_to_kebab(name: str) -> str:
    result = []
    for char in name:
        if char.isupper() and result:
            result.append("-")
        result.append(char.lower())
    return "".join(result)


def validate_artifacts(artifacts) -> list:
    if not isinstance(artifacts, list):
        return ["artifacts must be a JSON array"]

    errors = []
    names = set()
    for position, artifact in enumerate(artifacts):
        label = "artifacts[{position}]".format(position=position)
        if not isinstance(artifact, dict):
            errors.append("{label} must be an object".format(label=label))
            continue

        kind = artifact.get("kind")
        name = artifact.get("name")
        slug = artifact.get("slug")

        if not isinstance(kind, str) or kind not in KINDS:
            errors.append("{label}.kind must be one of {kinds}".format(label=label, kinds=", ".join(KINDS)))

        if not isinstance(name, str) or not re.match(r"^[A-Z][A-Za-z0-9]+$", name):
            errors.append("{label}.name must be PascalCase".format(label=label))
            continue

        expected_slug = pascal_to_kebab(name)
        if not isinstance(slug, str) or slug != expected_slug:
            errors.append(
                "{label}.slug must be {expected} (derived from name), got {actual}".format(
                    label=label, expected=json.dumps(expected_slug), actual=json.dumps(slug)
                )
            )

        if name in names:
            errors.append("{label}.name {name} is duplicated".format(label=label, name=json.dumps(name)))
        else:
            names.add(name)

        if kind == "http_endpoint":
            route = artifact.get("route")
            method = artifact.get("method")
            if not isinstance(route, str) or not route.startswith("/"):
                errors.append("{label}.route must start with /".format(label=label))
            if not isinstance(method, str) or method not in METHODS:
                errors.append("{label}.method must be one of {methods}".format(label=label, methods=", ".join(METHODS)))

    return errors


def merge(contract: dict, artifacts) -> dict:
    merged = dict(contract)
    merged["artifacts"] = [dict(artifact) for artifact in artifacts]
    return merged


def main() -> None:
    args = parse_args()

    try:
        raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        contract = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        print("cannot read contract: " + str(error), file=sys.stderr)
        sys.exit(2)

    try:
        artifacts = json.loads(args.artifacts)
    except json.JSONDecodeError as error:
        print("cannot parse --artifacts: " + str(error), file=sys.stderr)
        sys.exit(2)

    errors = validate_artifacts(artifacts)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        sys.exit(2)

    output = json.dumps(merge(contract, artifacts), indent=2) + "\n"

    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)


if __name__ == "__main__":
    main()