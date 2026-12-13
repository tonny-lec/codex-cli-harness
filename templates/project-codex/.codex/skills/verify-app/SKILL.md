---
name: verify-app
description: >
  Project-specific end-to-end, UI, API, or CLI runtime verification procedure supplementing ./.codex/verify.sh.
  Use when verifying end-to-end application behavior, server startup, or UI/browser flows in this repository.
  Do NOT use for unrelated repositories or pure unit-level checks already covered by ./.codex/verify.sh --fast.
---

# Verify App

Run project-specific end-to-end verification after `./.codex/verify.sh --fast` passes.

## Procedure
1. **Run Automated Suite**: Execute `./.codex/verify.sh --full` and confirm exit code `0`.
2. **Start / Exercise Application**:
   - Define the exact startup command, health endpoint, or CLI smoke command for this repository.
   - Verify expected HTTP status, DOM state, or CLI output with real execution.
3. **Cleanup**: Ensure background dev servers or temporary test data are torn down before concluding.
