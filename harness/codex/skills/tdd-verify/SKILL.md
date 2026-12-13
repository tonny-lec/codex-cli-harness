---
name: tdd-verify
description: Add behavioral tests and verify changed contracts. Skip read-only investigations and prose edits.
---

# Test a change

- Derive observable acceptance examples from the request. Use `references/test-pyramid.md` to choose a normal case, relevant boundaries, failures and abuse cases.
- Establish that the test detects the intended failure on the original version. Keep the regression. Preserve meaningful assertions and exercise the real behavior.
- Implement the smallest change that passes. Check the expected output and side effects.
- After the final edit run the configured fast check from the harness root, or the project's actual checks. Report target, commands, outcomes and gaps. A missing or unconfigured script requires a real alternative check.
