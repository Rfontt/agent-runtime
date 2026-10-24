#!/usr/bin/env bash
# verify-test-patterns.sh — Check if tests follow the documented patterns
# Usage: ./scripts/verify-test-patterns.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FAILURES=0

check() {
  local description="$1"
  local pattern="$2"
  local path="$3"
  local exclude="${4:-}"

  local matches
  if [[ -n "$exclude" ]]; then
    matches=$(grep -rnE "$pattern" "$path" | grep -vE "$exclude" || true)
  else
    matches=$(grep -rnE "$pattern" "$path" || true)
  fi

  if [[ -n "$matches" ]]; then
    echo "FAIL: $description"
    echo "$matches"
    echo
    FAILURES=$((FAILURES + 1))
  fi
}

echo "=== Verifying test patterns ==="
echo

# 1. No nullish coalescing (??) in fixture files
echo "--- Fixtures: no ?? operator ---"
check \
  "Fixtures must use destructuring defaults, not ??" \
  '\?\?' \
  "$ROOT/test"

# 2. No logic in test files
echo "--- Tests: no logic (if/for/while/switch/?:) ---"
check \
  "Tests must not contain 'if ('" \
  '\bif\s*\(' \
  "$ROOT/test" \
  'test/application.*(command\.workflowId|toHaveBeenCalledWith)' 

check \
  "Tests must not contain 'for ('" \
  '\bfor\s*\(' \
  "$ROOT/test"

check \
  "Tests must not contain 'while ('" \
  '\bwhile\s*\(' \
  "$ROOT/test"

check \
  "Tests must not contain 'switch ('" \
  '\bswitch\s*\(' \
  "$ROOT/test"

check \
  "Tests must not contain ternary '? ... :'" \
  '\?\s+.+\s+:' \
  "$ROOT/test"

# 3. No single-letter variable names
echo "--- Tests: no single-letter variable names ---"
check \
  "Tests must not use single-letter variables like 'const a ='" \
  '\bconst\s+[a-z]\s*=' \
  "$ROOT/test" \
  '//|\*|\.md'

# 4. No result.xxx used to build expected
echo "--- Tests: no expected derived from result ---"
check \
  "Expected objects must not derive from 'result.'" \
  'result\.\w+' \
  "$ROOT/test" \
  'result\.state|result\.phases|result\.phaseType|result\.previousState|result\.newState|expect\(result\)'

# 5. Fast-check uses fc.uuid() not fc.string() for ID generation
echo "--- Fast-check: fc.uuid() for ID generation ---"
check \
  "WorkflowId/PhaseId/CapabilityId tests must use fc.uuid(), not fc.string()" \
  'fc\.string\b' \
  "$ROOT/test/domain/workflow" \
  ''
check \
  "WorkflowId/PhaseId/CapabilityId tests must use fc.uuid(), not fc.string()" \
  'fc\.string\b' \
  "$ROOT/test/domain/phase" \
  ''
check \
  "WorkflowId/PhaseId/CapabilityId tests must use fc.uuid(), not fc.string()" \
  'fc\.string\b' \
  "$ROOT/test/domain/capabilities" \
  ''

# 6. No field-by-field assertions — compare full objects from fixtures
echo "--- Tests: no field-by-field assertions ---"
check \
  "Field-by-field assertion detected (!. pattern). Compare full object with toEqual()" \
  'expect\([a-zA-Z]+!\.[a-zA-Z]+' \
  "$ROOT/test"

# 7. No domain method calls in fixture files
echo "--- Fixtures: no domain method calls ---"
FIXTURE_MATCHES=$(find "$ROOT/test" -name "*Fixture*" -type f -exec grep -nE '\.(start|addPhase|approveLastPhase|replacePhase|approve)\(' {} + 2>/dev/null || true)
if [[ -n "$FIXTURE_MATCHES" ]]; then
  echo "FAIL: Fixture must not call domain methods (.start, .addPhase, .approve, etc.)"
  echo "$FIXTURE_MATCHES"
  echo
  FAILURES=$((FAILURES + 1))
fi

# Summary
echo "=== Results ==="
if [[ $FAILURES -eq 0 ]]; then
  echo "All patterns verified. ✅"
else
  echo "$FAILURES pattern violations found. ❌"
  exit 1
fi