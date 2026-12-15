---
name: project-init
description: >
  Set up a new project verification script in a repository or in an outer harness.
  Leave existing contracts alone unless the user requests inspection or migration.
---

# Project verification

1. Identify the harness root and the product checkout first. For a product-only checkout use the outer layout. The checkout must be a Git root. The outer directory can have its own Git repository. Respect an existing `.codex-harness-profile`. Check the named checkout explicitly if there are multiple repositories. Run `suggest` from the configured harness root or, before setup, from the development checkout. Use the plugin's `../../../bin/harness` relative to this SKILL.md, or `codex-harness suggest` in a full installation. Check the candidates against CI and manifests. Explain the fast and full choices in the user's language. For suggestions only, stop before writing or running project code.
2. Keep hooks in the plugin or the existing global configuration. Run the appropriate command from this skill directory with absolute target paths. Preserve existing files and resolve conflicting profiles explicitly.
   - In-repo: `scripts/scaffold.sh <repo>`
   - Outer harness: `scripts/scaffold.sh --nested <outer> <dev-repo>`
   - Outer harness with additional tests kept outside the product: `scripts/scaffold.sh --nested --profile legacy <outer> <dev-repo>`
3. For nested projects, launch Codex from the outer directory. Keep tools, instructions, configuration and context such as `docs/` there. Preserve existing documents and Git settings. Run product Git commands in the checkout. In legacy mode put new tests in outer `harness-tests/` and keep new README files outside the dev repo too.
4. Replace both placeholders in a new `./.codex/verify.sh` (legacy `./verify.sh`) with real commands. Preserve existing verification scripts unless migration was requested. Run against the intended repo, changing directory first for nested projects. Propagate failures. If no meaningful checks exist, leave exit 78 with `CODEX_VERIFY_UNCONFIGURED` and explain what is missing.
5. Exercise `--fast` and `--full` from the launch directory on an isolated known failure and a passing control. Confirm the intended failure reason, then success. Report the target, commands and observed results. An empty suite or a placeholder is no proof.
