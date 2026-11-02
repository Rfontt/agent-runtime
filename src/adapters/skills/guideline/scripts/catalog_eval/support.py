"""Shared helpers for locating a catalog and probing it."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Iterable, List

TARGET = Path(".")
SELECTED_LAYERS: tuple[str, ...] = ()
REQUIRED = ("guideline.md", "rules.md", "anti-patterns.md", "test-shape.md")
ROOT_KEYS = ("catalogRoot", "guidelinesRoot", "guidelinesPath")
_PLANNING: dict | None = None
_CATALOG_ROOT: Path | None = None


def configure(target: str | Path, layers: Iterable[str] = ()) -> None:
    global TARGET, SELECTED_LAYERS, _PLANNING, _CATALOG_ROOT
    path = Path(target).expanduser().resolve()
    if not path.is_dir():
        raise NotADirectoryError(f"target is not a directory: {path}")
    TARGET = path
    SELECTED_LAYERS = tuple(layers)
    _PLANNING = None
    _CATALOG_ROOT = None


def catalog() -> Path:
    return TARGET / ".agent-runtime"


def planning_path() -> Path:
    return catalog() / "planning.json"


def _runtime_script(name: str) -> Path | None:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / ".agent-runtime" / name
        if candidate.is_file():
            return candidate
    return None


def setup_path() -> Path:
    seeded = catalog() / "setup-guidelines"
    if seeded.is_file():
        return seeded
    runtime = _runtime_script("setup-guidelines")
    return runtime if runtime is not None else seeded


def validator_path() -> Path:
    seeded = catalog() / "validate-guidelines.py"
    if seeded.is_file():
        return seeded
    runtime = _runtime_script("validate-guidelines.py")
    return runtime if runtime is not None else seeded


def planning() -> dict:
    global _PLANNING
    if _PLANNING is None:
        path = planning_path()
        if not path.is_file():
            raise FileNotFoundError(f"{path} is missing; run setup-guidelines {TARGET}")
        _PLANNING = json.loads(path.read_text(encoding="utf-8"))
    return _PLANNING


def kinds() -> List[dict]:
    return [entry for entry in planning().get("kinds", []) if isinstance(entry, dict) and entry.get("guideline")]


def selected_kinds() -> List[dict]:
    if not SELECTED_LAYERS:
        return kinds()
    selected = set(SELECTED_LAYERS)
    return [entry for entry in kinds() if entry.get("layer") in selected]


def kinds_for_layer(layer: str) -> List[dict]:
    return [entry for entry in kinds() if entry.get("layer") == layer]


def roles_of(entry: dict) -> List[str]:
    return [item.get("role") for item in entry.get("files", []) if isinstance(item, dict) and item.get("role")]


def _kind_directory(root: Path, guideline: str) -> Path | None:
    candidates = [root / guideline]
    if not guideline.startswith("go/"):
        candidates.append(root / "go" / guideline)
    if guideline.startswith("go/"):
        candidates.append(root / guideline.removeprefix("go/"))
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return None


def _declared_root() -> Path | None:
    data = planning()
    value = next((data.get(key) for key in ROOT_KEYS if isinstance(data.get(key), str)), None)
    if value is None:
        nested = data.get("catalog")
        if isinstance(nested, str):
            value = nested
        elif isinstance(nested, dict):
            value = next(
                (nested.get(key) for key in ("root", "path") if isinstance(nested.get(key), str)),
                None,
            )
    if value is None:
        return None
    path = Path(value)
    return path if path.is_absolute() else TARGET / path


def _score(root: Path) -> int:
    if not root.is_dir():
        return 0
    found = sum(1 for entry in kinds() if _kind_directory(root, entry["guideline"]) is not None)
    if (root / "eval").is_dir():
        found += 1
    if any(root.rglob("*_rules.py")):
        found += 1
    return found


def catalog_root() -> Path:
    global _CATALOG_ROOT
    if _CATALOG_ROOT is not None:
        return _CATALOG_ROOT
    declared = _declared_root()
    if declared is not None and _score(declared):
        _CATALOG_ROOT = declared.resolve()
        return _CATALOG_ROOT

    skill_parent = Path(__file__).resolve().parents[4]
    seeded = planning_path().parent / "guidelines"
    repository = TARGET / "src" / "adapters" / "guidelines"
    skill_source = skill_parent / "guidelines"
    if _score(repository):
        candidates = (repository, seeded, skill_source)
    else:
        candidates = (seeded, repository, skill_source)
    scored = [(_score(path), index, path) for index, path in enumerate(candidates)]
    score, _index, path = max(scored, key=lambda item: (item[0], -item[1]))
    if score == 0:
        raise FileNotFoundError(f"no guideline catalog found from {planning_path()}")
    _CATALOG_ROOT = path.resolve()
    return _CATALOG_ROOT


def guidelines_root() -> Path:
    return catalog_root()


def kind_dir(entry: dict) -> Path:
    root = catalog_root()
    directory = _kind_directory(root, entry["guideline"])
    return directory if directory is not None else root / entry["guideline"]


def kind_dirs(layer: str | None = None) -> List[Path]:
    entries = kinds() if layer is None else [entry for entry in kinds() if entry.get("layer") == layer]
    return sorted({kind_dir(entry) for entry in entries})


def copy_catalog(target: Path) -> Path:
    (target / ".agent-runtime").mkdir(parents=True, exist_ok=True)
    shutil.copytree(guidelines_root(), target / ".agent-runtime" / "guidelines")
    shutil.copy2(planning_path(), target / ".agent-runtime" / "planning.json")
    return target


def run_validator(target: Path) -> subprocess.CompletedProcess:
    script = validator_path()
    if not script.is_file():
        raise FileNotFoundError(f"{script} is missing")
    return subprocess.run(
        ["python3", str(script), "--target", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )


def run_setup(target: Path) -> subprocess.CompletedProcess:
    script = setup_path()
    if not script.is_file():
        raise FileNotFoundError(f"{script} is missing")
    return subprocess.run(["bash", str(script), str(target)], capture_output=True, text=True, check=False)


def files_under(root: Path) -> List[str]:
    return sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_file())
