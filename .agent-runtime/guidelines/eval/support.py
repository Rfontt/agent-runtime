"""Shared helpers for the guideline eval: where the catalog is and how to probe it."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import List

TARGET = Path(".")
REQUIRED = ("guideline.md", "rules.md", "anti-patterns.md", "test-shape.md")


def configure(target: Path) -> None:
    global TARGET
    TARGET = target.resolve()


def catalog() -> Path:
    return TARGET / ".agent-runtime"


def guidelines_root() -> Path:
    return catalog() / "guidelines"


def planning_path() -> Path:
    return catalog() / "planning.json"


def setup_path() -> Path:
    return catalog() / "setup-guidelines"


def validator_path() -> Path:
    return catalog() / "validate-guidelines.py"


def planning() -> dict:
    return json.loads(planning_path().read_text(encoding="utf-8"))


def kinds() -> List[dict]:
    return [entry for entry in planning().get("kinds", []) if isinstance(entry, dict) and entry.get("guideline")]


def roles_of(entry: dict) -> List[str]:
    return [item.get("role") for item in entry.get("files", []) if isinstance(item, dict) and item.get("role")]


def kind_dir(entry: dict) -> Path:
    return guidelines_root() / entry["guideline"]


def kind_dirs() -> List[Path]:
    return sorted({kind_dir(entry) for entry in kinds()})


def copy_catalog(target: Path) -> Path:
    (target / ".agent-runtime").mkdir(parents=True, exist_ok=True)
    shutil.copytree(guidelines_root(), target / ".agent-runtime" / "guidelines")
    shutil.copy2(planning_path(), target / ".agent-runtime" / "planning.json")
    return target


def run_validator(target: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["python3", str(validator_path()), "--target", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )


def run_setup(target: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", str(setup_path()), str(target)], capture_output=True, text=True, check=False)


def files_under(root: Path) -> List[str]:
    return sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_file())
