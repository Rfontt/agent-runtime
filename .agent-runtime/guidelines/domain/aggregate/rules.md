# rules — aggregate

- RULE-AGGREGATE-01 Place the aggregate at `internal/domain/{slug}/{slug}.go` in package `{slug}` with type name `{Name}`.
- RULE-AGGREGATE-02 Define `ID` as `domain.AggregateID` and keep the identity in the exported field named `ID`.
- RULE-AGGREGATE-03 The factory is named `New{Name}`, takes `ID` first, and returns `(*{Name}, error)`.
- RULE-AGGREGATE-04 A successful factory assigns every field and validates all invariants before returning the aggregate.
- RULE-AGGREGATE-05 Keep state changes inside named domain methods and never expose a public setter.
- RULE-AGGREGATE-06 Invalid input returns a typed domain error or `domain.ConstraintValidationError`; never return a partially formed aggregate.
- RULE-AGGREGATE-07 Every domain error implements the `error` interface through an `Error() string` method.
- RULE-AGGREGATE-08 Keep aggregate logic independent of repositories, databases, HTTP, clocks, and logging.
- RULE-AGGREGATE-09 Use value receivers for read-only predicates and pointer receivers only for state-changing methods.
- RULE-AGGREGATE-10 Put domain errors in `internal/domain/{slug}/{slug}_exceptions.go` when the family has more than one error.
- RULE-AGGREGATE-11 Put the repository interface in `internal/domain/{slug}/{slug}_repository.go` and keep its methods context-first.
- RULE-AGGREGATE-12 Put domain event payloads in `internal/domain/{slug}/{slug}_domain_event.go` and keep them free of business methods.
