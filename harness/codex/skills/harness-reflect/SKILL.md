---
name: harness-reflect
description: Audit harness telemetry, repeated hook failures and unnecessary instructions. Skip normal product development.
---

# Review the harness

1. Run this skill's `scripts/summarize.sh 30` for the current installation. The plugin has its own records. For JSON use the bundled `../../../bin/harness` or, for a full installation, `codex-harness` followed by `telemetry summary --days 30 --json`. Separate tool blocks, warnings and permission requests. Distinguish Stop decisions from actual verification outcomes. Missing evidence cannot establish success or failure.
2. Measure instruction sizes. Remove repetition and keep judgment calls concise. Respect the 4096-byte global AGENTS.md budget and 50-line project guide limit.
3. Test one proposed change at a time against a known failure and a good control. Preserve safety boundaries. Replace prose with a rule or hook only after proving it detects the failure.
4. Present the diff and evidence for explicit approval before applying. Leave the plugin cache intact. In a source checkout, run `cargo test --workspace` and `bash tests/rules_eval.sh`. For a full installation, also run `codex-harness validate --strict` and `codex-harness doctor`. For a plugin, check `/hooks` and test the packaged behavior.
