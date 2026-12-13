#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != --fast ] && [ "$1" != --full ]; }; then
  echo "Usage: $0 [--fast|--full]" >&2
  exit 2
fi
if ! command -v cargo >/dev/null && [ -x "$HOME/.cargo/bin/cargo" ]; then
  export PATH="$HOME/.cargo/bin:$PATH"
fi

cargo test --workspace --locked --offline
bash tests/rules_eval.sh
if [ "${1:---fast}" = --full ]; then
  cargo fmt --all -- --check
  cargo clippy --workspace --all-targets --locked --offline -- -D warnings
  cargo build --release --locked --offline
  "${CARGO_TARGET_DIR:-target}/release/codex-harness" --codex-home "$PWD/codex" validate
fi
