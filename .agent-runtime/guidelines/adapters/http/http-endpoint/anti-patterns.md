# anti-patterns — http-endpoint

- A handler that calculates price, checks ownership, or applies another domain invariant.
- A handler field typed as `*sql.DB`, a concrete repository, or an outbound HTTP client.
- A response struct exposing a domain aggregate directly or using PascalCase JSON tags.
- A missing `binding:"required"` tag on an input the use case requires.
- A second error envelope written directly in a handler instead of through `writeError`.
- Mapping one error code to multiple statuses or leaving a catalog entry unmapped.
- Rebuilding the whole router on registration instead of adding the route idempotently.
