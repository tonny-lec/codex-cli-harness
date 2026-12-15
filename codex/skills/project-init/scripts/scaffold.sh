#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd -P)"
TEMPLATE_DIR="${CODEX_HARNESS_TEMPLATE_DIR:-$REPO_ROOT/templates/project-codex}"

NESTED=0
PROFILE="standard"
POSITIONAL=()

while [ $# -gt 0 ]; do
  case "$1" in
    --nested) NESTED=1 ;;
    --profile)
      shift
      [ $# -gt 0 ] || { echo "Error: --profile requires standard|legacy" >&2; exit 2; }
      PROFILE="$1"
      ;;
    --profile=*) PROFILE="${1#*=}" ;;
    -h|--help)
      echo "Usage: $0 [--nested] [--profile standard|legacy] <target-or-harness-dir> [dev-repo-dir]"
      echo "From an outer workspace: $0 --nested . ./project"
      echo "Keep docs, instructions and verification in the outer directory. The checkout is left untouched."
      exit 0
      ;;
    -*) echo "Unknown option: $1" >&2; exit 2 ;;
    *) POSITIONAL+=("$1") ;;
  esac
  shift
done

if [ "$PROFILE" != "standard" ] && [ "$PROFILE" != "legacy" ]; then
  echo "Error: invalid profile '$PROFILE' (expected standard or legacy)" >&2
  exit 2
fi

if [ "$PROFILE" = legacy ]; then
  NESTED=1
  script=verify.sh
  harness_dir=harness-tests
else
  script=.codex/verify.sh
  harness_dir=.codex
fi

if [ "${#POSITIONAL[@]}" -gt 2 ] || { [ "$NESTED" -eq 0 ] && [ "${#POSITIONAL[@]}" -gt 1 ]; }; then
  echo "Error: pass one target or use --nested with a harness root and development repository." >&2
  exit 2
fi

if [ ! -d "$TEMPLATE_DIR" ]; then
  echo "Error: template directory not found at $TEMPLATE_DIR" >&2
  exit 1
fi

copy_if_missing() {
  local src="$1"
  local dst="$2"
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    echo "[skip] $dst already exists"
  else
    mkdir -p "$(dirname "$dst")"
    if [ "$PROFILE" = "legacy" ] && [ "$src" = "$TEMPLATE_DIR/AGENTS.md" ]; then
      sed 's|[.]/[.]codex/verify[.]sh|./verify.sh|g' "$src" > "$dst"
    else
      cp "$src" "$dst"
    fi
    if [ "$dst" = "$TARGET_ABS/AGENTS.md" ] && [ "$NESTED" -eq 1 ]; then
      cat >> "$dst" <<'GUIDE'

## Workspace layout

- Start Codex here. Read `project_rel` in `.codex-harness-profile` as a path relative to this directory. Run product Git commands in that checkout.
- Keep AI tools, instructions, verification scripts and context documents here. Consult relevant files under `docs/` when present. Do not copy them into the product checkout or automatically share them with a worker.
- Run verification here. Configure the script to target the selected checkout explicitly.
GUIDE
      if [ "$PROFILE" = legacy ]; then
        echo '- Put additional tests in `harness-tests/` here. Keep new README files outside the product checkout.' >> "$dst"
      fi
    fi
    if [ "${dst##*/}" = "verify.sh" ]; then chmod +x "$dst"; fi
    echo "[create] $dst"
  fi
}

TARGET_DIR="${POSITIONAL[0]:-.}"
mkdir -p "$TARGET_DIR"
TARGET_ABS="$(cd "$TARGET_DIR" && pwd -P)"

if [ -L "$TARGET_ABS/$harness_dir" ] || { [ -e "$TARGET_ABS/$harness_dir" ] && [ ! -d "$TARGET_ABS/$harness_dir" ]; }; then
  echo "Error: expected a real directory at $harness_dir." >&2
  exit 2
fi
if [ "$NESTED" -eq 0 ]; then
  for dir in .codex/skills .codex/skills/verify-app; do
    if [ -L "$TARGET_ABS/$dir" ]; then
      echo "Error: refusing to scaffold through a symlink at $dir." >&2
      exit 2
    fi
  done
