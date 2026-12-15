---
name: adversarial-review
description: Audit complex or sensitive changes for regressions, unsafe assumptions and missing tests.
---

# Audit a change

1. Inspect `git status --porcelain=v1 -uall`, staged and unstaged changes and the diff from the intended base. Check new files, deletions, renames and scope.
2. Use `references/audit-rubric.md` as a checklist only. Review-only requests authorize no fixes. Derive counterexamples from the original request and run the project's full checks and targeted reproductions in an authorized environment.
3. Only the parent delegates. Check actual permissions and external tools first. Only for tasks explicitly delegated to Sol, request fresh review of an existing checked candidate. Check coverage and unresolved findings. For an explicit Sol review without a candidate, use study on approved inputs and disclose missing diff context. Never start implementation just to review.
4. Order findings by severity. Give the location, impact and minimal remedy. Distinguish reproduced failures (command, exit code, sanitized output), material risks supported by code but unconfirmed at runtime (path and missing test), and unknowns (missing evidence).

Report unrun checks separately. Fix only within the requested scope and recheck after the final edit.
