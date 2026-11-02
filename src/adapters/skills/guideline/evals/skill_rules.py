"""The skill's user-facing contract and required entrypoints."""

from __future__ import annotations

from .fixtures import SCRIPTS, SKILL_ROOT
from .harness import expect


def frontmatter_names_the_skill() -> str | None:
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    return expect(
        text.startswith("---\nname: guideline\ndescription:")
        and "Use after" in text.split("---", 2)[1],
        "SKILL.md frontmatter is missing name or a use-first description",
    )


def gate_invocation_is_named() -> str | None:
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    return expect(
        "guideline-validation:<layer>" in text
        and ".agents/skills/guideline/scripts/run.py" in text
        and "--layer" in text
        and "--json" in text,
        "SKILL.md does not name the gate and its task invocation",
    )


def layer_order_and_after_rule_are_documented() -> str | None:
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    positions = [text.find(layer) for layer in ("domain", "application", "adapters")]
    return expect(
        all(position >= 0 for position in positions)
        and positions == sorted(positions)
        and "after" in text.lower()
        and "proof" in text.lower(),
        "SKILL.md does not document layer order and the post-write gate",
    )


def entrypoints_exist() -> str | None:
    expected = ("run.py", "validate.py", "lint.py", "eval.py")
    missing = [name for name in expected if not (SCRIPTS / name).is_file()]
    return expect(not missing, f"missing scripts: {missing}")


RULES = (
    ("SKILL-01", "SKILL.md has frontmatter naming when to use it", frontmatter_names_the_skill),
    ("SKILL-02", "SKILL.md names the gate and guideline-validation task", gate_invocation_is_named),
    ("SKILL-03", "SKILL.md documents layer order and the after-write proof", layer_order_and_after_rule_are_documented),
    ("SKILL-04", "all four CLI entrypoints exist", entrypoints_exist),
)
