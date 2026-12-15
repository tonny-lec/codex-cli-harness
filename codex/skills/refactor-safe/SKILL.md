---
name: refactor-safe
description: Simplify code while preserving observable behavior. Keep feature or bug changes separate.
---

# Refactor safely

1. Run existing checks. Pin uncovered behavior with characterization tests before restructuring.
2. Trace callers and compare ownership, authorization and error handling. Only for tasks explicitly delegated to Sol, delegate each change and its tests with explicit files and invariants. Recheck inputs after integration.
3. Remove proven dead code and simplify in independently testable steps. Recheck after each step. Avoid wrappers that merely relocate duplication.
4. For large migrations, use `references/strangle-refactor.md`. Verify the final diff preserves API, schema, configuration and runtime behavior.
