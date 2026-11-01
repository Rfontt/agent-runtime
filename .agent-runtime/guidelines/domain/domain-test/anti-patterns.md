# anti-patterns — domain-test

- A mock repository, clock, or publisher imported into a domain test.
- A loop over test data with a `switch` that recomputes the expected result.
- `want := Product{ID: got.ID}` or any expected value copied from the output.
- `err.Error() == "price must not be negative"` instead of `errors.Is`.
- Asserting only the renamed value and silently allowing in-place mutation.
- A fixture builder that calls `NewProduct` or branches on its arguments.
- A generated UUID, `time.Now`, `time.Sleep`, or infrastructure import in the test.
