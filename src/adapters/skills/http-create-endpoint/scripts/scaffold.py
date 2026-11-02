"""Scaffold HTTP endpoint files in the governed Go project."""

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


def to_snake_json(name: str) -> str:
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


def build_request_fields(fields: list[dict]) -> str:
    lines = []
    for f in fields:
        json_name = to_snake_json(f["name"])
        lines.append(f'\t{f["name"]} {go_type(f["type"])} `json:"{json_name}" binding:"required"`')
    return "\n".join(lines)


def build_response_fields(fields: list[dict]) -> str:
    lines = []
    for f in fields:
        json_name = to_snake_json(f["name"])
        lines.append(f'\t{f["name"]} {go_type(f["type"])} `json:"{json_name}"`')
    return "\n".join(lines)


def build_command_mapping(fields: list[dict]) -> str:
    lines = []
    for f in fields:
        lines.append(f"\t\t{f['name']}: req.{f['name']},")
    return "\n".join(lines)


def build_response_mapping(fields: list[dict]) -> str:
    lines = []
    for f in fields:
        lines.append(f"\t\t{f['name']}: result.{f['name']},")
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
    parser.add_argument("--action", required=True)
    parser.add_argument("--method", required=True)
    parser.add_argument("--route", required=True)
    parser.add_argument("--request-fields", required=True)
    parser.add_argument("--response-fields", required=True)
    args = parser.parse_args()

    req_fields = json.loads(args.request_fields)
    resp_fields = json.loads(args.response_fields)
    snake = pascal_to_snake(args.name)
    action_snake = pascal_to_snake(args.action)

    http_dir = Path(args.target_dir) / "internal" / "adapters" / "http"
    handler_dir = http_dir / "handler"
    request_dir = http_dir / "request"
    response_dir = http_dir / "response"
    for d in [handler_dir, request_dir, response_dir]:
        d.mkdir(parents=True, exist_ok=True)

    replacements = {
        "{name}": snake,
        "{Name}": args.name,
        "{action}": action_snake,
        "{Action}": args.action,
        "{method}": args.method,
        "{route}": args.route,
        "{fields}": "",
        "{command_mapping}": build_command_mapping(req_fields),
        "{response_mapping}": build_response_mapping(resp_fields),
    }

    files = [
        (handler_dir / f"{snake}_http_handler.go", "http_handler.go.tmpl", replacements),
    ]

    req_repl = dict(replacements, **{"{fields}": build_request_fields(req_fields)})
    files.append((request_dir / f"{action_snake}_{snake}_request.go", "request.go.tmpl", req_repl))

    resp_repl = dict(replacements, **{"{fields}": build_response_fields(resp_fields)})
    files.append((response_dir / f"{action_snake}_{snake}_response.go", "response.go.tmpl", resp_repl))

    generated = []
    for output_path, tmpl_name, repl in files:
        if output_path.exists():
            print(f"ERROR: file already exists: {output_path}", file=sys.stderr)
            sys.exit(1)
        content = load_template(tmpl_name)
        for key, val in repl.items():
            content = content.replace(key, val)
        output_path.write_text(content)
        print(f"Created: {output_path}")
        generated.append(str(output_path.relative_to(Path(args.target_dir))))

    error_path = handler_dir / "error_handler.go"
    if not error_path.exists():
        content = load_template("error_handler.go.tmpl")
        error_path.write_text(content)
        print(f"Created: {error_path}")
        generated.append(str(error_path.relative_to(Path(args.target_dir))))

    print(json.dumps({"status": "ok", "files": generated}))


if __name__ == "__main__":
    main()