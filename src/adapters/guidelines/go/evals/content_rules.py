"""Are the rule ids of every catalog kind well formed?"""

from __future__ import annotations

from typing import Optional

from harness import expect
from support import kind_dirs


def rule_ids_are_well_formed() -> Optional[str]:
    failures = []
    for directory in kind_dirs():
        kind = directory.name
        prefix = f"RULE-{kind.upper()}-"
        ids = [
            line.split()[1]
            for line in (directory / "rules.md").read_text(encoding="utf-8").splitlines()
            if line.strip().startswith("- RULE-")
        ]
        if not ids:
            failures.append(f"{kind}: no rule")
        if len(ids) != len(set(ids)):
            failures.append(f"{kind}: duplicate rule id")
        for rule_id in ids:
            if not rule_id.startswith(prefix) or not rule_id[len(prefix):].isdigit():
                failures.append(f"{kind}: {rule_id} is not {prefix}NN")
    return expect(not failures, "; ".join(failures))


RULES = (
    ("GDL-02", "rule ids are RULE-<KIND>-NN, unique per kind", rule_ids_are_well_formed),
)
