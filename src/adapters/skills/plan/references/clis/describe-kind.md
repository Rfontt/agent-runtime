# `describe-kind.py` — the guideline lookup

```bash
describe-kind.py --target <root> (--kind <kind> | --list)
```

```jsonc
{ "kind": "aggregate",
  "layer": "domain",
  "path": "internal/domain/{slug}/{slug}.go",
  "testPath": "internal/domain/{slug}/{slug}_test.go",
  "guidelinePath": ".agent-runtime/guidelines/go/domain/aggregate",
  "entry": "guideline.md",
  "files": ["guideline.md", "rules.md", "templates/aggregate.md", "examples/aggregate.go"],
  "provided": true }
```

`--list` prints every kind as `{kind, layer, guidelinePath, provided}`. Exit 3 for an unknown kind, exit 4
when the kind exists in `planning.json` but its guideline directory or entry file is absent — the planner
must never invent a shape it could not read.
