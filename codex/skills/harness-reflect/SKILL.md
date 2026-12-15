---
name: harness-reflect
description: Audit harness telemetry, repeated hook failures and unnecessary instructions. Skip normal product development.
---

# Review the harness

1. Run this skill's `scripts/summarize.sh 30` for installation-wide hooks. Adjust days as requested. For role breakdowns use `telemetry summary --days 30 --json` with the bundled `../../../bin/harness` or the full installation’s `codex-harness`. Never start a model or send raw records for analysis.
2. State UTC range, scope, sample sizes, missing data and duplicates. Separate permissions, blocks and actual checks by role. A permission request alone says nothing about necessity. Distinguish a Stop decision from a completed check.
3. Report observed bottlenecks, repeated failures and missed checks. Label hypotheses and unknowns. For each proposed change give evidence, expected effect, risks and a regression test with a passing control. Start with the smallest change. Check instruction bytes against the 4096-byte global and 50-line project budgets.
4. Default to a read-only report. Obtain explicit approval before editing instructions, policy, rules, hooks or skills. Leave the plugin cache intact. For an authorized change run the repository checks, validate and diagnose a full installation, or test packaged behavior and `/hooks` for a plugin.
