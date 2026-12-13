---
name: adversarial-review
description: Audit complex or sensitive changes before merge. Check scope, security, failure paths and test coverage. Skip trivial formatting and typos.
---

# Audit a change

1. Inspect `git status --porcelain=v1 -uall`, staged and unstaged changes and the diff from the intended base. Check new files, deletions, renames and scope.
2. Use `references/audit-rubric.md` as a checklist only. Review-only requests authorize no fixes. Derive counterexamples from the original request and run the project's full checks and targeted reproductions in an authorized environment.
3. Only the parent decides whether independent review or reproduction adds evidence. Child roles inherit parent permissions. For enforced isolation, check the parent sandbox, approval policy and external tools first.
4. Order findings by severity. Give the location, impact and minimal remedy. Distinguish reproduced failures (command, exit code, sanitized output), material risks supported by code but unconfirmed at runtime (path and missing test), and unknowns (missing evidence).

Report unrun checks separately. Fix only within the requested scope and recheck after the final edit.
