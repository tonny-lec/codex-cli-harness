#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
RULES_DIR="${1:-$REPO_ROOT/codex/rules}"

R_GIT="$RULES_DIR/10-git-policy.rules"
R_DANGER="$RULES_DIR/20-dangerous-ops.rules"

for f in "$R_GIT" "$R_DANGER"; do
  if [ ! -f "$f" ]; then
    echo "FAIL: missing rules file $f" >&2
    exit 1
  fi
done

RULE_ARGS=()
for rule in "$RULES_DIR"/*.rules; do
  RULE_ARGS+=(-r "$rule")
done

PASS=0
FAIL=0

assert_decision() {
  local expected="$1"
  local label="$2"
  shift 2

  local out
  out="$(codex execpolicy check "${RULE_ARGS[@]}" -- "$@")"

  local actual
  actual="$(printf '%s' "$out" | jq -r '.decision // "none"')"

  if [ "$actual" = "$expected" ]; then
    echo "PASS [$label]: expected=$expected actual=$actual cmd=($*)"
    PASS=$((PASS + 1))
  else
    echo "FAIL [$label]: expected=$expected actual=$actual cmd=($*)" >&2
    echo "  raw: $out" >&2
    FAIL=$((FAIL + 1))
  fi
}

# No rule grants unsandboxed access just because a prefix looks read-only.
assert_decision "none" "git status" git status -sb
assert_decision "none" "git diff" git diff --stat
assert_decision "none" "git log" git log -n 10 --oneline
assert_decision "none" "git show" git show HEAD
assert_decision "none" "git branch" git branch -a
assert_decision "none" "git rev-parse" git rev-parse --abbrev-ref HEAD
assert_decision "none"  "git -C not_match" git -C /tmp status

assert_decision "none" "rg" rg -n TODO src/
assert_decision "none" "fd" fd -e rs
assert_decision "none" "jq" jq . package.json
assert_decision "none" "ast-grep" ast-grep --pattern foo

assert_decision "none" "gh pr view" gh pr view 42
assert_decision "none" "gh issue list" gh issue list --limit 20
assert_decision "none" "gh pr checks" gh pr checks 42
assert_decision "none"  "gh pr --repo not_match" gh pr --repo org/repo view 42

# Arguments are sent only to execpolicy for classification.
assert_decision "none" "branch creation" git branch example
assert_decision "none" "branch deletion" git branch -D example
assert_decision "none" "git output file" git diff --output=example
assert_decision "none" "rg with preprocessor" rg --pre=example TODO
assert_decision "none" "fd with command" fd --exec example
assert_decision "none" "ast-grep rewrite" ast-grep --pattern foo --rewrite bar --update-all
assert_decision "none" "jq input file" jq --rawfile data example .
assert_decision "none" "gh web action" gh pr view --web

# --- 10-git-policy.rules ---
assert_decision "prompt" "git push" git push origin feat/x
assert_decision "prompt" "git push bare" git push
assert_decision "forbidden" "git push --force" git push --force origin main
assert_decision "forbidden" "git push -f" git push -f
assert_decision "forbidden" "git push --force-with-lease" git push --force-with-lease origin feat/x
assert_decision "forbidden" "git reset --hard" git reset --hard HEAD~1
assert_decision "none" "git reset --soft not_match" git reset --soft HEAD~1
assert_decision "prompt" "gh pr create" gh pr create --fill
assert_decision "prompt" "gh pr merge" gh pr merge 42
assert_decision "prompt" "gh issue close" gh issue close 7
assert_decision "prompt" "gh issue edit" gh issue edit 7

# --- 20-dangerous-ops.rules ---
assert_decision "forbidden" "rm -rf" rm -rf /tmp/build
assert_decision "forbidden" "rm -fr" rm -fr /tmp/build
assert_decision "none" "rm single file not_match" rm target_file.tmp
assert_decision "prompt" "curl" curl -s https://example.com
assert_decision "prompt" "wget" wget https://example.com
assert_decision "forbidden" "sudo" sudo rm /etc/hosts
assert_decision "none" "echo sudo not_match" echo sudo

echo ""
echo "Summary: PASS=$PASS FAIL=$FAIL"
if [ "$FAIL" -ne 0 ]; then
  exit 1
fi
