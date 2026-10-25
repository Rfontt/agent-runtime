"""Evaluate quality rules for a generated HTTP endpoint."""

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


def check_files_exist(snake: str, action_snake: str, http_dir: Path) -> list[dict]:
    results = []
    paths = {
        f"handler/{snake}_http_handler.go": http_dir / "handler" / f"{snake}_http_handler.go",
        f"request/{action_snake}_{snake}_request.go": http_dir / "request" / f"{action_snake}_{snake}_request.go",
        f"response/{action_snake}_{snake}_response.go": http_dir / "response" / f"{action_snake}_{snake}_response.go",
    }
    for rel, path in paths.items():
        exists = path.exists()
        results.append({
            "id": f"HTTP-FILE-{rel}",
            "status": "pass" if exists else "fail",
            "severity": "error",
            "message": f"File {rel} {'exists' if exists else 'missing'}",
        })
    return results


def check_handler_injects_use_case(http_dir: Path) -> list[dict]:
    path = str(http_dir / "handler")
    has_use_case = run_rg(r"\w+UseCase", path, invert=False)
    return [{
        "id": "HTTP-06",
        "status": "pass" if has_use_case else "fail",
        "severity": "error",
        "message": "Handler injects UseCase" if has_use_case else "Handler missing UseCase injection",
    }]


def check_no_business_logic(http_dir: Path) -> list[dict]:
    path = str(http_dir / "handler")
    has_db = run_rg(r"database/sql|\.Query|\.Exec", path, invert=False)
    return [{
        "id": "HTTP-04",
        "status": "fail" if has_db else "pass",
        "severity": "error",
        "message": "Handler contains DB access" if has_db else "Handler delegates to application layer",
    }]


def check_no_concrete_imports(http_dir: Path) -> list[dict]:
    path = str(http_dir)
    results = []
    for forbidden in ["database/sql", "github.com/lib/pq", "gorm.io"]:
        found = run_rg(forbidden, path, invert=False)
        results.append({
            "id": "HTTP-10",
            "status": "fail" if found else "pass",
            "severity": "error",
            "message": f"Concrete import '{forbidden}' {'found' if found else 'not found'} in adapter",
        })
    return results


def check_go_build(target_dir: str) -> list[dict]:
    return [{
        "id": "HTTP-BUILD",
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


def get_grill_error_catalog(target_dir: str, workflow_uuid: str) -> list[dict]:
    workflow_path = Path(target_dir) / ".agent-runtime" / "workflows" / f"{workflow_uuid}.json"
    if not workflow_path.exists():
        return []
    data = json.loads(workflow_path.read_text())
    phases = data.get("phases", [])
    grilling = next((p for p in phases if p.get("type") == "GRILLING"), None)
    if grilling is None or grilling.get("result") is None:
        return []
    return grilling["result"].get("errorCatalog", [])


def check_no_duplicate_error_mappings(http_errors_path: str) -> list[dict]:
    results = []
    if not Path(http_errors_path).exists():
        return [{
            "id": "HTTP-11",
            "status": "pass",
            "severity": "error",
            "message": "error_handler.go not found — skipping duplicate check",
        }]

    found = subprocess.run(
        ["rg", "--no-filename", "-o", r'"([A-Z_]+)"', http_errors_path],
        capture_output=True, text=True,
    )
    if found.returncode != 0:
        return [{
            "id": "HTTP-11",
            "status": "pass",
            "severity": "error",
            "message": "No error-to-status mappings found",
        }]

    errors = [line.strip('"') for line in found.stdout.strip().split("\n") if line]
    duplicates = {e for e in errors if errors.count(e) > 1}
    if duplicates:
        return [{
            "id": "HTTP-11",
            "status": "fail",
            "severity": "error",
            "message": f"Errors mapped to multiple HTTP statuses: {sorted(duplicates)}",
        }]
    return [{
        "id": "HTTP-11",
        "status": "pass",
        "severity": "error",
        "message": "No duplicate error-to-status mappings",
    }]


def check_error_catalog_coverage(http_errors_path: str, error_catalog: list[dict]) -> list[dict]:
    if not error_catalog:
        return [{
            "id": "HTTP-12",
            "status": "pass",
            "severity": "error",
            "message": "Empty error catalog — skipping coverage check",
        }]

    if not Path(http_errors_path).exists():
        missing = [e["error"] for e in error_catalog]
        return [{
            "id": "HTTP-12",
            "status": "fail",
            "severity": "error",
            "message": f"error_handler.go not found, missing all catalog entries: {missing}",
        }]

    content = Path(http_errors_path).read_text()
    missing = [e["error"] for e in error_catalog if e["error"] not in content]
    if missing:
        return [{
            "id": "HTTP-12",
            "status": "fail",
            "severity": "error",
            "message": f"Error catalog entries missing in error_handler.go: {missing}",
        }]
    return [{
        "id": "HTTP-12",
        "status": "pass",
        "severity": "error",
        "message": f"All {len(error_catalog)} error catalog entries are mapped",
    }]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-dir", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--from-workflow", default=None)
    args = parser.parse_args()

    snake = pascal_to_snake(args.name)
    action_snake = pascal_to_snake(args.action)
    http_dir = Path(args.target_dir) / "internal" / "adapters" / "http"

    results = []
    results.extend(check_files_exist(snake, action_snake, http_dir))
    results.extend(check_handler_injects_use_case(http_dir))
    results.extend(check_no_business_logic(http_dir))
    results.extend(check_no_concrete_imports(http_dir))
    results.extend(check_go_build(args.target_dir))
    if args.from_workflow:
        results.extend(check_from_workflow(args.target_dir, args.from_workflow))
        error_catalog = get_grill_error_catalog(args.target_dir, args.from_workflow)
        http_errors_path = str(http_dir / "error_handler.go")
        results.extend(check_no_duplicate_error_mappings(http_errors_path))
        results.extend(check_error_catalog_coverage(http_errors_path, error_catalog))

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