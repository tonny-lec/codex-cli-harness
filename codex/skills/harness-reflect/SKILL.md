---
name: harness-reflect
description: Audit harness telemetry, repeated hook failures and unnecessary instructions. Skip normal product development.
---

# Review the harness

1. Run `codex-harness telemetry summary --days 30 --json`. Separate tool blocks, warnings and permission requests. Distinguish Stop decisions from actual verification outcomes. Missing evidence cannot establish success or failure.
2. Measure instruction sizes. Remove repetition and keep judgment calls concise. Respect the 4096-byte global AGENTS.md budget and 50-line project guide limit.
3. Test one proposed change at a time against a known failure and a good control. Preserve safety boundaries. Replace prose with a rule or hook only after proving it detects the failure.
4. Present the diff and evidence for explicit approval before applying. Verify the resulting configuration and binary with `codex-harness validate --strict`, `cargo test --workspace`, `bash tests/rules_eval.sh` and `codex-harness doctor`.
