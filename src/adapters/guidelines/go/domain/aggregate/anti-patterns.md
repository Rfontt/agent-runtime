# anti-patterns — aggregate

- A public `SetPrice` or exported field assignment that bypasses an invariant.
- A mutating method with a pointer receiver that edits the existing aggregate in place.
- A factory that returns an aggregate before calling `validate`.
- A repository, transaction, HTTP request, or SQL import in the domain package.
- Comparing `err.Error()` strings instead of a sentinel or typed error.
- Returning a bare `errors.New` at a call site when the domain already owns a named error.
- A field that exists only to satisfy a response DTO or database column.
