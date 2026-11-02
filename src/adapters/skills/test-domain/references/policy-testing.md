# Policy Testing

A policy maps an input to a decision. The test is a decision table: one row per rule plus
one row for the fallback. The assertion compares the whole decision, never the rule name
alone — a policy that returns the right rule with the wrong reason is still wrong.

## Decision table

```go
package policy

import "testing"

func TestEvaluate(t *testing.T) {
	tests := []struct {
		name  string
		input DecisionInput
		want  DecisionResponse
	}{
		{
			name:  "denies a write outside the allowed path",
			input: aWriteRequest("/etc/passwd"),
			want:  aDenyResponse("path outside the workspace"),
		},
		{
			name:  "allows a write inside the allowed path",
			input: aWriteRequest("/workspace/notes.md"),
			want:  anAllowResponse("path inside the workspace"),
		},
		{
			name:  "allows by default when no rule matches",
			input: anUnclassifiedRequest(),
			want:  anAllowResponse("allowed by default"),
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Evaluate(tt.input)

			if got != tt.want {
				t.Errorf("Evaluate(%+v) = %+v, want %+v", tt.input, got, tt.want)
			}
		})
	}
}
```

`DecisionResponse` is a comparable struct, so `!=` is the whole-object comparison. If the
decision holds slices or maps, compare with `reflect.DeepEqual` (or `cmp.Diff`) once,
never field by field.

## Rules

- Rule order matters: include one case that would match two rules and assert which one
  wins.
- The fallback is a case. A policy with no fallback test hides the day the default flips.
- Each case uses a fixture builder for the input (`aWriteRequest(path)`), not an inline
  literal that repeats the shape.
- Every expected value is hardcoded in the table — never derived from `got` or from the
  input.
- Deny cases assert the reason string because the reason is part of the contract the caller
  logs.

## Property worth checking

When the policy guarantees "deny is never upgraded", express it as an invariant over the
table:

```go
func TestEvaluate_DenialIsMonotonic(t *testing.T) {
	denied := Evaluate(aWriteRequest("/etc/passwd"))
	allowed := Evaluate(aWriteRequest("/workspace/notes.md"))

	if denied.Rule == "ALLOW" && allowed.Rule == "DENY" {
		t.Fatalf("inverted decisions: %+v, %+v", denied, allowed)
	}
}
```

## Sources

- https://go.dev/wiki/TestComments (Compare Full Structures, Print Diffs)
- https://go.dev/wiki/TableDrivenTests
