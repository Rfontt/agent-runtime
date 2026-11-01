"""Read the governed project: its module path and its planning."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def module_path(target: Path) -> str:
    completed = subprocess.run(["go", "list", "-m"], cwd=target, capture_output=True, text=True, check=False)
    if completed.returncode != 0 or not completed.stdout.strip():
        raise SystemExit(f"no Go module at {target}: {completed.stderr.strip()}")
    return completed.stdout.strip().splitlines()[0]


def planning(target: Path) -> dict:
    path = target / ".agent-runtime" / "planning.json"
    if not path.is_file():
        raise SystemExit(f"{path} is missing; run setup-guidelines {target}")
    return json.loads(path.read_text(encoding="utf-8"))


def layers(planning_data: dict) -> list:
    return sorted({kind.get("layer", "") for kind in planning_data.get("kinds", [])})
