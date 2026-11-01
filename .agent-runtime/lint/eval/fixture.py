"""A throwaway Go module per case, and the verdict of running a layer against it."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from cases import PLANNING

LINT_DIR = Path(__file__).resolve().parents[1]


def _materialise(root: Path) -> None:
    """A clean module: go.mod, planning.json, the lint tools and a stub for every judged package."""
    (root / "go.mod").write_text("module example.com/fixture\n\ngo 1.25\n", encoding="utf-8")
    lint = root / ".agent-runtime" / "lint"
    lint.mkdir(parents=True, exist_ok=True)
    (root / ".agent-runtime" / "planning.json").write_text(json.dumps(PLANNING, indent=2), encoding="utf-8")
    for script in LINT_DIR.glob("*.py"):
        shutil.copy2(script, lint / script.name)
    subprocess.run([sys.executable, str(lint / "generate.py"), "--target", str(root)],
                   check=True, capture_output=True)

    # the packages a violation imports must exist, or the run fails on typechecking instead of on the rule
    mapping = json.loads((lint / "layers.json").read_text(encoding="utf-8"))
    for package in ("internal/domain/account", "internal/application/account"):
        directory = root / package
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "doc.go").write_text(f"package {directory.name}\n", encoding="utf-8")
    for entry in mapping.values():
        for package in entry["packages"]:
            directory = root / package.removeprefix("./").removesuffix("/...")
            directory.mkdir(parents=True, exist_ok=True)
            (directory / "doc.go").write_text(f"package {directory.name}\n", encoding="utf-8")


def _verdict(root: Path) -> dict:
    completed = subprocess.run(
        [sys.executable, str(root / ".agent-runtime" / "lint" / "run.py"), "--target", str(root), "--json"],
        capture_output=True, text=True, check=False,
    )
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"results": [], "error": completed.stderr[-400:]}


def rejects(layer: str, rule: str, relative: str, contents: str) -> str | None:
    """None when the layer failed naming the rule; the reason otherwise."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        _materialise(root)
        baseline = _verdict(root)
        if baseline.get("failed", 1) != 0:
            return f"the clean fixture already fails: {baseline.get('error') or baseline}"

        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")

        outcome = _verdict(root)
        failed = [entry for entry in outcome.get("results", []) if entry.get("status") == "fail"]
        if not any(entry["id"] == layer for entry in failed):
            return f"{layer} did not fail; failing layers: {[entry['id'] for entry in failed]}"
        texts = " ".join(issue.get("text", "") for entry in failed for issue in entry.get("issues", []))
        return None if rule in texts else f"{layer} failed without naming {rule}: {texts[:200]}"
