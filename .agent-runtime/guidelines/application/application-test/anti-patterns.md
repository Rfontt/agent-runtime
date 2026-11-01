# anti-patterns — application-test

- A mocked aggregate, value object, Result, or clock instead of a port.
- A success case that only counts calls and never checks the Result or saved value.
- A test that duplicates a domain rejection table instead of asserting the application error.
- `assert.Equal(t, "product not found", err.Error())` instead of `errors.Is`.
- A fixture whose expected Result copies an ID from the actual Result.
- A `switch` in test setup that reimplements handler selection or branching.
- A test that imports SQL, HTTP, an ORM, or reads a developer machine path.
- A test that asserts the order of two unrelated port calls.
