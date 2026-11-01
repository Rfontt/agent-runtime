# anti-patterns — command-handler

- A handler that validates price, status, ownership, or another business invariant itself.
- A handler field typed as a concrete PostgreSQL, Redis, or HTTP adapter.
- A `Handle` signature without `context.Context` or without `context` first.
- Saving an aggregate before its domain method succeeds.
- Returning a partially filled Result together with an error.
- Discarding a repository error and returning success.
- Importing `database/sql`, `net/http`, or a transport framework into the application layer.
