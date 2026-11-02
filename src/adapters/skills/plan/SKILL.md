---
name: plan
description: Turns an approved grill contract into a design a human can approve — affected components, at most two alternatives with one chosen, decisions each citing a guideline rule, and tasks whose files carry contracts and whose tests carry behaviour specs. Read-only. Use when the user says "/plan", "plan this", "desenha o plano", or right after a grill contract was approved.
---

# /plan

Turns an approved contract into a **design**, never code. Code is authored in IMPLEMENTING, from the contract
each task carries. Read-only: this stage opens files and writes one result, it never edits the project.

Preconditions: the grill contract is approved · the project is governed (`.agent-runtime/planning.json`
exists — otherwise `setup-guidelines <target>`) · the CLIs are at `.agents/skills/plan/scripts/`.

## Steps

1. **Read the contract.** Its answers are the requirements; what it does not answer is a question for the
   human gate, not an invention.

2. **Map the project.**

   ```bash
   python3 .agents/skills/plan/scripts/index-project.py --target <root>
   ```

3. **Read the shape of every kind the change touches.**

   ```bash
   python3 .agents/skills/plan/scripts/describe-kind.py --target <root> --kind <kind>
   ```

   Start at `guideline.md`; then only what the step needs. Exit 3 or 4 is a hard stop: a shape you could
   not read is a shape you do not invent.

4. **For an update, see how the project already does it.**

   ```bash
   python3 .agents/skills/plan/scripts/find-examples.py --target <root> --kind <kind> [--path <file>]
   ```

5. **Design.** Affected components, at most two alternatives with exactly one chosen, and one decision per
   real fork. A decision cites a guideline rule or a written convention; without a source it is an opinion.

6. **Task list.** One task per unit a single agent can implement and verify, each naming the files it
   creates or updates and the tests it needs. Details: `references/steps.md`.

7. **Validate before the gate.**

   ```bash
   python3 .agents/skills/plan/scripts/validate-plan.py --target <root> --plan <result.json>
   ```

   A plan that fails the validator never reaches the human.

8. **Stop at the gate.** Present and wait. Approval is the human's; no step of this skill decides that the
   plan is good enough.

## Examples

**New endpoint** — `/plan` for "deposit into an account": `index-project` → `describe-kind` for
`http-endpoint` and `command-handler` → `find-examples` for both → one alternative chosen (reuse the existing
error mapper) → three tasks → `validate-plan` → present.

**Aggregate update** — a contract that adds a rule to `Account`: `describe-kind aggregate` →
`find-examples --kind aggregate` → the rule lives in the aggregate, the handler only passes the value → task
for the aggregate, task for its test, task for the call site → `validate-plan` → present.

## What to read

| File | When |
|---|---|
| `references/steps.md` | designing: what a task must carry, what each step decides |
| `references/guideline-contract.md` | how a guideline is read in layers |
| `references/knowledge-clis.md` | the three CLIs, exit codes, output contracts |
| `references/troubleshooting.md` | a CLI or the validator refused |
| `references/plan-result-v2.schema.json` | the result the gate consumes |
| `assets/templates/plan.md`, `assets/templates/decision.md` | the shape the human reads |
