# Test Pyramid & Case Checklist

## Coverage Dimensions per Behavior
1. **Contract (Happy Path)**: Expected inputs produce exact expected outputs/side effects.
2. **Boundaries**: Empty string/slice, `0`, `1`, max size (`4096` bytes, etc.), trailing slashes, non-ASCII.
3. **Failure Paths**: Malformed syntax, missing required fields, non-zero subprocess exits, timeouts.
4. **Security & Isolation**: Protected path globs, secret redaction, symlink/worktree edge cases, fail-closed vs fail-open behavior.

## Anti-Patterns to Reject
- Asserting only `is_ok()` without checking returned payload or side effects.
- Mocking the exact unit under test so nothing real runs.
- Disabling lints or skipping failing tests instead of fixing root causes.
