---
name: project-init
description: >
  Set up a new project verification script in a repository or in an outer harness.
  Leave existing contracts alone unless the user requests inspection or migration.
---

# Project verification

1. Find the real build, lint and test commands in the project's CI and tool manifests. Keep hooks global.
2. Run the appropriate command from this skill directory. Existing files are preserved. Resolve conflicting profiles explicitly.
   - In-repo: `scripts/scaffold.sh <repo>`
   - Outer harness: `scripts/scaffold.sh --nested <outer> <dev-repo>`
   - Legacy: `scripts/scaffold.sh --nested --profile legacy <outer> <dev-repo>`
3. For nested projects, launch Codex from the outer directory. Keep instructions and configuration there. In legacy mode put new tests in outer `harness-tests/` and keep new README files outside the dev repo too.
4. Replace both placeholders in `./.codex/verify.sh` (legacy `./verify.sh`) with real commands. Run against the intended repo, changing directory first for nested projects. Propagate failures. Exit 78 with `CODEX_VERIFY_UNCONFIGURED` means verification is unavailable.
5. Exercise `--fast` and `--full` from the launch directory on an isolated known failure and a passing control. Confirm the intended failure reason, then success. Report the target, commands and observed results. An empty suite or a placeholder is no proof.
