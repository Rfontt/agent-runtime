#!/usr/bin/env python3
"""Prove that every layer lint config rejects the violation it exists for.

A boundary rule that never fails is decoration. Each case builds a throwaway Go module with one
violation, runs the real layer config against it, and asserts the layer failed naming the rule id.

Usage: python3 .agent-runtime/lint/eval/run_eval.py [--case <id>]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINT_DIR = HERE.parent
VALIDATIONS_HARNESS = LINT_DIR.parent / "validations"
sys.path.insert(0, str(VALIDATIONS_HARNESS))

from harness import expect  # noqa: E402  - the shared rule-eval harness

PLANNING = {
    "kinds": [
        {"layer": "domain", "files": [{"path": "internal/domain/{slug}/aggregate.go"}]},
        {"layer": "application", "files": [{"path": "internal/application/{slug}/command_handler.go"}]},
        {"layer": "adapters", "files": [{"path": "internal/adapters/http/handler/endpoint.go"}]},
    ]
}

# id, layer that must fail, rule id that must be named, file written, contents
CASES = [
    ("VCONF-DOMAIN-01", "LINT-domain", "DOMAIN-ARCH-01", "internal/domain/account/bad.go",
     'package account\n\nimport _ "net/http"\n'),
    ("VCONF-DOMAIN-02", "LINT-domain", "DOMAIN-ARCH-01", "internal/domain/account/bad.go",
     'package account\n\nimport _ "database/sql"\n'),
    ("VCONF-APPLICATION-01", "LINT-application", "APPLICATION-ARCH-01", "internal/application/account/bad.go",
     'package account\n\nimport _ "database/sql"\n'),
    ("VCONF-ADAPTERS-HTTP-01", "LINT-adapters-http-request", "ADAPTERS-HTTP-CONV-01",
     "internal/adapters/http/request/bad.go",
     'package request\n\nimport _ "example.com/fixture/internal/application/account"\n'),
    ("VCONF-ADAPTERS-HTTP-02", "LINT-adapters-http-response", "ADAPTERS-HTTP-CONV-01",
     "internal/adapters/http/response/bad.go",
     'package response\n\nimport _ "example.com/fixture/internal/domain/account"\n'),
]


def fixture(root: Path) -> None:
    (root / "go.mod").write_text("module example.com/fixture\n\ngo 1.25\n", encoding="utf-8")
    (root / ".agent-runtime").mkdir(parents=True, exist_ok=True)
    (root / ".agent-runtime" / "planning.json").write_text(json.dumps(PLANNING, indent=2), encoding="utf-8")
    target_lint = root / ".agent-runtime" / "lint"
    target_lint.mkdir(parents=True, exist_ok=True)
    for script in ("generate.py", "run.py"):
        shutil.copy2(LINT_DIR / script, target_lint / script)
    subprocess.run([sys.executable, str(target_lint / "generate.py"), "--target", str(root)],
                   check=True, capture_output=True)
    # the packages a violation imports must exist, or the run fails on typechecking instead of on the rule
    for package in ("internal/domain/account", "internal/application/account"):
        directory = root / package
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "doc.go").write_text(f"package {directory.name}\n", encoding="utf-8")
    mapping = json.loads((target_lint / "layers.json").read_text(encoding="utf-8"))
    for entry in mapping.values():
        for package in entry["packages"]:
            directory = root / package.removeprefix("./").removesuffix("/...")
            directory.mkdir(parents=True, exist_ok=True)
            name = directory.name
            (directory / "doc.go").write_text(f"package {name}\n", encoding="utf-8")


def clean_run(root: Path) -> dict:
    completed = subprocess.run(
        [sys.executable, str(root / ".agent-runtime" / "lint" / "run.py"), "--target", str(root), "--json"],
        capture_output=True, text=True, check=False,
    )
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"results": [], "error": completed.stderr[-400:]}


def rejects(layer: str, rule: str, relative: str, contents: str) -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        fixture(root)
        baseline = clean_run(root)
        if baseline.get("failed", 1) != 0:
            return f"the clean fixture already fails: {baseline.get('error') or baseline}"
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
        outcome = clean_run(root)
        failed = [entry for entry in outcome.get("results", []) if entry.get("status") == "fail"]
        if not any(entry["id"] == layer for entry in failed):
            return f"{layer} did not fail; failing layers: {[entry['id'] for entry in failed]}"
        texts = " ".join(issue.get("text", "") for entry in failed for issue in entry.get("issues", []))
        return expect(rule in texts, f"{layer} failed without naming {rule}: {texts[:200]}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", default=None)
    args = parser.parse_args()

    failures = 0
    selected = [case for case in CASES if not args.case or case[0] in args.case]
    for case_id, layer, rule, relative, contents in selected:
        detail = rejects(layer, rule, relative, contents)
        status = "pass" if detail is None else "fail"
        failures += 0 if detail is None else 1
        print(f"{case_id}: {status}" + ("" if detail is None else f" — {detail}"))

    print(json.dumps({"passed": len(selected) - failures, "failed": failures, "total": len(selected)}))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
