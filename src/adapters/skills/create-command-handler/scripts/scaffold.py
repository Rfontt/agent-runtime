"""Scaffold a command handler in the governed Go project."""

import argparse
import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "references" / "templates"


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


def go_type(t: str) -> str:
    return {"string": "string", "int": "int", "int64": "int64",
            "float64": "float64", "bool": "bool", "time.Time": "time.Time"}.get(t, "string")


def build_command_fields(fields: list[dict]) -> str:
    return "\n".join(f"\t{f['name']} {go_type(f['type'])}" for f in fields)


def build_result_fields(fields: list[dict], aggregate: str) -> str:
    lines = [f"\tID string"]
    for f in fields:
        lines.append(f"\t{f['name']} {go_type(f['type'])}")
    return "\n".join(lines)


def load_template(tmpl_name: str) -> str:
    path = TEMPLATES / tmpl_name
    if not path.exists():
        print(f"ERROR: template not found: {path}", file=sys.stderr)
        sys.exit(1)
    return path.read_text()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", required=True)
    parser.add_argument("--aggregate", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--fields", required=True)
    args = parser.parse_args()

    fields = json.loads(args.fields)
    snake = pascal_to_snake(args.aggregate)
    action_snake = pascal_to_snake(args.action)

    dest = Path(args.target_dir) / "internal" / "application" / snake / "command"
    dest.mkdir(parents=True, exist_ok=True)

    replacements = {
        "{aggregate}": snake,
        "{Aggregate}": args.aggregate,
        "{action}": action_snake,
        "{Action}": args.action,
        "{fields}": build_command_fields(fields),
        "{result_fields}": build_result_fields(fields, args.aggregate),
    }

    files = [
        (f"{action_snake}_{snake}_command.go", "command.go.tmpl", replacements),
        (f"{action_snake}_{snake}_command_handler.go", "command_handler.go.tmpl", replacements),
    ]

    for filename, tmpl_name, repl in files:
        output_path = dest / filename
        if output_path.exists():
            print(f"ERROR: file already exists: {output_path}", file=sys.stderr)
            sys.exit(1)
        content = load_template(tmpl_name)
        for key, val in repl.items():
            content = content.replace(key, val)
        output_path.write_text(content)
        print(f"Created: {output_path}")

    errors_path = dest / "errors.go"
    if not errors_path.exists():
        content = load_template("errors.go.tmpl")
        for key, val in replacements.items():
            content = content.replace(key, val)
        errors_path.write_text(content)
        print(f"Created: {errors_path}")
        files.append(("errors.go", "errors.go.tmpl", replacements))
    else:
        print(f"Skipped (already exists): {errors_path}")

    print(json.dumps({"status": "ok", "directory": str(dest),
                       "files": [f[0] for f in files]}))


if __name__ == "__main__":
    main()