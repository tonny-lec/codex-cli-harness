#!/usr/bin/env bash
set -euo pipefail

DAYS="${1:-30}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd -P)"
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
