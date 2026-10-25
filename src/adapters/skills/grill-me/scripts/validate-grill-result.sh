#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCHEMA="$SCRIPT_DIR/../references/grill-result-v1.schema.json"
FIXTURES="$SCRIPT_DIR/../references/fixtures"

VALID="$FIXTURES/grill-result-v1-valid.json"
INVALID_SKILL="$FIXTURES/grill-result-v1-invalid-skill.json"
WRONG_STATE="$FIXTURES/grill-result-v1-wrong-state.json"

EXPLAIN=false
SKIP=""

for arg in "$@"; do
  case "$arg" in
    --explain) EXPLAIN=true ;;
    --skip=*) SKIP="${arg#--skip=}" ;;
  esac
done

results="["
passed=0
failed=0
total=0

add_result() {
  local id="$1" status="$2" severity="$3" message="$4" evidence="$5"
  local escaped
  escaped=$(printf '%s' "$evidence" | sed 's/\\/\\\\/g; s/"/\\"/g')
  if [ "$total" -gt 0 ]; then results+=","; fi
  results+="{\"id\":\"$id\",\"status\":\"$status\",\"severity\":\"$severity\",\"message\":\"$message\",\"evidence\":\"$escaped\"}"
  total=$((total + 1))
  if [ "$status" = "pass" ]; then passed=$((passed + 1)); else failed=$((failed + 1)); fi
}

should_skip() {
  local rule_id="$1"
  [ -n "$SKIP" ] && echo "$SKIP" | grep -qw "$rule_id"
}

