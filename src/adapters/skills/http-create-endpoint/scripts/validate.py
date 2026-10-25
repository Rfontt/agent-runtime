"""Validate inputs for http-create-endpoint skill."""

import argparse
import json
import os
import re
import sys

GO_IDENTIFIER = re.compile(r"^[A-Z][a-zA-Z0-9]*$")
VALID_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH"}
ALLOWED_TYPES = {"string", "int", "int64", "float64", "bool", "time.Time"}


def validate_name(name: str) -> list[str]:
    errors = []
    if not GO_IDENTIFIER.match(name):
        errors.append(f"name '{name}' is not a valid Go identifier")
    return errors


def validate_action(action: str) -> list[str]:
    errors = []
    if not GO_IDENTIFIER.match(action):
        errors.append(f"action '{action}' is not a valid Go identifier")
    return errors


def validate_method(method: str) -> list[str]:
    errors = []
    if method.upper() not in VALID_METHODS:
        errors.append(f"method '{method}' is not valid. Allowed: {sorted(VALID_METHODS)}")
    return errors


def validate_route(route: str) -> list[str]:
    errors = []
    if not route.startswith("/"):
        errors.append(f"route '{route}' must start with '/'")
    return errors


def validate_fields(fields: list[dict], label: str) -> list[str]:
    errors = []
    seen = set()
    for f in fields:
        fname = f.get("name", "")
        ftype = f.get("type", "")
        if not GO_IDENTIFIER.match(fname):
            errors.append(f"{label} field '{fname}' is not a valid Go identifier")
        if fname.lower() in seen:
            errors.append(f"duplicate {label} field '{fname}'")
        seen.add(fname.lower())
        if ftype not in ALLOWED_TYPES:
            errors.append(f"{label} field '{fname}' has unsupported type '{ftype}'")
    return errors


def validate_target(target_dir: str, name: str, route: str) -> list[str]:
    errors = []
    http_dir = os.path.join(target_dir, "internal", "adapters", "http")
    if not os.path.isdir(http_dir):
        errors.append(f"HTTP adapter directory not found: {http_dir}")

    router_path = os.path.join(http_dir, "router.go")
    if not os.path.isfile(router_path):
        errors.append(f"router.go not found: {router_path}")
    else:
        content = open(router_path).read()
        if "gin.Engine" not in content:
            errors.append("router.go does not use gin.Engine")
        route_str = f'"{route}"'
        if route_str in content:
            errors.append(f"route '{route}' is already registered in router.go")

    snake = pascal_to_snake(name)
    app_cmd_dir = os.path.join(target_dir, "internal", "application", snake, "command")
    if not os.path.isdir(app_cmd_dir):
        errors.append(f"use case not found at: {app_cmd_dir}")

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
    parser.add_argument("--name", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--method", required=True)
    parser.add_argument("--route", required=True)
    parser.add_argument("--request-fields", required=True)
    parser.add_argument("--response-fields", required=True)
    args = parser.parse_args()

    try:
        req_fields = json.loads(args.request_fields)
        resp_fields = json.loads(args.response_fields)
    except json.JSONDecodeError as e:
        print(json.dumps({"valid": False, "errors": [f"invalid fields JSON: {e}"]}))
        sys.exit(1)

    errors = []
    errors.extend(validate_name(args.name))
    errors.extend(validate_action(args.action))
    errors.extend(validate_method(args.method))
    errors.extend(validate_route(args.route))
    errors.extend(validate_fields(req_fields, "request"))
    errors.extend(validate_fields(resp_fields, "response"))
    errors.extend(validate_target(args.target_dir, args.name, args.route))

    if errors:
        print(json.dumps({"valid": False, "errors": errors}))
        sys.exit(1)

    print(json.dumps({"valid": True}))
    sys.exit(0)


if __name__ == "__main__":
    main()