"""Temporary governed projects used by the guideline skill evals."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_ROOT / "scripts"
REPO_ROOT = SKILL_ROOT.parents[3]
PLANNING = REPO_ROOT / ".agent-runtime" / "planning.json"


def planning_data() -> dict:
    return json.loads(PLANNING.read_text(encoding="utf-8"))


def write_planning(root: Path, catalog_root: str) -> dict:
    data = planning_data()
    data["catalogRoot"] = catalog_root
    runtime = root / ".agent-runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    (runtime / "planning.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def _write_kinds(root: Path, catalog: Path, data: dict, prefixed: bool) -> None:
    for entry in data["kinds"]:
        directory = catalog / entry["guideline"]
        if prefixed and not entry["guideline"].startswith("go/"):
            directory = catalog / "go" / entry["guideline"]
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "guideline.md").write_text(f"# {entry['kind']}\n", encoding="utf-8")


def seeded_project(root: Path, legacy_eval: bool = False) -> Path:
    data = write_planning(root, ".agent-runtime/guidelines")
    catalog = root / ".agent-runtime" / "guidelines"
    _write_kinds(root, catalog, data, prefixed=not legacy_eval)
    if legacy_eval:
        rules = catalog / "eval" / "rules"
        rules.mkdir(parents=True, exist_ok=True)
        for family in ("roles", "tree", "content", "seeding", "fixtures"):
            (rules / f"{family}.py").write_text(
                "from harness import expect\n\n"
                f"def passes():\n    return expect(True, \"{family}\")\n\n"
                f"RULES = ((\"LEGACY-{family.upper()}\", \"{family} family runs\", passes),)\n",
                encoding="utf-8",
            )
    else:
        eval_dir = catalog / "go" / "domain" / "evals"
        eval_dir.mkdir(parents=True, exist_ok=True)
        (eval_dir / "helpers.py").write_text(
            "def passes():\n    return True\n",
            encoding="utf-8",
        )
        (eval_dir / "domain_rules.py").write_text(
            "from harness import expect\n\n"
            "from .helpers import passes as helper_passes\n\n"
            "def passes():\n    return expect(helper_passes(), \"domain eval\")\n\n"
            "RULES = ((\"EVAL-DOMAIN-01\", \"the domain family runs\", passes),)\n",
            encoding="utf-8",
        )
        checks_dir = catalog / "go" / "domain" / "checks"
        checks_dir.mkdir(parents=True, exist_ok=True)
        (checks_dir / "run.py").write_text(
            "import argparse\nimport json\n\n"
            "parser = argparse.ArgumentParser()\n"
            "parser.add_argument(\"--target\", default=\".\")\n"
            "parser.parse_args()\n"
            "results = [{\"id\": \"CHECK-DOMAIN-01\", \"status\": \"pass\", \"severity\": \"error\",\n"
            "            \"message\": \"the domain rules run\", \"evidence\": \"ok\"}]\n"
            "payload = {\"results\": results, \"passed\": 1, \"failed\": 0, \"total\": 1}\n"
            "print(json.dumps(payload))\n",
            encoding="utf-8",
        )
    return root


def repository_project(root: Path) -> Path:
    data = write_planning(root, "src/adapters/guidelines")
    catalog = root / "src" / "adapters" / "guidelines"
    _write_kinds(root, catalog, data, prefixed=True)
    eval_dir = catalog / "go" / "domain" / "evals"
    eval_dir.mkdir(parents=True, exist_ok=True)
    (eval_dir / "helpers.py").write_text(
        "def passes():\n    return True\n",
        encoding="utf-8",
    )
    (eval_dir / "repository_rules.py").write_text(
        "from harness import expect\n\n"
        "from .helpers import passes as helper_passes\n\n"
        "def passes():\n    return expect(helper_passes(), \"repository eval\")\n\n"
        "RULES = ((\"EVAL-REPOSITORY-01\", \"the repository layout is discovered\", passes),)\n",
        encoding="utf-8",
    )
    return root


def add_stale_seeded_catalog(root: Path) -> None:
    catalog = root / ".agent-runtime" / "guidelines"
    kind = catalog / "domain" / "aggregate"
    kind.mkdir(parents=True, exist_ok=True)
    (kind / "guideline.md").write_text("# aggregate\n", encoding="utf-8")
    rules = catalog / "eval" / "rules"
    rules.mkdir(parents=True, exist_ok=True)
    (rules / "roles.py").write_text(
        "from harness import expect\n\n"
        "def passes():\n    return expect(True, \"stale\")\n\n"
        "RULES = ((\"LEGACY-STALE\", \"stale catalog\", passes),)\n",
        encoding="utf-8",
    )


def add_lint(root: Path, with_issue: bool = False) -> tuple[Path, dict[str, str]]:
    lint_dir = root / ".agent-runtime" / "lint"
    lint_dir.mkdir(parents=True, exist_ok=True)
    mapping = {
        "domain": {"config": "domain.yml", "packages": ["./internal/domain/..."]},
        "application": {"config": "application.yml", "packages": ["./internal/application/..."]},
        "adapters-http-request": {
            "config": "adapters-http-request.yml",
            "packages": ["./internal/adapters/http/request/..."],
        },
        "adapters-http-response": {
            "config": "adapters-http-response.yml",
            "packages": ["./internal/adapters/http/response/..."],
        },
    }
    (lint_dir / "layers.json").write_text(json.dumps(mapping, indent=2), encoding="utf-8")
    for entry in mapping.values():
        (lint_dir / entry["config"]).write_text("version: \"2\"\n", encoding="utf-8")

    bin_dir = root / ".fake-bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    executable = bin_dir / "golangci-lint"
    issue = {"FromLinter": "depguard", "Pos": {"Filename": "internal/domain/order/order.go", "Line": 3},
             "Text": "DOMAIN-ARCH-01: fixture violation"}
    payload = [issue] if with_issue else []
    executable.write_text(
        "#!/usr/bin/env python3\n"
        "import json\n"
        f"issues = {payload!r}\n"
        "print(json.dumps({\"Issues\": issues}))\n"
        "raise SystemExit(1 if issues else 0)\n",
        encoding="utf-8",
    )
    executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
    environment = os.environ.copy()
    environment["PATH"] = f"{bin_dir}{os.pathsep}{environment.get('PATH', '')}"
    return root, environment


def run_script(script: str, root: Path, *arguments: str, environment: dict[str, str] | None = None):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), "--target", str(root), *arguments],
        capture_output=True,
        text=True,
        check=False,
        env=environment,
    )
