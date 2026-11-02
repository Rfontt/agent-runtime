"""Does a test kind ship the builders its example calls?"""

from __future__ import annotations

from typing import Optional

from harness import expect
from support import kind_dir, kinds


def test_kinds_carry_fixtures() -> Optional[str]:
    problems = []
    for entry in kinds():
        if not str(entry.get("kind", "")).endswith("-test"):
            continue
        directory = kind_dir(entry)
        if not (directory / "examples" / "fixtures.go").is_file():
            problems.append(f"{entry['kind']}: examples/fixtures.go is missing")
            continue
        template = directory / "templates" / "fixtures.md"
        if not template.is_file():
            problems.append(f"{entry['kind']}: templates/fixtures.md is missing")
            continue
        if "examples/fixtures.go" not in template.read_text(encoding="utf-8"):
            problems.append(f"{entry['kind']}: templates/fixtures.md does not point at examples/fixtures.go")
    return expect(not problems, "; ".join(problems))


RULES = (
    ("GDL-09", "every test kind ships the fixture builders its example calls", test_kinds_carry_fixtures),
)
