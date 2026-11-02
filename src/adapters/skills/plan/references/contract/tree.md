# The tree, and the path invariant

```
src/adapters/guidelines/
  go/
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

The module path is `<layer>/[<adapter>/]<kind>/`, resolved under `src/adapters/guidelines/<language>/`:
a domain or application kind sits directly under its layer, an adapter kind is namespaced by the adapter it
belongs to (`adapters/http/http-endpoint`), because a project has several. `go/` is the language segment;
a future `ts/` catalog is a sibling. `setup-guidelines` seeds `src/adapters/guidelines/go/` into
`.agent-runtime/guidelines/go/`, preserving the same shape. `planning.json` records the language-qualified
path without a trailing slash, and the path must name the kind's layer and end with the kind's name — that
is the invariant the validator enforces, and the reason a kind can be found without consulting anything
but its own directory.
