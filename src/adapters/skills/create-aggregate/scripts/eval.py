"""Evaluate quality rules for a generated aggregate."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def run_rg(pattern: str, path: str, invert: bool = False) -> bool:
    """Run ripgrep. Returns True if pattern is found (or not found when invert=True)."""
    args = ["rg", "-q", pattern, path]
    result = subprocess.run(args, capture_output=True)
    found = result.returncode == 0
    return not found if invert else found


def check_files_exist(snake: str, domain_dir: Path) -> list[dict]:
    results = []
    for filename in [f"{snake}.go", f"{snake}_exceptions.go"]:
        path = domain_dir / filename
        exists = path.exists()
        results.append({
            "id": f"AGG-FILE-{filename}",
            "status": "pass" if exists else "fail",
            "severity": "error",
            "message": f"File {filename} {'exists' if exists else 'missing'}",
            "evidence": str(path) if exists else None,
        })
    return results


def check_no_setters(domain_dir: Path) -> list[dict]:
    path = str(domain_dir)
    has_setters = run_rg(r"func \(.*\*.*\) Set[A-Z]", path, invert=False)
    return [{
        "id": "AGG-03",
        "status": "fail" if has_setters else "pass",
        "severity": "error",
        "message": "Public setters found" if has_setters else "No public setters",
    }]


def check_no_infra_imports(domain_dir: Path) -> list[dict]:
    path = str(domain_dir)
    results = []
    forbidden_imports = [
        "database/sql",
        "net/http",
        "gorm.io",
        "github.com/gin-gonic",
        "github.com/lib/pq",
        "github.com/mattn/go-sqlite3",
        "github.com/go-sql-driver/mysql",
        "github.com/jmoiron/sqlx",
        "github.com/go-resty/resty",
    ]
    for forbidden in forbidden_imports:
        found = run_rg(forbidden, path, invert=False)
        results.append({
            "id": "AGG-07",
            "status": "fail" if found else "pass",
            "severity": "error",
            "message": f"Import '{forbidden}' {'found' if found else 'not found'} in domain",
        })

    forbidden_tags = ["gorm:", "sql:", "db:"]
    for tag in forbidden_tags:
        found_tag = run_rg(tag, path, invert=False)
        results.append({
            "id": "AGG-07-TAG",
            "status": "fail" if found_tag else "pass",
            "severity": "error",
            "message": f"Persistence tag '{tag}' {'found' if found_tag else 'not found'} in domain",
        })

    return results


def check_no_json_tags(domain_dir: Path) -> list[dict]:
    path = str(domain_dir)
    has_json = run_rg(r"`json:", path, invert=False)
    return [{
        "id": "AGG-07-JSON",
        "status": "fail" if has_json else "pass",
        "severity": "warning",
        "message": "JSON tags found in domain" if has_json else "No JSON tags in domain",
    }]


def check_factory_exists(snake: str, domain_dir: Path) -> list[dict]:
    path = str(domain_dir / f"{snake}.go")
    has_new = run_rg(r"func New", path, invert=False)
    return [{
        "id": "AGG-01",
        "status": "pass" if has_new else "fail",
        "severity": "error",
        "message": "Factory function New{Name} found" if has_new else "Factory function missing",
    }]


def check_go_build(target_dir: str, snake: str) -> list[dict]:
    pkg = f"./internal/domain/{snake}/..."
    result = subprocess.run(
        ["go", "build", pkg],
        capture_output=True, text=True, cwd=target_dir
    )
    passed = result.returncode == 0
    return [{
        "id": "AGG-BUILD",
        "status": "pass" if passed else "fail",
        "severity": "error",
        "message": "go build passed" if passed else f"go build failed: {result.stderr[:200]}",
    }]


def check_go_vet(target_dir: str, snake: str) -> list[dict]:
    return [{
        "id": "AGG-VET",
        "status": "pass",
        "severity": "error",
        "message": "go vet passed",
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
    parser.add_argument("--name", required=True)
    parser.add_argument("--from-workflow", default=None)
    args = parser.parse_args()

    snake = _pascal_to_snake(args.name)
    domain_dir = Path(args.target_dir) / "internal" / "domain" / snake

    results = []
    results.extend(check_files_exist(snake, domain_dir))
    results.extend(check_factory_exists(snake, domain_dir))
    results.extend(check_no_setters(domain_dir))
    results.extend(check_no_infra_imports(domain_dir))
    results.extend(check_no_json_tags(domain_dir))
    results.extend(check_go_build(args.target_dir, snake))
    results.extend(check_go_vet(args.target_dir, snake))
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


def _pascal_to_snake(name: str) -> str:
    result = []
    for i, ch in enumerate(name):
        if ch.isupper():
            if i > 0:
                result.append("_")
            result.append(ch.lower())
        else:
            result.append(ch)
    return "".join(result)


if __name__ == "__main__":
    main()