# Seeding and validation

## Seeding

```bash
.agent-runtime/setup-guidelines <target>
```

Copies every missing kind directory and `.agent-runtime/planning.json` from the runtime defaults into
`<target>`, preserving the `guidelines/<language>/<layer>/<kind>/` tree. It **never overwrites** an
existing file, and prints what it skipped. Re-running it on a project that already has the files is a
no-op.

## Validation

Both live with the catalog, not with a skill: seeding a project seeds the rules that judge its guidelines.

```bash
python3 .agent-runtime/validate-guidelines.py --target .
python3 .agents/skills/guideline/scripts/eval.py --target . --layer <layer>   # {results, passed, failed, total}
```

The validator walks every kind directory named by `planning.json` and checks the required files, the rule
numbering, the absence of bodies in `templates/*.md`, the contents index, the kind ↔ `planning.json`
mapping and the path patterns. Exit 1 with `path: message` per violation.

The plan skill keeps a single gate rule (`GATE-GDL-01`) that runs that eval, so one command still covers
everything in CI.
