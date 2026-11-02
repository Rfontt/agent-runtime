# rules — command-handler

- RULE-COMMAND-HANDLER-01 Place the command at `internal/application/{slug}/command/{name_snake}_command.go` in package `command`.
- RULE-COMMAND-HANDLER-02 Keep the command and Result as plain data structs with exported fields and no methods.
- RULE-COMMAND-HANDLER-03 Place the Result, use-case interface, handler struct, constructor, and `Handle` method in `internal/application/{slug}/command/{name_snake}_command_handler.go`.
- RULE-COMMAND-HANDLER-04 Define the use-case interface with `Handle(ctx context.Context, cmd {Action}{Aggregate}Command) (*{Action}{Aggregate}Result, error)`.
- RULE-COMMAND-HANDLER-05 The `Handle` method receives `context.Context` first and forwards it to every port call.
- RULE-COMMAND-HANDLER-06 The handler struct stores domain interfaces only, never a concrete repository, database handle, HTTP client, or logger type.
- RULE-COMMAND-HANDLER-07 Construct the handler only through `New{Action}{Aggregate}CommandHandler` with its ports as parameters.
- RULE-COMMAND-HANDLER-08 Delegate every business rule to the aggregate; the handler coordinates, maps errors, and persists the result.
- RULE-COMMAND-HANDLER-09 Translate a port or domain failure into a named application error or the original wrapped error; never swallow it.
- RULE-COMMAND-HANDLER-10 Return a zero Result whenever `Handle` returns an error.
- RULE-COMMAND-HANDLER-11 Put application-owned sentinel errors in `internal/application/{slug}/command/errors.go` when they are shared by more than one handler or adapter.
