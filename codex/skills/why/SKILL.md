---
name: why
description: >
  Answer "why is this built this way?" strictly from primary git history, blame, commit messages, PR notes, and ADRs—never guessing intent from current source code alone.
  Use when investigating historical design decisions, threshold choices, or legacy constraints.
  Do NOT use for tracing current runtime behavior or modifying code.
---

# Why

Answer design, specification, and threshold questions from the historical record, not by guessing from current code.

## Workflow
1. Run `git log -S <symbol>`, `git log -L <start>,<end>:<file>`, or `git blame` on target lines and inspect any ADRs or design docs in the repository.
2. Quote the relevant commit SHA, author note, or ADR excerpt that explains why the choice was made.
3. Explicitly separate cited primary records from any inference, and state clearly what the historical record does not answer.
