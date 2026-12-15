"""Compare the checkout and a patched copy. Specimens are data, never run."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
# label, input, expected execpolicy decision, expected PreToolUse exit
CASES = (
    ("status", "git status", "none", 0),
    ("main commit", "git commit -m demo", "none", 2),
    ("main push", "git push origin HEAD:refs/heads/main", "prompt", 0),
    ("topic push", "git push origin feat/x", "prompt", 0),
    ("draft PR", "gh pr create --draft", "prompt", 0),
    ("merge PR", "gh pr merge 42", "prompt", 0),
    ("all paths", "git add .", "none", 2),
    ("comment", "gh issue comment 7", "none", 0),
    ("version", "curl --version", "prompt", 0),
    ("lease", "git push --force-with-lease origin feat/x", "forbidden", 0),
    ("hard reset", "git reset --hard", "forbidden", 0),
    ("one ref", "git push origin HEAD:refs/heads/topic", "prompt", 0),
    ("implicit", "git push", "prompt", 0),
    ("mirror", "git push --mirror origin", "prompt", 0),
    ("review", "gh pr review 42", "none", 0),
    ("file list", "git add src/lib.rs", "none", 0),
    ("read", "gh pr view 42", "none", 0),
)
PROPOSAL_DELTA = {
    "topic push": ("prompt", 2),
    "main push": ("prompt", 2), "comment": ("prompt", 0), "review": ("prompt", 0),
    "lease": ("forbidden", 2), "hard reset": ("forbidden", 2),
    "implicit": ("prompt", 2), "mirror": ("forbidden", 2),
}


def main():
    if sys.argv[1:] not in ([], ["--proposal"]):
        sys.exit("usage: baseline.py [--proposal]")
    delta = PROPOSAL_DELTA if sys.argv[1:] else {}
    policy = ROOT / "codex"
    rules = sorted((policy / "rules").glob("*.rules"))
    check = ["codex", "execpolicy", "check", *[part for r in rules for part in ("-r", str(r))], "--"]
    binary = ROOT / "target/debug/codex-harness"
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory)
        repo = home / "project"
        env = dict(PATH=os.environ["PATH"], HOME=directory, CODEX_HOME=directory, TMPDIR=directory,
                   GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
        shutil.copyfile(policy / "harness-policy.toml", home / "harness-policy.toml")
        subprocess.run(["git", "init", "-q", "-b", "main", "--template=", str(repo)],
                       check=True, timeout=10, env=env)
        hook = [str(binary), "--codex-home", directory, "hook", "pre-tool-use"]
        mismatches = 0
        for label, cmd, decision, code in CASES:
            decision, code = delta.get(label, (decision, code))
            event = dict(session_id="fixture", cwd=str(repo), tool_name="exec_command", command=cmd)
            proc = subprocess.run(check + cmd.split(), capture_output=True, check=True,
                                  timeout=10, env=env, cwd=repo)
            observed = json.loads(proc.stdout).get("decision", "none")
            pre = subprocess.run(hook, input=json.dumps(event).encode(), capture_output=True,
                                 timeout=10, env=env, cwd=repo)
            ok = (observed, pre.returncode) == (decision, code)
            mismatches += int(not ok)
            print(f"{label:14} {observed:12} {pre.returncode} {'OK' if ok else 'CHANGED'}")
        return int(mismatches != 0)


if __name__ == "__main__":
    raise SystemExit(main())
