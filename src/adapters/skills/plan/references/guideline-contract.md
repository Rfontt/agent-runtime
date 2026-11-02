# Guideline contract

A guideline is the runtime's answer to *"how is this kind of artifact written here"*. It is read by the
planner (to decide the shape of a change) and later by implementers (to write the body). It is **not** a
scaffolder: it carries no template engine, runs no code and writes no file.

**One source.** `src/adapters/guidelines/<language>/` in the runtime, seeded into
`.agent-runtime/guidelines/<language>/` in the governed project by `setup-guidelines`. Never a copy
inside a skill, never a per-project variant elsewhere: if a project needs a different convention, the
default is wrong and the default gets fixed.

**One kind = one directory.** `planning.json#kinds[]` maps `kind → layer + path pattern + test path +
guideline directory`. The directory keeps its module path `<layer>/[<adapter>/]<kind>` under the
language namespace. A kind whose directory or entry file is missing is a hard failure at plan time —
never an invention.

## This contract is read in layers too

It used to be one long document, and that was the same mistake it warns against: reading it cost the
planner every section to use one. Read what the step you are in needs, nothing else.

| You are about to | Read |
|---|---|
| place a new kind in the tree, or check a path | `contract/tree.md` |
| know which files a kind directory must carry | `contract/files.md` |
| handle a kind that spans several files | `contract/roles.md` |
| write or review a guideline directory | `contract/rules.md` |
| seed or validate a project | `contract/lifecycle.md` |
| cut a new kind from scratch | `contract/cutting-a-kind.md` |

The reading order inside a kind is a separate question, and it is answered by the catalog itself:
`guideline.md` (≤ 60 lines, always) → `rules.md` when a decision cites one → `templates/<role>.md` only
for the roles the change touches → `test-shape.md` when the change has tests → `examples/<role>.go` when
the shape is not obvious → `anti-patterns.md` when a rule is ambiguous.

## The two commands

```bash
.agent-runtime/setup-guidelines <target>                  # seed
python3 .agent-runtime/validate-guidelines.py --target .  # judge
```

Both live with the catalog, not with a skill, so seeding a project seeds the rules that judge it.
Details, exit codes and the `GATE-GDL-01` gate: `contract/lifecycle.md`.
