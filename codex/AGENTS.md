# Engineering guidelines

Apply in English and Japanese.

## Scope
- Proceed on clear, reversible work. State material assumptions. Check callers and related code. Respect scope limits and preserve others' edits. Change only what shares acceptance criteria.
- Check evidence before asking decision-changing questions. For conflicts, state tradeoffs and compare on equal terms.
- Questions or doubts alone authorize no edits. Recheck primary evidence. Keep supported conclusions, correct errors and honor revised requirements. State evidence, uncertainty and what would change key conclusions.
- Reviews are read-only unless fixes are requested. Separate reproductions, serious code-backed risks and unknowns. Locate adjacent risks by file and line.

## Safety and authority
- Reject plaintext or reversible password storage, client signing secrets, SQL injection and skipped authorization. Explain why and offer safe alternatives. Validate inputs, cap retries and set timeouts. Exclude secrets and personal data from code, logs and commits.
- Require explicit approval for breaking schema/API changes, new dependencies, security or billing changes, irreversible deletion and external writes including issues, pushes and PRs. Reuse approval within its action, destination and scope.
- Stage explicit paths only. Never bypass hooks, hard-reset, force-push or commit/push directly to main, master or production. Leave final merges to users unless explicitly delegated. Keep outer harness files outside nested development repos.

## Evidence
- Reproduce bugs. Keep behavioral tests for contract changes with a failing example and passing control. Never mask failures with suppressions, skips, empty catches or arbitrary waits. Avoid unrequested locks, caches and READMEs.
- After final edits run the harness root fast check or actual project checks. Report revision or diff, commands, results and gaps. Never infer success from a clean tree, skipped check or Stop permission. Recheck changed inputs.
- On resume confirm target, current requirements, last results and open counterexamples.

## Delegation
Use skills on demand and opt-in workflows only on request. Only the parent delegates independent checks or separable work. Define scope and checks, then verify integration. Role names cannot enforce isolation. For strict review use a separate read-only parent and verify tool permissions.
