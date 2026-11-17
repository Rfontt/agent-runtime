"""Collect rules: the commit a lane leaves behind, and the set it carries.

A collected lane must commit, because the next wave's worktree is created from its branch.
A lane must not commit a file the plan never named, and must not be collected when the
acceptance wrote one.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional

from .harness import expect, load_module

lane_collect = load_module("lane-collect.py")

PHASE_ID = "7f1c1b1e-0000-4000-8000-000000000004"


class _State:
    """The lane record a collect reads: only the `collected` hook is called."""

    def __init__(self) -> None:
        self.names: List[str] = []

    def collected(self, name: str) -> None:
        self.names.append(name)


def _git(path: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(path)] + list(args), check=True, capture_output=True, text=True
    )
    return completed.stdout


def _repository(directory: str) -> Path:
    root = Path(directory, "repo")
    root.mkdir()
    _git(root, "init")
    _git(root, "config", "user.email", "lane@example.com")
    _git(root, "config", "user.name", "lane")
    Path(root, "kept.go").write_text("package a\n", encoding="utf-8")
    _git(root, "add", "kept.go")
    _git(root, "commit", "-m", "init")
    Path(root, "kept.go").write_text("package a\n\nfunc A() {}\n", encoding="utf-8")
    return root


def a_collected_lane_commits_only_what_it_changed() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        root = _repository(directory)
        Path(root, "other.go").write_text("package a\n", encoding="utf-8")
        commit = lane_collect._commit(str(root), {"layer": "domain"}, ["kept.go"], {"goal": "add A"})
        if not commit.strip():
            return "the lane left no commit"
        committed = _git(root, "show", "--name-only", "--format=", "HEAD").split()
        return expect(committed == ["kept.go"], "committed: " + str(committed))


def a_file_written_by_acceptance_stops_the_lane() -> Optional[str]:
    with tempfile.TemporaryDirectory() as directory:
        root = _repository(directory)
        marker = Path(root, ".agent-runtime", "dispatch", PHASE_ID, "lane-domain.json")
        marker.parent.mkdir(parents=True)
        marker.write_text("{}", encoding="utf-8")
        plan = {
            "phaseId": PHASE_ID,
            "tasks": [
                {
                    "order": 1,
                    "agent": "domain",
                    "goal": "add A",
                    "acceptance": ["printf 'package a\\n' > gen.go"],
                    "files": [{"path": "kept.go"}],
                }
            ],
        }
        lane = {"name": "domain", "layer": "domain", "path": str(root), "tasks": [1]}
        state = _State()
        entry = lane_collect._collect(str(root), plan, lane, state)
        if entry["status"] == "applied":
            return "a file acceptance wrote was applied: " + str(entry["files"])
        return expect(state.names == [] and marker.is_file(), "a refused lane was recorded as collected")


RULES = (
    ("COLLECT-01", "a collected lane commits only what it changed", a_collected_lane_commits_only_what_it_changed),
    ("COLLECT-02", "a file written by acceptance stops the lane", a_file_written_by_acceptance_stops_the_lane),
)
