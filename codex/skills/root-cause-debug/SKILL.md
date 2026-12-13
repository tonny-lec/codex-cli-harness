---
name: root-cause-debug
description: Reproduce bugs, regressions and unexpected hook decisions. Skip greenfield work.
---

# Debug a failure

1. Capture the failing input, command, environment and sanitized output. Isolate timing or shared state for intermittent failures.
2. Check plausible causes against primary evidence. Run the smallest experiment that distinguishes them. For complex cases use `references/abduction-log.md`.
3. Add a regression that fails for the observed reason. Fix the failing invariant without hiding errors, delaying tests or weakening assertions.
4. Re-run the reproduction and project checks on the final change. State residual uncertainty.
