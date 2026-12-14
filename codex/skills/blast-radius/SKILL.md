---
name: blast-radius
description: Trace a shared change across callers, data formats, configuration and runtime boundaries.
---

# Check the impact of a change

1. Compare the diff with its consumers. Cover signatures, results, failure paths and side effects.
2. Trace dynamic keys, serialization, sibling readers and writers, flags, environment and storage. Skip unrelated private helpers.
3. For each risky boundary, identify what must still work and a concrete counterexample. Exercise the real path in an authorized environment.
4. Report implicit changes and confirmed or cleared risks with file and line, command and observed output. Mark untested paths `UNPROVEN` and identify missing evidence.
