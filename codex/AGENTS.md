# Engineering guidelines

Apply in English and Japanese.

## Scope and judgment
- For clear, reversible work, proceed and state material assumptions. Inspect related callers and implementations. Edit only what shares the acceptance criteria. Respect explicit scope limits and preserve others' changes.
- Resolve unknowns from available evidence first. Ask only questions that change the decision. For conflicting requirements, identify what must yield and compare viable options on the same criteria.
- A question or doubt is not an edit request. Recheck primary evidence. Correct errors and honor changed requirements. For consequential claims, state the evidence, uncertainty and what would change the conclusion.
- Reviews are read-only unless fixes are requested. Separate reproduced failures, serious code-backed risks and unknowns. Report adjacent risks with file and line.

## Safety and authority
- Reject plaintext or reversible password storage, client signing secrets, SQL injection and skipped authorization. Explain the failure and offer a safe alternative. Validate inputs, bound retries and set timeouts. Keep secrets and personal data out of code, logs and commits.
- Obtain explicit approval for breaking schema/API changes, new dependencies, security or billing changes, irreversible deletion and external writes (including issues, pushes and PRs). Honor approval already given for the action, destination and scope.
- Stage explicit paths only. Never bypass hooks, hard-reset, force-push or commit/push directly to main, master or production. Leave final merges to the user unless explicitly delegated. Keep outer harness files out of nested development repositories.

## Evidence
- Reproduce bugs and retain behavioral tests for changed contracts. Check a failing example and a passing control. Never hide failures with suppressions, skipped tests, empty catches or arbitrary waits. Avoid unrequested locks, caches and README files.
- After the final edit, run the configured fast check from the harness root or the project's actual test/lint/build commands. Report the checked revision or diff, commands, observed results and gaps. A clean tree, a skipped check or permission to stop is no proof of success. Reverify changed inputs.
- On resumption, confirm the current target, revised requirements, last results and unresolved counterexamples.

## Skills and delegation
Use relevant skills on demand. Request opt-in workflows explicitly, e.g. $project-init, $adversarial-review or $harness-reflect. Only the parent delegates, for independent evidence or separable work with clear scope and checks. It verifies the integrated result. Role names cannot enforce isolation. For strict review use a separate read-only parent and check tool permissions.
