"""Does every catalog guideline describe exactly the roles its layout declares?"""

from __future__ import annotations

import re
from typing import Optional

from harness import expect
from support import kind_dir, kinds, roles_of


def roles_are_complete() -> Optional[str]:
    failures = []
    for entry in kinds():
        kind = entry.get("kind", "")
        roles = roles_of(entry)
        if not roles:
            failures.append(f"{kind}: no roles declared")
            continue
        if len(roles) != len(set(roles)):
            failures.append(f"{kind}: duplicate declared role")
        directory = kind_dir(entry)
        guideline = (directory / "guideline.md").read_text(encoding="utf-8")
        where = guideline.split("## Where it lives", 1)[-1].split("## Contents", 1)[0]
        named = set()
        for line in where.splitlines():
            tokens = re.findall(r"`([^`]+)`", line)
            if line.lstrip().startswith("- ") and tokens:
                named.add(tokens[0])
        if set(roles) - named:
            failures.append(f"{kind}: guideline does not name roles {sorted(set(roles) - named)}")
        if named - set(roles):
            failures.append(f"{kind}: guideline names undeclared roles {sorted(named - set(roles))}")
        for folder, suffix in (("examples", ".go"), ("templates", ".md")):
            expected = {f"{role}{suffix}" for role in roles}
            actual = {path.name for path in (directory / folder).glob("*") if path.is_file()}
            if expected - actual:
                failures.append(f"{kind}: missing {folder} {sorted(expected - actual)}")
            if actual - expected:
                failures.append(f"{kind}: {folder} without a declared role {sorted(actual - expected)}")
    return expect(not failures, "; ".join(failures))


RULES = (
    ("GDL-ROLE-01", "every declared role is named and has one template and example", roles_are_complete),
)
