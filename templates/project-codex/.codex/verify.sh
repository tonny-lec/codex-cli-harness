#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 [--fast|--full]" >&2
  exit 2
}

unconfigured() {
  echo "CODEX_VERIFY_UNCONFIGURED: replace the $1 placeholder in $0 with project checks." >&2
  exit 78
}

[ "$#" -le 1 ] || usage
if [ "$#" -eq 0 ]; then set -- --fast; fi
case "$1" in
  --fast) unconfigured --fast ;;
  --full) unconfigured --full ;;
  *) usage ;;
esac
