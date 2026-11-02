"""Does every catalog kind carry the files a planner needs, and nothing else?"""

from __future__ import annotations

from typing import Optional

from harness import expect
from support import REQUIRED, kind_dir, kinds, roles_of


def tree_is_complete() -> Optional[str]:
    failures = []
    for entry in kinds():
        directory = kind_dir(entry)
        roles = roles_of(entry)
        missing = [name for name in REQUIRED if not (directory / name).is_file()]
        if missing:
            failures.append(f"{directory.name}: missing {missing}")
        if not [path for path in (directory / "examples").glob("*") if path.is_file()]:
            failures.append(f"{directory.name}: no example")
        expected = {f"{role}.md" for role in roles}
        actual = {path.name for path in (directory / "templates").glob("*") if path.is_file()}
        if expected - actual:
            failures.append(f"{directory.name}: missing role templates {sorted(expected - actual)}")
        if actual - expected:
            failures.append(f"{directory.name}: templates without a declared role {sorted(actual - expected)}")
    return expect(not failures, "; ".join(failures))


RULES = (
    ("GDL-01", "every kind directory carries the required files, role templates, and an example", tree_is_complete),
)
