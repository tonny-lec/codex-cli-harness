---
name: root-cause-debug
description: Reproduce bugs, regressions and unexpected hook decisions.
---

# Debug a failure

Capture the input, command, environment and sanitized failure. Isolate timing and shared state. Test competing causes against primary evidence with the smallest distinguishing experiment. Use `references/abduction-log.md` for complex cases.

Only for tasks explicitly delegated to Sol, delegate study, fixes and tests separately as needed. For a question, stop after reporting evidence and uncertainty. When a fix is requested, retain a regression that fails on the original, repair the invariant, rerun the reproduction and project checks and state remaining gaps.
