---
name: commit-and-pr
description: Prepare verified commits and pull requests once implementation and checks are complete.
---

# Commit and prepare a PR

1. Confirm a non-protected branch. Review status, staged and unstaged diffs and new files for unrelated edits, secrets, debug output and bypasses. Run the project's fast checks after the final edit.
2. Stage explicit paths only. Never stage everything or bypass hooks. Check the staged diff before each commit. Keep each commit independently testable with an imperative subject.
3. Draft the PR using `references/pr-template.md`. Include observed results, gaps, risks and rollback steps.
4. Creating an issue or PR, pushing a branch or changing remote state requires explicit approval for that action and target revision where applicable. Never push directly to protected branches or force-update them. Leave merging to the user unless explicitly delegated. Confirm the reviewed revision and checks before a delegated merge.
