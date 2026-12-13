---
name: blast-radius
description: >
  Trace what a small or suspicious change could break across callers, serialization formats, CLI flags, config files, and runtime boundaries, and prove the decisive safety fact by executing code.
  Use before or after modifying shared helpers, schemas, CLI arguments, hooks, or cross-module boundaries.
  Do NOT use for isolated private helpers with no external callers or serialization boundaries.
---

# Blast Radius

Trace downstream and cross-boundary impact beyond symbol grep, and prove safety with real execution.

## Procedure
1. **Read the Change**: Inspect the diff, changed signatures, return shapes, error paths, and side effects.
2. **Look Where Grep Stops**: Follow dynamic keys (JSON/TOML/dict fields, CLI flags, env vars, DB columns, config files), symmetric sibling consumers, and serialization boundaries.
3. **Find the 1 Decisive Safety Fact**: Identify the single invariant that clears the change (or the concrete scenario that breaks it).
4. **Prove It with Code**: Run a targeted test or reproduction command exercising the real code path and record the exact output.

## Output
- **What Changed**: Concise summary including implicit behavior changes.
- **Decisive Safety Fact**: Proven by executed command/output (or marked `UNPROVEN` with exact gap).
- **Confirmed Risks / Cleared Paths**: Cite `file:line` for each.
