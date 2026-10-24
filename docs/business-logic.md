# Business Logic

## Domain Invariants

### WorkflowId / PhaseId / CapabilityId

- IDs must be valid UUIDs (format `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`).
- Two IDs are equal when their string values match (`value === other.value`).
- IDs are immutable (readonly).

### Workflow

- `start(prompt)` creates a workflow with state `IN_PROGRESS` and empty phases.
- Phases are immutable — `addPhase()` and `replacePhase()` return a new `Workflow` instance.
- **Last phase must be concluded**: `addPhase()` throws if the last phase is not `COMPLETED` or `APPROVED` (skip check when phases list is empty).
- `replacePhase(phaseId, newPhase)` swaps the phase with matching ID; no state validation on the replaced phase.

### Phase

- Immutable aggregate — `approve()` returns a new `Phase` with state `APPROVED`.
- All fields (id, type, state) are readonly.

### Policy

- `Policy` holds an ordered list of `PolicyRule` (`ALLOW` | `DENY`).
- Empty rule list is valid (no rules = no restrictions).
- Rules are preserved in insertion order.

### Gate

- `Gate.check(capability, phase)` determines if a capability is allowed for a given phase.
- `GateDecision` / `GateResult` carry `{ allowed: boolean, reason: string }`.

### DecisionService

- `evaluate(policy, capability, phase)` returns a `DecisionResponse` with the resulting rule and reason.

### PhaseRepository

- `changePhase(id, workflowId, from, to)` transitions a phase type within a workflow.
- Implementation must validate the transition against allowed phase transitions.

### WorkflowRepository

- `save(workflow)` persists the full workflow aggregate.
- `findById(id)` returns the workflow or `null` if not found.

## Application Rules

### CreateWorkflow

| Rule | Enforcement |
|------|-------------|
| Prompt must be non-empty | Application validates before calling domain |
| Initial phase is always `GRILLING` | Handler hardcodes the phase type |
| Initial phase state is `IN_PROGRESS` | Handler hardcodes the state |
| Workflow is persisted before returning | `workflowRepository.save()` called in handler |

### AddPhase

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | `findById` returns `null` → throw `WORKFLOW_NOT_FOUND` |
| Last phase must be concluded | Domain enforces in `Workflow.addPhase()` |
| New phase state is `IN_PROGRESS` | Handler hardcodes the state |
| Workflow is persisted after adding | `workflowRepository.save()` called in handler |

### ApprovePhase

| Rule | Enforcement |
|------|-------------|
| Workflow must exist | `findById` returns `null` → throw `WORKFLOW_NOT_FOUND` |
| At least one phase must be `IN_PROGRESS` | `find()` returns `undefined` → throw `NO_PHASE_IN_PROGRESS` |
| Phase transitions to `APPROVED` | Domain: `phase.approve()` returns new Phase with state `APPROVED` |
| Workflow is persisted after approval | `workflowRepository.save()` called in handler |

## Phase Lifecycle

```
AWAITING_APPROVAL → APPROVED
IN_PROGRESS → COMPLETED

Only COMPLETED or APPROVED phases allow adding a new phase.
```

## Error Codes

| Error | Meaning |
|-------|---------|
| `WORKFLOW_NOT_FOUND` | Workflow does not exist in repository |
| `NO_PHASE_IN_PROGRESS` | No phase with `IN_PROGRESS` state found in workflow |
| `Cannot add phase: last phase is not concluded` | Last phase must be `COMPLETED` or `APPROVED` before adding a new one |