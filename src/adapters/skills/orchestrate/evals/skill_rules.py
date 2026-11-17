"""Skill rules: the SKILL.md is executable as written and covers every action."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

from stage_state import NEXT

from .harness import expect

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
SKILL_FILE = SKILL_ROOT / "SKILL.md"
MENTIONED = re.compile(r"scripts/([a-z0-9_-]+\.py)")


def _mentioned() -> List[str]:
    return sorted(set(MENTIONED.findall(SKILL_FILE.read_text(encoding="utf-8"))))


def _text() -> str:
    return SKILL_FILE.read_text(encoding="utf-8")


def every_script_in_the_skill_exists() -> Optional[str]:
    missing = [name for name in _mentioned() if not (SCRIPTS_DIR / name).is_file()]
    return expect(not missing, "SKILL.md names scripts that do not exist: " + ", ".join(missing))


def every_script_answers_help() -> Optional[str]:
    broken = []
    for name in _mentioned():
        completed = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / name), "--help"],
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            broken.append(name + ": exit " + str(completed.returncode))
    return expect(not broken, "; ".join(broken))


def every_script_opens_with_a_docstring() -> Optional[str]:
    naked = [
        name
        for name in _mentioned()
        if not (SCRIPTS_DIR / name).read_text(encoding="utf-8").startswith('"""')
    ]
    return expect(not naked, "scripts without a module docstring: " + ", ".join(naked))


def the_table_covers_every_action() -> Optional[str]:
    undocumented = [action for action in NEXT if "| `" + action + "` |" not in _text()]
    return expect(not undocumented, "actions the table never mentions: " + ", ".join(undocumented))


def the_skill_states_the_entrypoint() -> Optional[str]:
    return expect("stage-state.py" in _text(), "the SKILL.md does not start from stage-state.py")


RULES = (
    ("SKILL-01", "every script the SKILL.md names exists", every_script_in_the_skill_exists),
    ("SKILL-02", "every script answers --help with exit 0", every_script_answers_help),
    ("SKILL-03", "every script opens with a module docstring", every_script_opens_with_a_docstring),
    ("SKILL-04", "the action table covers every action the script can emit", the_table_covers_every_action),
    ("SKILL-05", "the SKILL.md starts from stage-state.py", the_skill_states_the_entrypoint),
)
