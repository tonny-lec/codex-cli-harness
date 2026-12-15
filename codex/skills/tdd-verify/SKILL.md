---
name: tdd-verify
description: Add behavioral tests and verify changed contracts. Skip read-only work and prose.
---

# Test a change

Derive acceptance examples from the request. Use `references/test-pyramid.md` for normal, boundary, failure and abuse cases. Demonstrate the intended failure on the original and keep the regression. Check outputs and side effects after the smallest fix.

Only for tasks explicitly delegated to Sol, keep independent checks private from builders and report candidate checks separately. After integration run the harness root fast check or actual project commands. If unavailable, run a meaningful alternative. Report target, commands, results and gaps.
