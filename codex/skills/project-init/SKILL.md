---
name: project-init
description: >
  Set up a new project verification script in a repository or in an outer harness.
  Leave existing contracts alone unless the user requests inspection or migration.
---

# Project verification

1. In the development checkout, run `suggest` with the absolute path to the plugin's `../../../bin/harness` relative to this SKILL.md, or use `codex-harness suggest` if available in a full installation. Check the candidates against CI, manifests and the scripts they invoke. Explain the fast and full choices to the user in their language. For a request for suggestions only, stop before writing or running project code.
2. Keep hooks in the plugin or the existing global configuration. Run the appropriate command from this skill directory with absolute target paths. Preserve existing files and resolve conflicting profiles explicitly.
   - In-repo: `scripts/scaffold.sh <repo>`
   - Outer harness: `scripts/scaffold.sh --nested <outer> <dev-repo>`
   - Legacy: `scripts/scaffold.sh --nested --profile legacy <outer> <dev-repo>`
3. For nested projects, launch Codex from the outer directory. Keep instructions and configuration there. In legacy mode put new tests in outer `harness-tests/` and keep new README files outside the dev repo too.
4. Replace both placeholders in a new `./.codex/verify.sh` (legacy `./verify.sh`) with real commands. Preserve existing verification scripts unless migration was requested. Run against the intended repo, changing directory first for nested projects. Propagate failures. If no meaningful checks exist, leave exit 78 with `CODEX_VERIFY_UNCONFIGURED` and explain what is missing.
5. Exercise `--fast` and `--full` from the launch directory on an isolated known failure and a passing control. Confirm the intended failure reason, then success. Report the target, commands and observed results. An empty suite or a placeholder is no proof.
