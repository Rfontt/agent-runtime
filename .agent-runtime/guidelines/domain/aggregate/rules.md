# rules — aggregate

- RULE-AGGREGATE-01 Place the aggregate at `internal/domain/{slug}/{slug}.go` with package name `{slug}` and type name `{name}`.
- RULE-AGGREGATE-02 Define `ID` as `domain.AggregateID` and keep the aggregate identity in the exported field named `ID`.
- RULE-AGGREGATE-03 The factory is named `New{Name}`, takes `ID` first, and returns `(*{Name}, error)`.
- RULE-AGGREGATE-04 A successful factory assigns the supplied identity and returns a value whose every field passed validation.
- RULE-AGGREGATE-05 Keep the aggregate immutable: every mutating method returns a new instance and never changes its receiver.
- RULE-AGGREGATE-06 Never expose a public setter; state changes go through named business methods that validate the resulting state.
- RULE-AGGREGATE-07 Invalid constructor input and forbidden transitions return a sentinel or typed domain error; never return a partially formed aggregate.
- RULE-AGGREGATE-08 Every domain error implements the `error` interface through an `Error() string` method.
- RULE-AGGREGATE-09 Keep aggregation and invariant logic independent of repositories, databases, HTTP, clocks, and logging.
- RULE-AGGREGATE-10 Business methods use a value receiver when the aggregate is immutable and return the new aggregate alongside any error.
