# Required files of a kind directory

| File | Required | Content | Why the planner needs it |
|---|---|---|---|
| `guideline.md` | yes | the kind's title, `## When to use` (triggers and the boundary — what this kind is *not*), `## Where it lives` (path pattern + test path), and `## Contents` (a one-line index of the sibling files, so the planner knows what it may read) | placement decisions; it is the only file the planner must read |
| `templates/<role>.md` | yes, one per role | that role's shape: struct fields, function signatures, interface methods, constructor signature — **never a body** | `tasks[].files[].contract` for a file of that role |
| `rules.md` | yes | one `RULE-<KIND>-NN` per line, one sentence, testable | `decisions[]` cites one |
| `anti-patterns.md` | yes | what the eval rejects, one line each | stops the "clever" variant |
| `test-shape.md` | yes | the behaviours the tests must prove, table-driven or not, fixture naming | `tasks[].tests[].spec` |
| `examples/<role>.go` | yes (one per role) | one complete file per role of the family, following that role's rules | the pattern the planner copies for that file |

Splitting the sections into files is not cosmetic: the planner reads `guideline.md` first and then only the
files it needs (`rules.md` for a decision, `templates/<role>.md` for a contract), which is what keeps its
context budget under control.
