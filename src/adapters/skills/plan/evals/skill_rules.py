"""The skill is shaped as Anthropic's Agent Skills guide requires.

A skill is judged by a loader that reads the frontmatter first: a wrong name, a description that never says
when to use it, or a link to a file that does not exist is a skill that silently never fires. These rules are
the guide's contract made deterministic.
"""

from __future__ import annotations

import re
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SKILL_FILE = SKILL_ROOT / "SKILL.md"
MAX_DESCRIPTION = 1024
MAX_BODY_WORDS = 600
MAX_REFERENCE_LINES = 120
LINKED = re.compile(r"`((?:references|scripts|assets)/[^`\s]+)`")


def _frontmatter() -> tuple:
    text = SKILL_FILE.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise AssertionError(f"{SKILL_FILE} does not start with a YAML frontmatter block")
    _opening, body, rest = text.split("---", 2)
    fields = {}
    for line in body.splitlines():
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields, rest


def _entry_exists() -> str | None:
    return None if SKILL_FILE.is_file() else f"{SKILL_FILE} is missing"


def _name_matches_folder() -> str | None:
    fields, _body = _frontmatter()
    name = fields.get("name", "")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        return f"name {name!r} is not kebab-case"
    return None if name == SKILL_ROOT.name else f"name {name!r} does not match folder {SKILL_ROOT.name!r}"


def _description_says_what_and_when() -> str | None:
    fields, _body = _frontmatter()
    description = fields.get("description", "")
    if len(description) > MAX_DESCRIPTION:
        return f"description has {len(description)} characters, over {MAX_DESCRIPTION}"
    if "<" in description or ">" in description:
        return "description contains an XML angle bracket, which the loader forbids"
    if "Use when" not in description:
        return "description never states when to use the skill (expected a 'Use when …' clause)"
    return None


def _frontmatter_is_complete() -> str | None:
    fields, _body = _frontmatter()
    missing = [key for key in ("name", "description") if not fields.get(key)]
    return f"frontmatter is missing {', '.join(missing)}" if missing else None


def _linked_files_exist() -> str | None:
    _fields, body = _frontmatter()
    missing = [link for link in sorted(set(LINKED.findall(body))) if not (SKILL_ROOT / link).exists()]
    return f"SKILL.md links files that do not exist: {', '.join(missing)}" if missing else None


def _entry_stays_an_entry() -> str | None:
    _fields, body = _frontmatter()
    words = len(body.split())
    return None if words <= MAX_BODY_WORDS else f"SKILL.md body has {words} words; the limit is {MAX_BODY_WORDS} — move detail to references/"


def _no_reference_is_a_manual() -> str | None:
    fat = [
        f"{path.relative_to(SKILL_ROOT)} ({len(path.read_text(encoding='utf-8').splitlines())})"
        for path in sorted((SKILL_ROOT / "references").rglob("*.md"))
        if len(path.read_text(encoding="utf-8").splitlines()) > MAX_REFERENCE_LINES
    ]
    return f"one file doing too much: {', '.join(fat)}" if fat else None


def _no_readme() -> str | None:
    stray = SKILL_ROOT / "README.md"
    return f"{stray} exists; a skill folder carries SKILL.md and references/, never a README" if stray.exists() else None


RULES = (
    ("SKILL-01", "SKILL.md exists at the skill root", _entry_exists),
    ("SKILL-02", "name is kebab-case and matches the folder", _name_matches_folder),
    ("SKILL-03", "the description says what it does, when to use it, and stays under 1024 chars", _description_says_what_and_when),
    ("SKILL-04", "the frontmatter carries the fields the loader requires", _frontmatter_is_complete),
    ("SKILL-05", "every references/, scripts/ and assets/ path named in SKILL.md exists", _linked_files_exist),
    ("SKILL-06", "the skill folder carries no README.md", _no_readme),
    ("SKILL-07", "SKILL.md stays an entry point (under 600 words of body)", _entry_stays_an_entry),
    ("SKILL-08", f"no reference file passes {MAX_REFERENCE_LINES} lines", _no_reference_is_a_manual),
)
