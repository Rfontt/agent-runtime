# Guideline contract

A guideline is the runtime's answer to *"how is this kind of artifact written here"*. It is read by the
planner (to decide the shape of a change) and later by implementers (to write the body). It is **not** a
scaffolder: it carries no template engine, runs no code and writes no file.

**One source.** `.agent-runtime/guidelines/` inside the governed project, seeded by `setup-guidelines`
from the runtime defaults. Never a copy inside a skill, never a per-project variant elsewhere: if a
project needs a different convention, the default is wrong and the default gets fixed.

**One kind = one directory.** `planning.json#kinds[]` maps `kind → layer + path pattern + test path +
guideline directory`. A kind whose directory or entry file is missing is a hard failure at plan time —
never an invention.

## The tree

```
.agent-runtime/guidelines/
  domain/
    aggregate/
      guideline.md          entry: when to use, where it lives, and the index of this directory
      templates/
        aggregate.md        the shape of ONE file of the family: signatures, fields — no bodies
        exceptions.md       … one file per role declared in planning.json
        repository-port.md
      rules.md              the layer rules, one `RULE-<KIND>-NN` per line
      anti-patterns.md      what the eval rejects, one line each
      test-shape.md         which behaviours the tests must prove, and how they are named
      examples/
        aggregate.go        one complete file per role, following that role's template
    domain-test/
  application/
    command-handler/
    application-test/
  adapters/
    http/
      http-endpoint/
      http-endpoint-test/
    kafka/            (when a kafka adapter exists: kafka-consumer, kafka-consumer-test)
```

The path is `<layer>/[<adapter>/]<kind>/`: a domain or application kind sits directly under its layer, an
adapter kind is namespaced by the adapter it belongs to (`adapters/http/http-endpoint`), because a
project has several. `planning.json` records the path without a trailing slash, and the path must start
with the kind's layer and end with the kind's name — that is the invariant the validator enforces, and
the reason a kind can be found without consulting anything but its own directory.

## Required files

| File | Required | Content | Why the planner needs it |
|---|---|---|---|
| `guideline.md` | yes | the kind's title, `## When to use` (triggers and the boundary — what this kind is *not*), `## Where it lives` (path pattern + test path), and `## Contents` (a one-line index of the sibling files, so the planner knows what it may read) | placement decisions; it is the only file the planner must read |
| `templates/<role>.md` | yes, one per role | that role's shape: struct fields, function signatures, interface methods, constructor signature — **never a body** | `tasks[].files[].contract` for a file of that role |
| `rules.md` | yes | one `RULE-<KIND>-NN` per line, one sentence, testable | `decisions[]` cites one |
| `anti-patterns.md` | yes | what the eval rejects, one line each | stops the "clever" variant |
| `test-shape.md` | yes | the behaviours the tests must prove, table-driven or not, fixture naming | `tasks[].tests[].spec` |
| `examples/<role>.go` | yes (one per role) | one complete file per role of the family, following that role's rules | the pattern the planner copies for that file |

## Progressive disclosure

The guideline is read in layers, and the planner reads exactly as deep as the change requires:

| Step | File | Cost |
|---|---|---|
| 1. decide whether this kind applies | `guideline.md` (≤ 60 lines: when to use, where it lives, index) | always |
| 2. cite a rule in `decisions[]` | `rules.md` | when the plan states a decision |
| 3. write the contract of a file | `templates/<role>.md`, only for the roles the change touches | when a task carries that role |
| 4. know what the tests must prove | `test-shape.md` | when the change has tests |
| 5. see the pattern | `examples/<role>.go`, only for those roles | when the shape is not obvious from the template |
| 6. avoid the trap | `anti-patterns.md` | when a rule is ambiguous |

That is why the sections are separate files and why one document holding all of them is a mistake: a
150-line guideline forces the planner to read every section to use one.

## A kind is a family of files, not one file

