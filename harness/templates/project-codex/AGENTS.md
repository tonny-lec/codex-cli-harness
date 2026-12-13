# Project verification

Run these commands from the directory containing this guide.

- After the final edit, run `./.codex/verify.sh --fast`.
- Before submitting a PR, run `./.codex/verify.sh --full`.

Exit 78 with `CODEX_VERIFY_UNCONFIGURED` means no checks ran. Configure both modes with real project commands and confirm a known failure and a passing control before claiming setup is complete.
