"""Scaffold a new aggregate in the governed Go project."""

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


def build_fields_decl(fields: list[dict]) -> str:
    return "\n".join(f"\t{f['name']} {go_type(f['type'])}" for f in fields)


def build_constructor_params(fields: list[dict]) -> str:
    parts = [f"{pascal_to_snake(f['name'])} {go_type(f['type'])}" for f in fields]
    if parts:
        return ", " + ", ".join(parts)
    return ""


def build_constructor_assigns(fields: list[dict]) -> str:
    return "\n".join(f"\t\t{f['name']}: {pascal_to_snake(f['name'])}," for f in fields)


def build_validations(fields: list[dict]) -> str:
    lines = []
    for f in fields:
        fname = pascal_to_snake(f["name"])
        ftype = f["type"]
        if ftype == "string":
            lines.append(f'\te.{f["name"]} = strings.TrimSpace(e.{f["name"]})')
            lines.append(f'\tif e.{f["name"]} == "" {{')
            lines.append(f'\t\treturn &domain.ConstraintValidationError{{Field: "{fname}"}}')
            lines.append("\t}")
        elif ftype in ("int", "int64", "float64"):
            lines.append(f"\tif e.{f['name']} < 0 {{")
            lines.append(f'\t\treturn &domain.ConstraintValidationError{{Field: "{fname}"}}')
            lines.append("\t}")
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
    parser.add_argument("--name", required=True)
    parser.add_argument("--fields", required=True)
    args = parser.parse_args()

    fields = json.loads(args.fields)
    snake = pascal_to_snake(args.name)
    dest = Path(args.target_dir) / "internal" / "domain" / snake
    dest.mkdir(parents=True, exist_ok=True)

    replacements = {
        "{name}": snake,
        "{Name}": args.name,
        "{fields}": build_fields_decl(fields),
        "{constructor_params}": build_constructor_params(fields),
        "{constructor_assigns}": build_constructor_assigns(fields),
        "{validations}": build_validations(fields),
        "{methods}": "",
    }

    files = [
        (f"{snake}.go", "aggregate.go.tmpl", replacements),
        (f"{snake}_exceptions.go", "exceptions.go.tmpl", {"{name}": snake, "{Name}": args.name}),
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

    print(json.dumps({"status": "ok", "directory": str(dest),
                       "files": [f[0] for f in files]}))


if __name__ == "__main__":
    main()
