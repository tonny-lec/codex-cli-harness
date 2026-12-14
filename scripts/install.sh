#!/usr/bin/env bash
set -euo pipefail
umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CODEX_SRC="$REPO_ROOT/codex"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
BIN_DEST="$BIN_DIR/codex-harness"

SKIP_BUILD=0
for arg in "$@"; do
  case "$arg" in
    --skip-build)
      SKIP_BUILD=1
      ;;
    -h|--help)
      echo "Usage: $0 [--skip-build]"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

resolve_cargo() {
  if command -v cargo >/dev/null 2>&1; then
    command -v cargo
    return 0
  fi
  if [ -x "$HOME/.cargo/bin/cargo" ]; then
    echo "$HOME/.cargo/bin/cargo"
    return 0
  fi
  echo "error: cargo not found in PATH or \$HOME/.cargo/bin/cargo" >&2
  return 1
}

for dir in "$CODEX_HOME" "$BIN_DIR"; do
  if [[ "$dir" != /* ]]; then
    echo "error: CODEX_HOME and BIN_DIR must be absolute" >&2
    exit 1
  fi
done
for dir in "$CODEX_HOME/state" "$CODEX_HOME/telemetry"; do
  if [ -L "$dir" ] || { [ -e "$dir" ] && { [ ! -d "$dir" ] || [ ! -w "$dir" ] || [ ! -x "$dir" ]; }; }; then
    echo "error: check the private state and telemetry directories" >&2
    exit 1
  fi
done
if [ "$BIN_DIR" != "$HOME/.local/bin" ]; then
  # Only an inert literal can be put between the JSON-escaped double quotes.
  case "$BIN_DEST" in
    *[\"\$\`\\\&]*|*[[:cntrl:]]*) echo "error: unsupported character in custom BIN_DIR" >&2; exit 1 ;;
  esac
fi

if [ "$SKIP_BUILD" -eq 0 ]; then
  CARGO_BIN="$(resolve_cargo)"
  echo "[install] Building release binary..."
  "$CARGO_BIN" build --release --locked --manifest-path "$REPO_ROOT/Cargo.toml"
  BUILT_BIN="${CARGO_TARGET_DIR:-$REPO_ROOT/target}/release/codex-harness"
  if [ ! -x "$BUILT_BIN" ]; then
    echo "error: built binary missing at $BUILT_BIN" >&2
    exit 1
  fi
  mkdir -p "$BIN_DIR"
  staged="$(mktemp "$BIN_DIR/.harness.XXXXXXXX")"
  trap 'unlink "$staged"' EXIT
  install -m 0755 "$BUILT_BIN" "$staged"
  mv -f "$staged" "$BIN_DEST"
  trap - EXIT
  echo "[install] Installed binary: $BIN_DEST"
fi

if [ ! -f "$BIN_DEST" ] || [ ! -x "$BIN_DEST" ]; then
  echo "error: install an executable codex-harness in BIN_DIR before using --skip-build" >&2
  exit 1
fi
HARNESS_BIN="$BIN_DEST"
mkdir -p "$CODEX_HOME"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="$CODEX_HOME/backup-pre-harness-$TIMESTAMP"
BACKUP_CREATED=0

ensure_backup_dir() {
  if [ "$BACKUP_CREATED" -eq 0 ]; then
    BACKUP_DIR="$(mktemp -d "$BACKUP_DIR.XXXXXXXX")"
    BACKUP_CREATED=1
  fi
}

# Strictly preserve Codex runtime/auth/package/system files; only manage declarative user harness links.
link_item() {
  local src="$1"
  local dest="$2"
  local rel_backup="$3"

  if [ ! -e "$src" ]; then
    echo "[install] Skipping missing source: $src"
    return 0
  fi

  if [ -L "$dest" ]; then
    local current_target
    current_target="$(readlink "$dest")"
    if [ "$current_target" = "$src" ]; then
      echo "[install] Already linked: $dest -> $src"
      return 0
    fi
  fi

  if [ -e "$dest" ] || [ -L "$dest" ]; then
    ensure_backup_dir
    mkdir -p "$(dirname "$BACKUP_DIR/$rel_backup")"
    mv "$dest" "$BACKUP_DIR/$rel_backup"
    echo "[install] Backed up existing $dest -> $BACKUP_DIR/$rel_backup"
  fi

  mkdir -p "$(dirname "$dest")"
  ln -s "$src" "$dest"
  echo "[install] Linked: $dest -> $src"
}

# Top-level files and directories (config.toml is merged via sync-config below, never symlinked)
for item in AGENTS.md harness-policy.toml rules agents; do
  if [ -e "$CODEX_SRC/$item" ]; then
    link_item "$CODEX_SRC/$item" "$CODEX_HOME/$item" "$item"
  fi
done

# Keep the default hooks linked. A custom BIN_DIR gets a local file derived from the same template.
if [ "$BIN_DIR" = "$HOME/.local/bin" ]; then
  link_item "$CODEX_SRC/hooks.json" "$CODEX_HOME/hooks.json" hooks.json
else
  hooks="$CODEX_HOME/hooks.json"
  staged="$(mktemp "$CODEX_HOME/.hooks.XXXXXXXX")"
  trap 'unlink "$staged"' EXIT
  while IFS= read -r line; do
    printf '%s\n' "${line/\$HOME\/.local\/bin\/codex-harness/$BIN_DEST}"
  done < "$CODEX_SRC/hooks.json" > "$staged"
  if [ -f "$hooks" ] && [ ! -L "$hooks" ] && cmp -s "$staged" "$hooks"; then
    unlink "$staged"
  else
    if [ -e "$hooks" ] || [ -L "$hooks" ]; then
      ensure_backup_dir
      mv "$hooks" "$BACKUP_DIR/hooks.json"
    fi
    mv "$staged" "$hooks"
  fi
  trap - EXIT
fi

resolve_link_abs() {
  local link_path="$1"
  local raw_target="$2"
  local target_dir
  if [[ "$raw_target" == /* ]]; then
    target_dir="$(dirname "$raw_target")"
  else
    target_dir="$(cd "$(dirname "$link_path")" && pwd -P)/$(dirname "$raw_target")"
  fi
  if [ -d "$target_dir" ]; then
    printf '%s/%s\n' "$(cd "$target_dir" && pwd -P)" "$(basename "$raw_target")"
  else
    printf '%s\n' "$raw_target"
  fi
}

CODEX_SRC_ABS="$(cd "$CODEX_SRC" && pwd -P)"
if [ -L "$CODEX_HOME/config.toml" ]; then
  if [ -e "$CODEX_HOME/config.toml" ]; then
    ensure_backup_dir
    cp -L "$CODEX_HOME/config.toml" "$BACKUP_DIR/config.toml"
    echo "[install] Backed up symlinked config.toml -> $BACKUP_DIR/config.toml"
  else
    link_target="$(readlink "$CODEX_HOME/config.toml")"
    resolved_target="$(resolve_link_abs "$CODEX_HOME/config.toml" "$link_target")"
    recovered=0
    if [ "$resolved_target" = "$CODEX_SRC_ABS/config.toml" ]; then
      prev_commit="$(git -C "$REPO_ROOT" log -n 1 --diff-filter=AM --format=%H -- codex/config.toml 2>/dev/null || true)"
      if [ -n "$prev_commit" ]; then
        ensure_backup_dir
        printf '%s\n' "$link_target" > "$BACKUP_DIR/config.toml.broken-link.txt"
        if git -C "$REPO_ROOT" show "${prev_commit}:codex/config.toml" > "$BACKUP_DIR/config.toml.recovered-from-git" 2>/dev/null && [ -s "$BACKUP_DIR/config.toml.recovered-from-git" ]; then
          staged="$(mktemp "$CODEX_HOME/.config.XXXXXXXX")"
          trap 'unlink "$staged"' EXIT
          install -m 0600 "$BACKUP_DIR/config.toml.recovered-from-git" "$staged"
          mv -f "$staged" "$CODEX_HOME/config.toml"
          trap - EXIT
          echo "[install] Recovered dangling config.toml from git commit $prev_commit -> $BACKUP_DIR/config.toml.recovered-from-git"
          recovered=1
        else
          rm -f "$BACKUP_DIR/config.toml.recovered-from-git"
        fi
      fi
    fi
    if [ "$recovered" -eq 0 ]; then
      echo "error: $CODEX_HOME/config.toml is a broken symlink (-> $link_target) and could not be recovered automatically." >&2
      echo "       Restore your prior config.toml as a regular file before re-running install.sh, or remove the broken symlink to initialize fresh from config.base.toml." >&2
      exit 1
    fi
  fi
elif [ -f "$CODEX_HOME/config.toml" ]; then
  if ! "$HARNESS_BIN" --codex-home "$CODEX_HOME" sync-config --base "$CODEX_SRC/config.base.toml" --check >/dev/null 2>&1; then
    ensure_backup_dir
    cp -p "$CODEX_HOME/config.toml" "$BACKUP_DIR/config.toml"
    echo "[install] Backed up existing config.toml -> $BACKUP_DIR/config.toml"
  fi
fi
"$HARNESS_BIN" --codex-home "$CODEX_HOME" sync-config --base "$CODEX_SRC/config.base.toml"

# Profile *.config.toml files (Codex CLI 0.172.0+ -p <name> layers $CODEX_HOME/<name>.config.toml)
shopt -s nullglob
for profile_cfg in "$CODEX_SRC"/*.config.toml; do
  base="$(basename "$profile_cfg")"
  link_item "$profile_cfg" "$CODEX_HOME/$base" "$base"
done
shopt -u nullglob

# Skills: keep $CODEX_HOME/skills as a real directory so $CODEX_HOME/skills/.system and other non-harness skills stay untouched
if [ -L "$CODEX_HOME/skills" ]; then
  ensure_backup_dir
  mv "$CODEX_HOME/skills" "$BACKUP_DIR/skills"
  echo "[install] Backed up symlink $CODEX_HOME/skills -> $BACKUP_DIR/skills"
fi
mkdir -p "$CODEX_HOME/skills"

if [ -d "$CODEX_SRC/skills" ]; then
  shopt -s nullglob
  for skill_dir in "$CODEX_SRC/skills"/*; do
    [ -d "$skill_dir" ] || continue
    skill_name="$(basename "$skill_dir")"
    if [ "$skill_name" = ".system" ]; then
      continue
    fi
    link_item "$skill_dir" "$CODEX_HOME/skills/$skill_name" "skills/$skill_name"
  done
  shopt -u nullglob
fi

# Runtime state & telemetry directories (private permissions)
mkdir -p "$CODEX_HOME/state" "$CODEX_HOME/telemetry"
chmod 700 "$CODEX_HOME/state" "$CODEX_HOME/telemetry"

if [ "$BACKUP_CREATED" -eq 1 ]; then
  echo "[install] Backup created at: $BACKUP_DIR"
else
  echo "[install] No pre-existing target configs required backup."
fi
echo "[install] Done. Run '$BIN_DEST validate --strict' and '$BIN_DEST doctor' to verify."
