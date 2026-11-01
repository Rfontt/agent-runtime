# test shape — domain-test

The constructor has one valid case and one case per rejection rule in a single table. The
factory identity test proves the supplied ID is retained. Every mutation gets a test that
asserts the new value, preserves the original, and compares any error with `errors.Is`.
Every forbidden transition starts from a fixture already in that state, asserts the domain
sentinel, and proves the value did not change.

Use SCREAMING_SNAKE_CASE UUID constants and colour each failure with the function and its
actual inputs. Aggregate tests cover invariants; value-object, entity, service, and policy
tests follow the same table and fixture rules without repeating an aggregate invariant.
