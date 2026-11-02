"""Catalog-layout discovery rules for seeded and repository projects."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .fixtures import add_stale_seeded_catalog, repository_project, run_script, seeded_project
from .harness import expect


def _payload(process) -> dict:
    try:
        return json.loads(process.stdout)
    except json.JSONDecodeError:
        return {"stdout": process.stdout, "stderr": process.stderr, "returncode": process.returncode}


def seeded_layer_family_runs() -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = seeded_project(Path(directory))
        completed = run_script("eval.py", root, "--layer", "domain", "--json")
        payload = _payload(completed)
        return expect(
            completed.returncode == 0
            and payload.get("total") == 1
            and payload["results"][0]["id"] == "EVAL-DOMAIN-01"
            and payload["results"][0]["layer"] == "domain",
            repr(payload),
        )


def repository_layout_is_discovered() -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = repository_project(Path(directory))
        completed = run_script("eval.py", root, "--layer", "domain", "--json")
        payload = _payload(completed)
        return expect(
            completed.returncode == 0
            and payload.get("total") == 1
            and payload["results"][0]["id"] == "EVAL-REPOSITORY-01",
            repr(payload),
        )


def legacy_families_still_run() -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = seeded_project(Path(directory), legacy_eval=True)
        completed = run_script("eval.py", root, "--layer", "adapters", "--json")
        payload = _payload(completed)
        ids = [entry.get("id") for entry in payload.get("results", [])]
        return expect(
            completed.returncode == 0
            and payload.get("total") == 5
            and all(str(rule_id).startswith("LEGACY-") for rule_id in ids),
            repr(payload),
        )


def repository_catalog_wins_over_stale_seed() -> str | None:
    with tempfile.TemporaryDirectory() as directory:
        root = repository_project(Path(directory))
        planning_path = root / ".agent-runtime" / "planning.json"
        planning = json.loads(planning_path.read_text(encoding="utf-8"))
        planning.pop("catalogRoot", None)
        planning_path.write_text(json.dumps(planning, indent=2), encoding="utf-8")
        add_stale_seeded_catalog(root)
        completed = run_script("eval.py", root, "--layer", "domain", "--json")
        payload = _payload(completed)
        ids = [entry.get("id") for entry in payload.get("results", [])]
        return expect(
            completed.returncode == 0
            and ids == ["EVAL-REPOSITORY-01"],
            repr(payload),
        )


RULES = (
    ("CATALOG-01", "a seeded layer eval family is discovered", seeded_layer_family_runs),
    ("CATALOG-02", "a repository catalogRoot is discovered", repository_layout_is_discovered),
    ("CATALOG-03", "legacy flat eval families remain runnable", legacy_families_still_run),
    ("CATALOG-04", "the repository catalog wins over a stale seeded catalog", repository_catalog_wins_over_stale_seed),
)
