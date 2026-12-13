# Audit checklist

- Inspect every changed path, including new files, deletions and renames.
- Look for suppressed diagnostics, skipped or vacuous tests, swallowed errors, arbitrary waits and inflated timeouts.
- Check untrusted paths, symlinks, permissions, sensitive data, external I/O limits and separation of nested repositories.
- Test failure and boundary cases. Distinguish reproduced failures from credible risks with missing evidence.
- Report artifacts, unrequested dependencies and unrelated changes. Edit only if fixes are in scope.
