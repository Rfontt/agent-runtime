# Guideline contract

A guideline is the runtime's answer to *"how is this kind of artifact written here"*. It is read by
the planner (to decide the shape of a change) and later by implementers (to write the body). It is
**not** a scaffolder: it carries no template engine, runs no code and writes no file.

**One source.** `.agent-runtime/guidelines/<kind>.md` inside the governed project, seeded by
`setup-guidelines` from the runtime defaults. Never a copy inside a skill, never a per-project variant
elsewhere: if a project needs a different convention, the default is wrong and the default gets fixed.

**One kind, one path, one file.** `planning.json#kinds[]` maps `kind → layer + path pattern + test path
+ guideline`. A kind without its guideline file is a hard failure at plan time — never an invention.

## Required sections

| Section | Required | Content | Why the planner needs it |
|---|---|---|---|
| `## When to use` | yes | the trigger phrases, and the boundary — what this kind is *not* ("a rule about money is not an adapter concern") | placement decisions |
| `## Where it lives` | yes | the path pattern and test path, with the `{slug}` / `{name}` / `{name_snake}` placeholders used by `planning.json` | the task's file list |
| `## Shape` | yes | struct fields, function signatures, interface methods, constructor signature — **the contract, never the body** | `tasks[].files[].contract` |
| `## Rules` | yes | the layer rules, each numbered `RULE-<KIND>-NN`, one sentence, testable | `decisions[]` cites one; the eval enforces the same numbers |
| `## Example` | yes | one complete file that follows the rules, fenced with its language | the pattern the planner reasons from |
| `## Anti-patterns` | yes | what the eval rejects, one line each | stops the "clever" variant |
| `## Test shape` | yes | which behaviours are expected, table-driven or not, fixtures naming and colour | `tasks[].tests[].spec` |

## Rules of the artifact itself

1. The `## Shape` section carries **signatures and fields only**. A body in a guideline is a rejection
   (`GDL-BODY-01`): code is authored in IMPLEMENTING, from the contract the plan carries.
2. Rule identifiers are stable and unique per guideline. Removing or renumbering one is a breaking
   change for every plan that cited it.
3. The `## Example` file must compile in a project generated from `planning.json` — the guideline eval
   builds that project and runs `go build ./...` on the example.
4. Every path mentioned in a guideline must match a `kinds[].path` pattern in `planning.json`, or be
   listed under `paths` in the same file. A guideline that names a path the layout does not have is a
   rejection (`GDL-PATH-01`).
5. A guideline names the kind on its first heading (`# aggregate`) and the kind must exist in
   `planning.json` (`GDL-KIND-01`).

## Seeding

```bash
.agent-runtime/setup-guidelines <target>
```

Copies every missing `.agent-runtime/guidelines/*.md` and `.agent-runtime/planning.json` from the
runtime defaults into `<target>`. It **never overwrites** an existing file, and prints what it skipped.
Re-running it on a project that already has the files is a no-op.

## Validation

```bash
python3 scripts/validate-guideline.py .agent-runtime/guidelines/*.md
```

Checks the sections above, the rule numbering, the absence of bodies, the kind ↔ planning.json mapping
and the path patterns. Exit 1 with `path: message` per violation.

## v1 kinds

`aggregate`, `command-handler`, `http-endpoint`, `domain-test`, `application-test`, `adapter-test`.

Their material already exists on the retired catalog branch (`feat/grill-contract`, PR #5): the
`Layer Rules` section of each `SKILL.md`, the `references/*.md` files (for example
`test-domain/references/aggregate-testing.md`) and the `references/templates/*.tmpl` files. Re-cutting
that material means: keep the rules and the signatures, turn every template into a `## Shape` contract,
promote one real file to `## Example`, and drop every scaffolding instruction.