The governed project splits one concept across several files — an HTTP endpoint is a handler, a request
DTO, a response DTO, an error mapper and a router entry, each in its own directory. `planning.json`
declares that family per kind:

```jsonc
{
  "kind": "http-endpoint",
  "layer": "adapters",
  "guideline": "adapters/http/http-endpoint",
  "files": [
    { "role": "handler",       "path": "internal/adapters/http/handler/{slug}_http_handler.go",
                               "testPath": "internal/adapters/http/{slug}_http_handler_test.go" },
    { "role": "request",       "path": "internal/adapters/http/request/create_{slug}_request.go" },
    { "role": "response",      "path": "internal/adapters/http/response/create_{slug}_response.go" },
    { "role": "error-handler", "path": "internal/adapters/http/handler/error_handler.go",
                               "optional": true },
    { "role": "router",        "path": "internal/adapters/http/router.go", "optional": true }
  ]
}
```

The guideline follows: `## Where it lives` states every role and where it lives, `templates/<role>.md`
gives the shape of **each** role, and `examples/` carries one file per role, named after the role
(`examples/handler.go`, `examples/request.go`, …) so the planner can open exactly the pattern it needs.
A kind that declares a role it does not describe, or describes a file the family does not declare, is a
rejection (`GDL-ROLE-01`).

## Rules of the artifact itself

1. `templates/<role>.md` carries **signatures and fields only**. A body in any of them is a rejection (`GDL-BODY-01`):
   code is authored in IMPLEMENTING, from the contract the plan carries. Bodies are allowed in
   `examples/` only.
2. Rule identifiers are stable and unique per kind. Removing or renumbering one is a breaking change for
   every plan that cited it.
3. The example must compile in a project generated from `planning.json` — the guideline eval builds that
   project and runs `go build ./...` on the example.
4. Every path mentioned anywhere in the directory must match a `kinds[].path` pattern in
   `planning.json`. A guideline that names a path the layout does not have is a rejection
   (`GDL-PATH-01`).
5. `guideline.md` names the kind on its first heading (`# aggregate`) and the kind must exist in
   `planning.json` (`GDL-KIND-01`).
6. `guideline.md` stays short (≤ 40 lines): it is the entry point, not a second copy of the directory.
7. Every sibling file is listed in `## Contents`, and every file listed there exists (`GDL-INDEX-01`).

## Seeding

```bash
.agent-runtime/setup-guidelines <target>
```

Copies every missing kind directory and `.agent-runtime/planning.json` from the runtime defaults into
`<target>`, preserving the `guidelines/<layer>/<kind>/` tree. It **never overwrites** an existing file,
and prints what it skipped. Re-running it on a project that already has the files is a no-op.

## Validation

Both live with the catalog, not with a skill: seeding a project seeds the rules that judge its
guidelines.

```bash
python3 .agent-runtime/validate-guidelines.py --target .
python3 .agent-runtime/guidelines/eval/run.py --target .      # {results, passed, failed, total}
```

The plan skill keeps a single gate rule (`GATE-GDL-01`) that runs that eval, so one command still
covers everything in CI.

Walks every kind directory named by `planning.json`, checks the required files, the rule numbering, the
absence of bodies in `templates/*.md`, the contents index, the kind ↔ `planning.json` mapping and the path
patterns. Exit 1 with `path: message` per violation.

## v1 kinds

`domain/aggregate`, `domain/domain-test`, `application/command-handler`, `application/application-test`,
`adapters/http-endpoint`, `adapters/adapter-test`.

Their material comes from the retired catalog branch (`feat/grill-contract`, PR #5): the `Layer Rules`
section of each `SKILL.md`, the `references/*.md` files (for example
`test-domain/references/aggregate-testing.md`) and the `references/templates/*.tmpl` files. Re-cutting
that material means: keep the rules and the signatures, turn every template into `templates/<role>.md`,
promote one real file to `examples/`, and drop every scaffolding instruction.
