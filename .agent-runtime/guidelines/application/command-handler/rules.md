# rules — command-handler

- RULE-COMMAND-HANDLER-01 Place the use case at `internal/application/{slug}/command/{name_snake}_command_handler.go` in package `command`.
- RULE-COMMAND-HANDLER-02 Keep Command and Result as plain data structs with exported fields and no methods.
- RULE-COMMAND-HANDLER-03 Define the use-case interface with `Handle(ctx context.Context, cmd {Action}{Aggregate}Command) (*{Action}{Aggregate}Result, error)`.
- RULE-COMMAND-HANDLER-04 The `Handle` method receives `context.Context` as its first parameter and forwards it to every port call.
- RULE-COMMAND-HANDLER-05 The handler struct stores domain interfaces only, never a concrete repository, database handle, HTTP client, or logger type.
- RULE-COMMAND-HANDLER-06 Construct the handler only through `New{Action}{Aggregate}CommandHandler` with its ports as parameters.
- RULE-COMMAND-HANDLER-07 Delegate every business rule to the aggregate; the handler may coordinate, map, and translate errors but must not decide policy.
- RULE-COMMAND-HANDLER-08 Load and save only through domain repository ports and return the full Result on success.
- RULE-COMMAND-HANDLER-09 Translate a port or domain failure into a named application error or the original wrapped error; never swallow it.
- RULE-COMMAND-HANDLER-10 Return a zero Result whenever `Handle` returns an error.
