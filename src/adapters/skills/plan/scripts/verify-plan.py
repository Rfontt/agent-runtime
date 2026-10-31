"""Dry-run a plan against a temporary mirror of the governed project.

Every op is applied in steps order to a copy of the target, then gofmt and go build run
inside the copy. Nothing is written to the target: the mirror is deleted on exit. One
line per op reports ok, ambiguous, missing or build-failed, and any line that is not ok
fails the script.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import apply_ops
from plan_result import validate_result
from plan_rules import PlanRuleError, load_config, require_layout

OK = "ok"
AMBIGUOUS = "ambiguous"
MISSING = "missing"
FAILED = "build-failed"

GO_SUFFIX = ".go"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Dry-run a plan in a temporary mirror.")
    parser.add_argument("planfile")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        plan = json.loads(Path(args.planfile).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print("planfile: cannot read {path}: {error}".format(path=args.planfile, error=error), file=sys.stderr)
        sys.exit(2)

    errors = validate_result(plan)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        sys.exit(2)

    config = load_config()
    format_command = config["verification"]["format"]
    build_command = config["verification"]["build"]

    for tool in (format_command[0], build_command[0]):
        if shutil.which(tool) is None:
            print(
                "verify-plan needs {tool} on PATH and could not find it; nothing was skipped".format(tool=tool),
                file=sys.stderr,
            )
            sys.exit(2)

    try:
        root = require_layout(Path(str(plan["target"]["root"])), config)
    except PlanRuleError as error:
        print("target: " + str(error), file=sys.stderr)
        sys.exit(2)

    with tempfile.TemporaryDirectory(prefix="plan-verify-") as scratch:
        mirror = Path(scratch) / "project"
        copy_tree(root, mirror, config)
        lines, affected = apply_steps(plan, mirror)
        lines.extend(run_format(format_command, mirror, affected))

        built = run_build(build_command, mirror)
        if built is not None:
            lines.append(("build", " ".join(build_command), build_command[0], FAILED, built))

    print_lines(lines)
    ops = [line for line in lines if str(line[0]).isdigit()]
    failed_ops = [line for line in ops if line[3] != OK]
    failed_checks = [line for line in lines if line[3] != OK]
    print(
        "verify: {ops} ops applied, {failed_ops} failed ops, {failed_checks} failed checks".format(
            ops=len(ops),
            failed_ops=len(failed_ops),
            failed_checks=len(failed_checks),
        )
    )
    sys.exit(1 if failed_checks else 0)


def copy_tree(root: Path, mirror: Path, config: dict) -> None:
    skip = set(config.get("mirror", {}).get("skip", []))
    shutil.copytree(root, mirror, ignore=shutil.ignore_patterns(*skip) if skip else None)


def apply_steps(plan: dict, mirror: Path) -> Tuple[List[Tuple], List[str]]:
    lines = []
    affected = []

    for step in sorted(plan["steps"], key=lambda entry: entry["order"]):
        for folder in step["new_folders"]:
            (mirror / folder).mkdir(parents=True, exist_ok=True)

        for entry in step["new_files"]:
            path = mirror / entry["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text(stub(entry["path"]), encoding="utf-8")
            if entry["path"].endswith(GO_SUFFIX):
                affected.append(entry["path"])

        for entry in step["updates"]:
            path = mirror / entry["path"]
            try:
                text = path.read_text(encoding="utf-8")
            except OSError as error:
                lines.append((step["order"], entry["path"], entry["op"], MISSING, str(error)))
                continue
            located = apply_ops.locate(text, str(entry["anchor"]), int(entry.get("line_hint") or 0))
            if located["resolution"] != apply_ops.UNIQUE:
                lines.append(
                    (
                        step["order"],
                        entry["path"],
                        entry["op"],
                        located["resolution"],
                        "anchor {anchor!r} matched {matches} locations".format(
                            anchor=entry["anchor"], matches=located["matches"]
                        ),
                    )
                )
                continue
            try:
                updated = apply_ops.apply_update(text, entry)
            except apply_ops.OpError as error:
                lines.append((step["order"], entry["path"], entry["op"], FAILED, str(error)))
                continue
            path.write_text(updated, encoding="utf-8")
            lines.append((step["order"], entry["path"], entry["op"], OK, "line {line}".format(line=located["start"] + 1)))
            if entry["path"] not in affected:
                affected.append(entry["path"])

    return lines, affected


def stub(relative: str) -> str:
    if not relative.endswith(GO_SUFFIX):
        return ""
    package = Path(relative).parent.name.replace("-", "_").lower()
    return "package " + package + "\n"


def run_format(command: List[str], mirror: Path, affected: List[str]) -> List[Tuple]:
    lines = []
    for relative in [path for path in affected if path.endswith(GO_SUFFIX)]:
        target = mirror / relative
        completed = subprocess.run(command + [str(target)], capture_output=True, text=True)
        if completed.returncode != 0:
            detail = first_line(completed.stderr or completed.stdout) or "exit " + str(completed.returncode)
            lines.append(("format", relative, command[0], FAILED, "cannot parse: " + detail.replace(str(target), relative)))
        elif completed.stdout.strip():
            lines.append(("format", relative, command[0], FAILED, "would reformat the file"))
    return lines


def run_build(command: List[str], mirror: Path):
    completed = subprocess.run(command, cwd=str(mirror), capture_output=True, text=True)
    if completed.returncode == 0:
        return None
    return build_detail(completed.stderr or completed.stdout) or "exit " + str(completed.returncode)


def build_detail(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    located = [line for line in lines if ".go:" in line]
    return (located or lines or [""])[0]


def first_line(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[0] if lines else ""


def print_lines(lines: List[Tuple]) -> None:
    for order, path, op, status, detail in lines:
        print(
            "step {order} | {path} | {op} | {status} | {detail}".format(
                order=order, path=path, op=op, status=status, detail=detail
            )
        )


if __name__ == "__main__":
    main()