fi
if [ -L "$TARGET_ABS/$script" ]; then
  echo "Error: verification script is a symlink. Inspect $script." >&2
  exit 2
fi
MARKER="$TARGET_ABS/.codex-harness-profile"
if [ "$NESTED" -eq 1 ]; then
  DEV_DIR="${POSITIONAL[1]:-}"
  if [ -z "$DEV_DIR" ]; then
    for child in "$TARGET_ABS"/*/; do
      [ -d "$child" ] || continue
      c="${child%/}"
      if [ -e "$c/.git" ]; then
        if [ -n "$DEV_DIR" ]; then
          echo "Error: multiple nested .git repos in $TARGET_ABS; pass <dev-repo-dir> explicitly." >&2
          exit 2
        fi
        DEV_DIR="$c"
      fi
    done
  fi
  if [ -z "$DEV_DIR" ] || [ ! -e "$DEV_DIR/.git" ]; then
    echo "Error: nested mode requires a valid <dev-repo-dir>." >&2
    exit 2
  fi
  DEV_ABS="$(cd "$DEV_DIR" && pwd -P)"
  if [ "$(git -C "$DEV_ABS" rev-parse --show-toplevel 2>/dev/null)" != "$DEV_ABS" ]; then
    echo "Error: expected a Git checkout root." >&2
    exit 2
  fi
  if [ "$TARGET_ABS" = "$DEV_ABS" ] || [[ "$TARGET_ABS" == "$DEV_ABS/"* ]]; then
    echo "Error: harness root '$TARGET_ABS' must be outside dev repo '$DEV_ABS'." >&2
    exit 2
  fi
  if [[ "$DEV_ABS" -ef "$TARGET_ABS/$harness_dir" ]]; then
    echo "Error: $harness_dir is reserved for the outer harness. Choose another layout." >&2
    exit 2
  fi

  REL_DEV="${DEV_ABS#"$TARGET_ABS"/}"
  if [ "$REL_DEV" = "$DEV_ABS" ]; then
    REL_DEV="$(python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1],sys.argv[2]))' "$DEV_ABS" "$TARGET_ABS")"
  fi

  if [[ "$REL_DEV" == *$'\n'* || "$REL_DEV" == *$'\r'* || "$REL_DEV" == [[:space:]]* || "$REL_DEV" == *[[:space:]] ]]; then
    echo "Error: dev path cannot be represented in the profile." >&2
    exit 2
  fi
  EXPECTED="$(printf 'profile=%s\nproject_rel=%s' "$PROFILE" "$REL_DEV")"
  if [ -e "$MARKER" ] || [ -L "$MARKER" ]; then
    if [ -L "$MARKER" ] || [ ! -f "$MARKER" ] || [ "$(cat "$MARKER")" != "$EXPECTED" ]; then
      echo "Error: existing profile differs from requested layout. Inspect $MARKER." >&2
      exit 2
    fi
  else
    printf '%s\n' "$EXPECTED" > "$MARKER"
  fi

  if [ "$PROFILE" = "legacy" ]; then
    mkdir -p "$TARGET_ABS/harness-tests"
  fi
  echo "Launch Codex from $TARGET_ABS. Run checks against $REL_DEV."
else
  if [ -e "$MARKER" ] || [ -L "$MARKER" ]; then
    echo "Error: existing profile requires explicit nested layout. Inspect $MARKER." >&2
    exit 2
  fi
  copy_if_missing "$TEMPLATE_DIR/.codex/config.toml" "$TARGET_ABS/.codex/config.toml"
  copy_if_missing "$TEMPLATE_DIR/.codex/skills/verify-app/SKILL.md" "$TARGET_ABS/.codex/skills/verify-app/SKILL.md"
fi

copy_if_missing "$TEMPLATE_DIR/AGENTS.md" "$TARGET_ABS/AGENTS.md"
copy_if_missing "$TEMPLATE_DIR/.codex/verify.sh" "$TARGET_ABS/$script"
echo "Check ./$script --fast and ./$script --full with a failing and a passing example."
