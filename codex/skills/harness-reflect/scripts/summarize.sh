#!/usr/bin/env bash
set -euo pipefail

DAYS="${1:-30}"
ROOT="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd -P)"
if [[ "${2:-}" == --sol && $# == 2 ]]; then
  exec python3 -I "$ROOT/codex/skills/sol/scripts/bridge.py" reflect --days "$DAYS"
fi
if [[ $# -gt 1 ]]; then
  echo 'usage: summarize.sh [DAYS [--sol]]' >&2
  exit 2
fi
if [ -f "$ROOT/.codex-plugin/plugin.json" ]; then
  exec "$ROOT/bin/harness" telemetry summary --days "$DAYS"
fi
BIN="${CODEX_HARNESS_BIN:-$HOME/.local/bin/codex-harness}"

if [ -x "$BIN" ]; then
  exec "$BIN" telemetry summary --days "$DAYS"
fi

if command -v codex-harness >/dev/null 2>&1; then
  exec codex-harness telemetry summary --days "$DAYS"
fi

echo "Error: codex-harness binary not found at $BIN" >&2
exit 1