# SCHEMA-01: Valid fixture passes schema validation
if ! should_skip "SCHEMA-01"; then
  evidence=$(node -e "
    const fs = require('node:fs');
    const schema = JSON.parse(fs.readFileSync('$SCHEMA', 'utf-8'));
    const fixture = JSON.parse(fs.readFileSync('$VALID', 'utf-8'));

    function validate(obj, schema, path) {
      if (schema.const !== undefined && obj !== schema.const) {
        return path + ': expected ' + JSON.stringify(schema.const) + ', got ' + JSON.stringify(obj);
      }
      if (schema.enum !== undefined) {
        if (!schema.enum.includes(obj)) {
          return path + ': value ' + JSON.stringify(obj) + ' not in ' + JSON.stringify(schema.enum);
        }
      }
      if (schema.type === 'object') {
        if (typeof obj !== 'object' || obj === null) {
          return path + ': expected object, got ' + typeof obj;
        }
        if (schema.required) {
          for (const req of schema.required) {
            if (!(req in obj)) {
              return path + ': missing required field ' + req;
            }
          }
        }
        if (schema.additionalProperties === false) {
          const allowed = new Set(Object.keys(schema.properties || {}));
          for (const key of Object.keys(obj)) {
            if (!allowed.has(key)) {
              return path + ': unknown field ' + key;
            }
          }
        }
        if (schema.properties) {
          for (const [key, propSchema] of Object.entries(schema.properties)) {
            if (key in obj) {
              const err = validate(obj[key], propSchema, path + '.' + key);
              if (err) return err;
            }
          }
        }
      }
      if (schema.type === 'array') {
        if (!Array.isArray(obj)) {
          return path + ': expected array, got ' + typeof obj;
        }
        if (schema.minItems !== undefined && obj.length < schema.minItems) {
          return path + ': array has ' + obj.length + ' items, min ' + schema.minItems;
        }
        if (schema.maxItems !== undefined && obj.length > schema.maxItems) {
          return path + ': array has ' + obj.length + ' items, max ' + schema.maxItems;
        }
        if (schema.items) {
          for (let i = 0; i < obj.length; i++) {
            const err = validate(obj[i], schema.items, path + '[' + i + ']');
            if (err) return err;
          }
        }
      }
      if (schema.type === 'string') {
        if (typeof obj !== 'string') {
          return path + ': expected string, got ' + typeof obj;
        }
        if (schema.format === 'uuid') {
          const uuidRe = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
          if (!uuidRe.test(obj)) {
            return path + ': invalid uuid format: ' + obj;
          }
        }
        if (schema.format === 'date-time') {
          if (isNaN(Date.parse(obj))) {
            return path + ': invalid date-time: ' + obj;
          }
        }
        if (schema.pattern) {
          const re = new RegExp(schema.pattern);
          if (!re.test(obj)) {
            return path + ': does not match pattern ' + schema.pattern + ': ' + obj;
          }
        }
      }
      if (schema.type === 'integer') {
        if (!Number.isInteger(obj)) {
          return path + ': expected integer, got ' + obj;
        }
        if (schema.const !== undefined && obj !== schema.const) {
          return path + ': expected ' + schema.const + ', got ' + obj;
        }
        if (schema.minimum !== undefined && obj < schema.minimum) {
          return path + ': ' + obj + ' < minimum ' + schema.minimum;
        }
        if (schema.maximum !== undefined && obj > schema.maximum) {
          return path + ': ' + obj + ' > maximum ' + schema.maximum;
        }
      }
      return null;
    }

    const err = validate(fixture, schema, 'root');
    if (err) { console.log(err); process.exit(1); }
    console.log('valid');
  " 2>&1)

  if [ "$evidence" = "valid" ]; then
    add_result "SCHEMA-01" "pass" "error" "Valid fixture passes schema validation" "$evidence"
  else
    add_result "SCHEMA-01" "fail" "error" "Valid fixture should pass schema validation" "$evidence"
  fi
fi

# SCHEMA-02: Invalid skill name rejected
if ! should_skip "SCHEMA-02"; then
  evidence=$(node -e "
    const fs = require('node:fs');
    const schema = JSON.parse(fs.readFileSync('$SCHEMA', 'utf-8'));
    const fixture = JSON.parse(fs.readFileSync('$INVALID_SKILL', 'utf-8'));

    function validate(obj, schema, path) {
      if (schema.enum !== undefined) {
        if (!schema.enum.includes(obj)) {
          return path + ': value ' + JSON.stringify(obj) + ' not in ' + JSON.stringify(schema.enum);
        }
      }
      if (schema.type === 'object') {
        if (typeof obj !== 'object' || obj === null) return null;
        if (schema.properties) {
          for (const [key, propSchema] of Object.entries(schema.properties)) {
            if (key in obj) {
              const err = validate(obj[key], propSchema, path + '.' + key);
              if (err) return err;
            }
          }
        }
      }
      if (schema.type === 'array') {
        if (!Array.isArray(obj)) return null;
        if (schema.items) {
          for (let i = 0; i < obj.length; i++) {
            const err = validate(obj[i], schema.items, path + '[' + i + ']');
            if (err) return err;
          }
        }
      }
      return null;
    }

    const err = validate(fixture, schema, 'root');
    if (err) {
      console.log('rejected: ' + err);
    } else {
      console.log('passed (unexpected)');
      process.exit(1);
    }
  " 2>&1)

  if echo "$evidence" | grep -q "^rejected:"; then
    add_result "SCHEMA-02" "pass" "error" "Invalid skill name rejected" "$evidence"
  else
    add_result "SCHEMA-02" "fail" "error" "Invalid skill name should be rejected" "$evidence"
  fi
fi

# STATE-01: State gate accepts AWAITING_APPROVAL with result
if ! should_skip "STATE-01"; then
  evidence=$(node -e "
    const fs = require('node:fs');
    const data = JSON.parse(fs.readFileSync('$VALID', 'utf-8'));

    function checkStateGate(phaseState, result) {
      if (phaseState !== 'AWAITING_APPROVAL') {
        return 'rejected: state is ' + phaseState + ', expected AWAITING_APPROVAL';
      }
      if (result === null || result === undefined) {
        return 'rejected: result is null or undefined';
      }
      return 'accepted';
    }

    const status = checkStateGate('IN_PROGRESS', data);
    const status2 = checkStateGate('AWAITING_APPROVAL', null);

    if (status !== 'rejected: state is IN_PROGRESS, expected AWAITING_APPROVAL') {
      console.log(status);
      process.exit(1);
    }
    if (status2 !== 'rejected: result is null or undefined') {
      console.log(status2);
      process.exit(1);
    }
    console.log('gate rejects IN_PROGRESS state and null result');
  " 2>&1)

  if echo "$evidence" | grep -q "^gate rejects"; then
    add_result "STATE-01" "pass" "error" "State gate rejects wrong state and null result" "$evidence"
  else
    add_result "STATE-01" "fail" "error" "State gate should reject wrong state and null result" "$evidence"
  fi
fi

results+="]"

TMPFILE=$(mktemp)
echo "$results" > "$TMPFILE"
node -e "
const fs = require('node:fs');
const r = JSON.parse(fs.readFileSync('$TMPFILE', 'utf-8'));
process.stdout.write(JSON.stringify({results: r, passed: $passed, failed: $failed, total: $total}));
"
rm -f "$TMPFILE"

if [ "$EXPLAIN" = true ]; then
  echo ""
  echo "Rules:"
  echo "  SCHEMA-01  Valid fixture passes schema validation (draft-07 subset)"
  echo "  SCHEMA-02  Invalid skill name in team[].skills[] is rejected"
  echo "  STATE-01   State gate rejects IN_PROGRESS state and null result"
  echo ""
  echo "State gate rule: consumers only read when phase.state=AWAITING_APPROVAL AND phase.result!=null"
  echo "Valid skill names: create-aggregate, create-command-handler, http-create-endpoint, test-domain, test-application, test-adapter, test-go-advanced"
fi

exit $failed