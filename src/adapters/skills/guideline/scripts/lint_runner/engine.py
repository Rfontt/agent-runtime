"""Run golangci-lint for one layer and read its verdict."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import List


def payloads(stdout: str) -> List[dict]:
    """golangci-lint prints one JSON document, compact or pretty; accept both."""
    text = stdout.strip()
    if not text:
        return []
    try:
        return [json.loads(text)]
    except json.JSONDecodeError:
        documents = []
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                documents.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return documents


def run_layer(target: Path, lint_dir: Path, name: str, entry: dict) -> dict:
    environment = os.environ.copy()
    for variable, directory in (
        ("GOCACHE", "agent-runtime-lint-go-cache"),
        ("GOLANGCI_LINT_CACHE", "agent-runtime-lint-golangci-cache"),
    ):
        if not environment.get(variable):
            cache = Path(tempfile.gettempdir(), directory)
            cache.mkdir(parents=True, exist_ok=True)
            environment[variable] = str(cache)
    completed = subprocess.run(
        [
            "golangci-lint", "run",
            "--config", str(lint_dir / entry["config"]),
            "--output.json.path=stdout",
            "--output.text.path=stderr",
            "--output.text.colors=false",
            *entry["packages"],
        ],
        cwd=target, env=environment, capture_output=True, text=True, check=False,
    )
    issues = [
        {
            "layer": name,
            "linter": issue.get("FromLinter", ""),
            "path": str(issue.get("Pos", {}).get("Filename", "")).lstrip("./").replace("../../", ""),
            "line": issue.get("Pos", {}).get("Line", 0),
            "text": issue.get("Text", ""),
        }
        for payload in payloads(completed.stdout)
        for issue in payload.get("Issues") or []
    ]
    if completed.returncode not in (0, 1) and not issues:
        detail = (completed.stderr or completed.stdout).strip()[:600]
        return {"id": f"LINT-{name}", "status": "fail", "evidence": detail}
    return {
        "id": f"LINT-{name}",
        "status": "pass" if not issues else "fail",
        "evidence": "ok" if not issues else f"{len(issues)} issue(s)",
        "issues": issues,
    }
