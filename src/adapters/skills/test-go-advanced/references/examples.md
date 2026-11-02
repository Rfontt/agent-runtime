# Runnable Examples

An example is documentation that runs. `go test` compiles it, executes it, and compares its
output with the `// Output:` comment — so the doc cannot drift from the code.

## Anatomy

```go
package product_test

import (
	"fmt"

	"example.com/project/internal/domain/product"
)

func ExampleNewProduct() {
	got, err := product.NewProduct(product.AggregateID("550e8400-e29b-41d4-a716-446655440001"), "keyboard", 49.90)
	if err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println(got.Description, got.Price)
	// Output: keyboard 49.9
}
```

- No parameters, name starts with `Example`.
- The output comment is compared after trimming leading and trailing whitespace.
- `// Unordered output:` matches the same lines in any order — use it for maps.
- An example without an output comment compiles but does not run. It still guarantees the
  code builds, which is useful for snippets that need a network or a database.

## Naming

| Name | Documented symbol |
|---|---|
| `Example()` | the package |
| `ExampleNewProduct()` | function `NewProduct` |
| `ExampleProduct()` | type `Product` |
| `ExampleProduct_Rename()` | method `Rename` on `Product` |
| `ExampleProduct_suffix()` | a second example of `Product` |

The suffix for multiple examples must start with a lowercase letter.

## When to write one

- A new package ships at least one runnable example (Go Code Review Comments).
- A public API whose usage is not obvious from the signature.
- A type with a non-trivial construction sequence.

Examples live in `example_test.go`, usually in the `_test` package, so they exercise the API
from the outside exactly like a user would.

## Rules

- Print the result; do not call `t.Errorf`. There is no `*testing.T` in an example.
- Keep the output comment byte-exact. A trailing space breaks the test.
- Never rely on ordering you do not control; use `// Unordered output:` or sort first.
- An example that needs a database or a network belongs without an output comment.

## Sources

- https://go.dev/blog/examples
- https://pkg.go.dev/testing (Examples)
- https://go.dev/wiki/CodeReviewComments (Examples)
