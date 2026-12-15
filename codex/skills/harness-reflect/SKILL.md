---
name: harness-reflect
description: Audit harness telemetry, repeated hook failures and unnecessary instructions. Skip normal product development.
---

# Review the harness

1. Run this skill's `scripts/summarize.sh 30` for installation-wide hooks. Only when Sol history is requested, run `scripts/summarize.sh 30 --sol` from the registered harness root using this skill's absolute path. Adjust days as requested. This reads local records. Never enable an integration, start a model or send raw records for analysis.
2. State UTC range, scope, sample sizes, missing data and duplicates. Separate permissions, blocks and actual checks by role. Compare cases, operations, retries within runs and current check snapshots separately. A permission request alone says nothing about necessity. A successful operation need not resolve a case. CLI token figures exclude the parent and cannot establish billing.
3. Report observed bottlenecks, failure and retry patterns, missed checks, context loss and prompt sizes. Label hypotheses and unknowns. For each proposed change give evidence, expected effect, risks and a regression test with a passing control. Start with the smallest change. Check instruction bytes against the 4096-byte global and 50-line project budgets.
4. Default to a read-only report. Obtain explicit approval before editing instructions, policy, rules, hooks or skills. Leave the plugin cache intact. For an authorized change run the repository checks, validate and diagnose a full installation, or test packaged behavior and `/hooks` for a plugin.
