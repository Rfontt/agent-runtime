"""Execute one step of an approved plan against the real target.

The step is created from the templates in references/implement.json, its updates are
applied through apply_ops against the files that exist now, and its acceptance commands
run in the target. Everything is preflighted before the first write: a missing template,
a file that already exists or an anchor that no longer resolves stops the step with
nothing written. The step entry is appended to the result draft the persist step reads.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))

import apply_ops
from implement_rules import (
    APPLIED,
    FAILED,
    PASSED,
    UNIQUE,
    ImplementRuleError,
    catalog_warnings,
    empty_draft,
    fail,
    load_config,
    plan_problems,
    record_step,
    render_template,
    resolve_scope,
    schedule_lines,
    step_by_order,
    target_root,
    template_for,
    template_values,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Execute one step of an approved plan.")
    parser.add_argument("planfile")
    parser.add_argument("order", nargs="?", help="order of the step to execute")
    parser.add_argument("--schedule", action="store_true", help="print the schedule and exit")
    parser.add_argument("--out", help="result draft file (default: <planfile>.result.json)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        plan = json.loads(Path(args.planfile).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print("planfile: cannot read {path}: {error}".format(path=args.planfile, error=error), file=sys.stderr)
        sys.exit(2)

    problems = plan_problems(plan)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        sys.exit(2)

    if args.schedule:
        for warning in catalog_warnings(plan.get("team") or []):
            print(warning, file=sys.stderr)
        for line in schedule_lines(plan):
            print(line)
        return

    if args.order is None:
        print("usage: run-step.py <planfile> <order> | run-step.py <planfile> --schedule", file=sys.stderr)
        sys.exit(2)

    try:
        order = int(args.order)
    except (TypeError, ValueError):
        print("order: {value} is not a step order".format(value=args.order), file=sys.stderr)
        sys.exit(2)

    config = load_config()
    try:
        step = step_by_order(plan, order)
        root = target_root(plan, config)
        problems = preflight(step, root, config)
    except ImplementRuleError as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)

    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        sys.exit(1)

    try:
        created_folders = create_folders(step, root)
        created_files = create_files(step, root, config)
        touched = apply_updates(step, root)
    except ImplementRuleError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    files = unique(created_files + touched)
    acceptance = run_acceptance(step, root)
    status = APPLIED if all(line["status"] == PASSED for line in acceptance) else FAILED

    entry = {
        "order": step["order"],
        "agent": step["agent"],
        "status": status,
        "files": files,
        "acceptance": acceptance,
    }
    draft_path = Path(args.out or str(args.planfile) + ".result.json")
    write_draft(draft_path, plan, entry)

    print(
        "step {order} | {agent} | {status} | {folders} folders, {files} files, {updates} updates | {passed}/{total} acceptance".format(
            order=step["order"],
            agent=step["agent"],
            status=status,
            folders=len(created_folders),
            files=len(created_files),
            updates=len(touched),
            passed=len([line for line in acceptance if line["status"] == PASSED]),
            total=len(step["acceptance"]),
        ),
        file=sys.stderr,
    )
    print(json.dumps(entry, indent=2))
    sys.exit(0 if status == APPLIED else 1)


def preflight(step: dict, root: Path, config: dict) -> List[str]:
    problems = []

    for entry in step.get("new_files") or []:
        relative = str(entry.get("path"))
        try:
            template_for(config, str(entry.get("kind")))
        except ImplementRuleError as error:
            problems.append("{path}: {error}".format(path=relative, error=error))
        if (root / relative).exists():
            problems.append(
                "FILE_EXISTS: {path} already exists in the target; the plan is stale".format(path=relative)
            )

    for entry in step.get("updates") or []:
        relative = str(entry.get("path"))
        if not (root / relative).is_file():
            problems.append(
                "FILE_MISSING: {path} does not exist in the target; the plan is stale".format(path=relative)
            )
            continue
        try:
            resolved = resolve_scope(
                root, relative, str(entry.get("scope")), str(entry.get("anchor"))
            )
        except ImplementRuleError as error:
            problems.append(str(error))
            continue
        if resolved["resolution"] != UNIQUE:
            problems.append(
                "ANCHOR_{resolution}: step {order} | {path} | {op} | {detail}".format(
                    resolution=str(resolved["resolution"]).upper(),
                    order=step.get("order"),
                    path=relative,
                    op=entry.get("op"),
                    detail=resolved["detail"],
                )
            )

    return problems


def create_folders(step: dict, root: Path) -> List[str]:
    created = []
    for folder in step.get("new_folders") or []:
        relative = str(folder)
        path = root / relative
        if not path.is_dir():
            path.mkdir(parents=True, exist_ok=True)
            created.append(relative)
    return created


def create_files(step: dict, root: Path, config: dict) -> List[str]:
    created = []
    for entry in step.get("new_files") or []:
        relative = str(entry.get("path"))
        path = root / relative
        if path.exists():
            raise fail(
                "FILE_EXISTS",
                "{path} already exists in the target; the plan is stale".format(path=relative),
            )
        template = template_for(config, str(entry.get("kind")))
        content = render_template(
            template.read_text(encoding="utf-8"),
            template_values(relative, step, entry),
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        created.append(relative)
    return created


def apply_updates(step: dict, root: Path) -> List[str]:
    texts: Dict[str, str] = {}
    touched: List[str] = []

    for entry in step.get("updates") or []:
        relative = str(entry.get("path"))
        if relative not in texts:
            texts[relative] = (root / relative).read_text(encoding="utf-8")
        try:
            texts[relative] = apply_ops.apply_update(texts[relative], entry)
        except apply_ops.OpError as error:
            raise fail(
                "UPDATE_FAILED",
                "step {order} | {path} | {op} | {error}".format(
                    order=step.get("order"), path=relative, op=entry.get("op"), error=error
                ),
            )
        if relative not in touched:
            touched.append(relative)

    for relative, text in texts.items():
        (root / relative).write_text(text, encoding="utf-8")

    return touched


def run_acceptance(step: dict, root: Path) -> List[dict]:
    results = []
    for position, command in enumerate(step.get("acceptance") or [], start=1):
        completed = subprocess.run(
            str(command), shell=True, cwd=str(root), capture_output=True, text=True
        )
        status = PASSED if completed.returncode == 0 else FAILED
        results.append({"command": str(command), "status": status})
        if status == FAILED:
            print(
                "acceptance: step {order} line {position} failed (exit {code}): {command}".format(
                    order=step.get("order"),
                    position=position,
                    code=completed.returncode,
                    command=command,
                ),
                file=sys.stderr,
            )
            detail = first_line(completed.stderr or completed.stdout)
            if detail:
                print(detail, file=sys.stderr)
            break
    return results


def first_line(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[0] if lines else ""


def unique(values: List[str]) -> List[str]:
    seen = []
    for value in values:
        if value not in seen:
            seen.append(value)
    return seen


def write_draft(path: Path, plan: dict, entry: dict) -> None:
    draft = empty_draft(plan)
    if path.is_file():
        try:
            draft = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            print("draft: cannot read {path}: {error}".format(path=path, error=error), file=sys.stderr)
            sys.exit(2)
        for field, expected in (
            ("workflowId", str(plan.get("workflowId"))),
            ("sourcePhaseId", str(plan.get("phaseId"))),
        ):
            if draft.get(field) != expected:
                print(
                    "draft {field} is {actual}, expected {expected}".format(
                        field=field, actual=draft.get(field), expected=expected
                    ),
                    file=sys.stderr,
                )
                sys.exit(2)

    record_step(draft, entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(draft, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
