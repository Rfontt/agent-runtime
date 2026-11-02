# Plan — {feature}

Approved contract: `{workflow_id}` · target: `{project}` · base commit: `{sha}`

## Design

{two or three sentences: what the change is, in the project's own vocabulary}

### Affected components

| Package | File role | Action |
|---|---|---|
| `internal/domain/{slug}` | aggregate | {create \| update} |

### Alternatives

| # | Alternative | Chosen | Why this one / cost of the other |
|---|---|---|---|
| 1 | {approach} | yes | {reason} |
| 2 | {approach} | no | {cost} |

### Decisions

| # | Decision | Source |
|---|---|---|
| D1 | {what was decided} | `RULE-<KIND>-NN` |

## Tasks

### T1 — {name}

- **Files**

| Path | Action | Role | Contract |
|---|---|---|---|
| `{path}` | create | {role} | {signature summary} |

- **Tests**

| Path | Spec |
|---|---|
| `{test_path}` | {behaviours, named as the use case} |

- **Verification**: `{commands}`

## Risks

- {what could break, and what proves it did not}

## Out of scope

- {explicitly not in this change}
