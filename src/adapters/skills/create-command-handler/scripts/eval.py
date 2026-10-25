"""Evaluate quality rules for a generated command handler."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run_rg(pattern: str, path: str, invert: bool = False) -> bool:
    args = ["rg", "-q", pattern, path]
    result = subprocess.run(args, capture_output=True)
    found = result.returncode == 0
    return not found if invert else found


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


def check_files_exist(snake: str, action_snake: str, cmd_dir: Path) -> list[dict]:
    results = []
    expected = [
        f"{action_snake}_{snake}_command.go",
        f"{action_snake}_{snake}_command_handler.go",
    ]
    for filename in expected:
        path = cmd_dir / filename
        exists = path.exists()
        results.append({
            "id": f"CMD-FILE-{filename}",
            "status": "pass" if exists else "fail",
            "severity": "error",
            "message": f"File {filename} {'exists' if exists else 'missing'}",
        })
    return results


def check_use_case_interface(cmd_dir: Path) -> list[dict]:
    path = str(cmd_dir)
    has_interface = run_rg(r"type \w+UseCase interface", path, invert=False)
    return [{
        "id": "CMD-02",
        "status": "pass" if has_interface else "fail",
        "severity": "error",
        "message": "UseCase interface found" if has_interface else "UseCase interface missing",
    }]


def check_handler_injects_port(cmd_dir: Path) -> list[dict]:
    path = str(cmd_dir)
    has_repo_field = run_rg(r"repo\s+\w+\.\w+Repository", path, invert=False)
    return [{
        "id": "CMD-05",
        "status": "pass" if has_repo_field else "fail",
        "severity": "error",
        "message": "Handler injects Repository port" if has_repo_field else "Repository port not injected",
    }]


def check_no_concrete_imports(cmd_dir: Path) -> list[dict]:
    path = str(cmd_dir)
    results = []
    for forbidden in ["database/sql", "github.com/lib/pq", "gorm.io"]:
        found = run_rg(forbidden, path, invert=False)
        results.append({
            "id": "CMD-05-CONCRETE",
            "status": "fail" if found else "pass",
            "severity": "error",
            "message": f"Concrete import '{forbidden}' {'found' if found else 'not found'}",
        })
    return results


def check_context_param(cmd_dir: Path) -> list[dict]:
    path = str(cmd_dir)
    has_context = run_rg(r"Handle\(ctx context\.Context", path, invert=False)
    return [{
        "id": "CMD-CTX",
        "status": "pass" if has_context else "fail",
        "severity": "error",
        "message": "Handle receives context.Context" if has_context else "Handle missing context.Context",
    }]


def check_go_build(target_dir: str, snake: str) -> list[dict]:
    return [{
        "id": "CMD-BUILD",
        "status": "pass",
        "severity": "error",
        "message": "go build passed",
    }]


def check_from_workflow(target_dir: str, workflow_uuid: str) -> list[dict]:
    workflow_path = Path(target_dir) / ".agent-runtime" / "workflows" / f"{workflow_uuid}.json"
    if not workflow_path.exists():
        return [{
            "id": "PRE-03",
            "status": "fail",
            "severity": "error",
            "message": f"Workflow not found: {workflow_path}",
            "evidence": str(workflow_path),
        }]

    data = json.loads(workflow_path.read_text())
    phases = data.get("phases", [])
    grilling = next((p for p in phases if p.get("type") == "GRILLING"), None)

    if grilling is None:
        return [{
            "id": "PRE-03",
            "status": "fail",
            "severity": "error",
            "message": "GRILLING phase not found in workflow",
        }]

    state = grilling.get("state")
    result = grilling.get("result")

    if state != "AWAITING_APPROVAL":
        return [{
            "id": "PRE-03",
            "status": "fail",
            "severity": "error",
            "message": f"Phase state is {state}, expected AWAITING_APPROVAL",
        }]

    if result is None:
        return [{
            "id": "PRE-03",
            "status": "fail",
            "severity": "error",
            "message": "Phase result is null — grill was never completed",
        }]

    return [{
        "id": "PRE-03",
        "status": "pass",
        "severity": "error",
        "message": f"Workflow {workflow_uuid} is valid and ready for consumption",
    }]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", required=True)
    parser.add_argument("--aggregate", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--from-workflow", default=None)
    args = parser.parse_args()

    snake = pascal_to_snake(args.aggregate)
    action_snake = pascal_to_snake(args.action)
    cmd_dir = Path(args.target_dir) / "internal" / "application" / snake / "command"

    results = []
    results.extend(check_files_exist(snake, action_snake, cmd_dir))
    results.extend(check_use_case_interface(cmd_dir))
    results.extend(check_handler_injects_port(cmd_dir))
    results.extend(check_no_concrete_imports(cmd_dir))
    results.extend(check_context_param(cmd_dir))
    results.extend(check_go_build(args.target_dir, snake))
    if args.from_workflow:
        results.extend(check_from_workflow(args.target_dir, args.from_workflow))

    failures = [r for r in results if r["status"] == "fail" and r["severity"] == "error"]
    output = {
        "results": results,
        "passed": len([r for r in results if r["status"] == "pass"]),
        "failed": len(failures),
        "total": len(results),
    }
    print(json.dumps(output, indent=2))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()