---
name: plan-change
description: Plan changes across modules, APIs, schemas, CI or harness boundaries. Prioritize risk and reversibility. Skip routine local edits and read-only research.
---

# Plan a change

Inspect entry points, callers, related implementations and tests. Use `references/plan-template.md` to capture the following before editing.

- Explain the decision, alternatives, assumptions, affected users and rollback strategy.
- Tie acceptance examples to allowed files, intended changes, protected invariants and exact fast and full checks. Limit edits to the same contract.
- Obtain explicit approval before breaking schemas or public APIs, adding dependencies or changing security policy.

Verify each increment. Run the agreed checks on the final diff and report the target, observed results and any gaps.
