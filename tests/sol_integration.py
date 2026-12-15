#!/usr/bin/env python3
"""Run against a separately obtained Sol v1 CLI. No account, installation or model needed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "codex/skills/sol/scripts/bridge.py"
HARNESS = Path(os.environ.get("CODEX_HARNESS_BIN", ROOT / "target/debug/codex-harness")).resolve()
SOURCE = "def amount(n):\n    return n or 8\n"
FIX = "def amount(n):\n    return 8 if n is None else n\n"
TASK = {
    "goal": "0 を保持する",
    "constraints": ["未指定の既定値を保つ"],
    "include": ["amount.py", "check.py"],
    "edit": ["amount.py"],
    "required": ["amount.py"],
    "checks": [
        {"id": "zero", "argv": ["python3", "-B", "check.py", "zero"],
         "red": "ZERO_BAD", "proof": "ZERO_OK", "match": "line", "covers": ["0 を保持する"]},
        {"id": "control", "argv": ["python3", "-B", "check.py", "normal"],
         "proof": "DEFAULT_OK", "covers": ["未指定の既定値を保つ"]},
        {"id": "type", "argv": ["python3", "-B", "independent.py"], "post": True,
         "holdout": ["independent.py"], "proof": "TYPE_OK"},
    ]
}
# A process boundary, not a Sol double. Real checks, Git, public Sol and parent all run.
CODEX = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
base = Path(__file__).parent
assert os.getenv("SOL_ROLE") == "worker" and os.getenv("SOL_DEPTH") == "1"
assert os.getenv("SOL_PARENT_RUN_ID")
assert "GIT_DIR" not in os.environ and "CLOUD_PASSWORD" not in os.environ
if args[0] == "sandbox":
    assert args[1:4] == ["-P", ":workspace", "--"]
    if (base / "fail-check").exists() and "check.py" in args:
        sys.exit(1)
    os.execvp(args[4], args[4:])
assert args[0] == "exec" and "--ephemeral" in args and "resume" not in args
assert "memories.use_memories=false" in args and "memories.generate_memories=false" in args
mode = args[args.index("-s")+1]
kind = Path(args[args.index("--output-schema")+1]).name.split(".")[0]
assert mode == ("workspace-write" if kind == "response" else "read-only")
prompt = sys.stdin.read()
assert "independent.py" not in prompt and not Path("independent.py").exists()
assert "OUTER_CONTEXT_SENTINEL" not in prompt and not Path("docs/spec.md").exists()
if kind in ("response","review"):
    assert "FALSE_LEAD" not in prompt
if kind == "review":
    assert "BUILDER_CLAIM" not in prompt
with (base / "calls").open("a") as f:
    print(kind, os.getpid(), file=f)
if (base / "waiting").exists():
    if (base / "alive").exists():
        alive = (base / "alive").open("wb", buffering=0)
        alive.write(b"1")
    with open(base / "waiting", "wb", buffering=0) as ready, open(base / "release", "rb", buffering=0) as gate:
        ready.write(b"1")
        while (signal := gate.read(1)) == b"r":
            assert "return n or 8" in Path("amount.py").read_text()
            print("SENSITIVE_TEST", flush=True)
            ready.write(b"r")
        assert signal == b"1"
if (base / "hook").exists():
    import subprocess
    command = (base / "hook").read_text()
    for event, data, rc in [
        ("session-start", {"source": "startup"}, 0),
        ("user-prompt-submit", {"prompt": "sk-" + "Z" * 30}, 2),
        ("pre-tool-use", {"tool_name": "Bash", "tool_input": {"command": "git add -A"}}, 2),
        ("permission-request", {"tool_name": "Bash", "tool_input": {"command": "git status"}}, 0),
        ("post-tool-use", {"tool_name": "Bash", "tool_input": {"command": "git status"}}, 0),
        ("stop", {"stop_hook_active": False}, 0),
        ("session-end", {"reason": "other"}, 0),
    ]:
        request = dict(data, session_id="test-child", cwd=str(Path.cwd()))
        hook = subprocess.run([command, "hook", event], text=True, capture_output=True,
                              input=json.dumps(request), timeout=10)
        assert hook.returncode == rc and "Sol parent" not in hook.stdout
    (base / "hook-complete").touch()
print("model: gpt-6.2-sol\nprovider: openai\nreasoning effort: medium\nsandbox: "+mode, file=sys.stderr)
print("tokens used\n100", file=sys.stderr)
if (base / "fail").exists() or ((base / "one-failure").exists() and Path("alt.py").exists()):
    sys.exit(1)
if kind == "inquiry":
    if (base / "workload").exists():
        import time
        start = time.monotonic_ns()
        n = 7000000
        assert sum(x*x for x in range(n)) == (n-1)*n*(2*n-1)//6
        with (base / "spans").open("a") as out:
            print(start, time.monotonic_ns(), file=out)
    name = "amount.py" if Path("amount.py").exists() else "alt.py"
    body = dict(answer="survey", cards=[
        dict(kind="finding", path=name, quote="return n or 8", text="0 is false"),
        dict(kind="hypothesis", path="", quote="", text="FALSE_LEAD")], edits=[name])
    if "条件を限定して計画する" in prompt:
        body["cards"].append(dict(kind="next", path="", quote="", text="0 と未指定を別々に検証"))
    if (base / "open-question").exists():
        body["cards"].append(dict(kind="open", path="", quote="", text="未確認の例"))
elif kind == "compare":
    body = dict(answer="compare", options=[
        dict(text=action, action=action, benefit="b", cost="c", constraints="d", risk="r", impact="i")
        for action in ("no_change","change")])
elif kind == "response":
    changed = "    return 8 if n is None else n"
    if (base / "wrong").exists():
        changed = "    return 8 if n is None else float(n)"
    if (base / "large").exists():
        changed += "\n# " + "A" * 13500
    if (base / "sensitive").exists():
        changed += "\n# sk-" + "Z" * 30
    Path("amount.py").write_text("def amount(n):\n"+changed+"\n")
    body = dict(state="candidate",summary="BUILDER_CLAIM")
else:
    assert kind == "review"
    body = dict(answer="independent", findings=[], unchecked=[])
    if (base / "doubt").exists():
        body["unchecked"] = ["manual"]
print(json.dumps(body))
'''


def fingerprint(root):
    return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*") if p.is_file()}


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="sol-parent-")
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.repo = base / "日本語 project"
        self.home = base / "user"
        self.tools = base / "tools"
        self.state = base / "state"
        for folder in [self.repo, self.tools, self.home / ".codex"]:
            folder.mkdir(parents=True)
        self.env = dict(PATH=str(self.tools) + os.pathsep + os.environ["PATH"], HOME=str(self.home),
                        CODEX_HOME=str(self.home / ".codex"), SOL_STATE_DIR=str(self.state),
                        CODEX_HARNESS_BIN=str(HARNESS), CLOUD_PASSWORD="synthetic",
                        GIT_DIR=str(base / "other-git-dir"))
        installation = self.home / ".codex"
        if (BRIDGE.parents[4] / ".codex-plugin/plugin.json").is_file():
            installation /= "harness-plugin"
            installation.mkdir()
        self.policy = installation / "harness-policy.toml"
        shutil.copyfile(ROOT / "codex/harness-policy.toml", self.policy)
        self.tool("codex", CODEX)
        for name in ("terminal-notifier", "notify-send"):
            self.tool(name, "#!/bin/sh\nexit 0\n")
        (self.repo / "amount.py").write_text(SOURCE)
        (self.repo / "amount.py").chmod(0o644)
        (self.repo / "check.py").write_text(
            "from amount import amount\nimport sys\n"
            "if sys.argv[1] == 'zero':\n"
            "    if amount(0) != 0: sys.exit('ZERO_BAD')\n"
            "    print('ZERO_OK')\n"
            "else:\n    assert amount(None) == 8\n    print('DEFAULT_OK')\n")
        (self.repo / "independent.py").write_text(
            "from amount import amount\nassert type(amount(0)) is int\nprint('TYPE_OK')\n")
        (self.repo / ".codex").mkdir()
        self.verify = self.repo / ".codex/verify.sh"
        self.verify.write_text('#!/bin/sh\nset -eu\ntest "$1" = --full\npython3 -B check.py zero\n'
                               'python3 -B check.py normal\npython3 -B independent.py\n')
        self.verify.chmod(0o755)
        self.original = fingerprint(self.repo)
        self.rev = None
        self.cid = None

    def tool(self, name, body):
        path = self.tools / name
        path.write_text(body)
        path.chmod(0o755)
        return path

    def call(self, *args, body=None, expect=0, **options):
        raw = subprocess.run([sys.executable, "-I", "-B", str(BRIDGE), *map(str, args)],
                             cwd=options.pop("cwd", self.repo), env=options.pop("env", self.env),
                             input=json.dumps(body) if body is not None else "", text=True,
                             capture_output=True, timeout=60, **options)
        self.assertEqual(raw.returncode, expect, (args[:2], raw.stdout[:700], raw.stderr[:300]))
        doc = json.loads(raw.stdout)
        if doc.get("case_id") == self.cid and doc.get("revision"):
            self.rev = doc["revision"]
        return doc

    def screen(self, *args: str) -> str:
        return subprocess.check_output([sys.executable, "-IB", BRIDGE, *args],
                                       cwd=self.repo, env=self.env, timeout=20, text=True)

    def start(self, *options, binary=None):
        self.call("enable", "--bin", binary or SOL, *options)
        made = self.call("create", "--goal", "値の調査")
        self.cid = made["case_id"]
        self.rev = made["revision"]
        self.change("scope", "--read", "amount.py", "--read", "check.py")
        return self.cid

    def change(self, action, *args, **kwargs):
        return self.call(action, self.cid, "--revision", self.rev, *args, **kwargs)

    @staticmethod
    def consent(preview, **extra):
        return dict(actor="human", digest=preview["approval"]["digest"], reference="fixture-approved") | extra

    def effect(self, action, *args, key=None, expect=0):
        command = [action, self.cid, "--revision", self.rev, "--request-id", key or action, *args]
        approval = self.consent(self.call(*command, expect=3))
        return self.call(*command, "--approval", "-", body=approval, expect=expect)

    def gate(self):
        def fifo(name):
            path = self.tools / name
            os.mkfifo(path)
            fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
            self.addCleanup(os.close, fd)
            return fd
        self.waiting = fifo("waiting")
        self.release = fifo("release")

    def launch(self, command, approval, *, monitor=False):
        p = subprocess.Popen([sys.executable, "-IB", BRIDGE, *map(str, command), "--approval", "-"],
                             cwd=self.repo, env=self.env, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        def cleanup():
            if p.poll() is None:
                p.terminate()
            p.communicate(timeout=10)
        self.addCleanup(cleanup)
        p.stdin.write(json.dumps(approval).encode() + b"\n")
        if not monitor:
            p.stdin.close()
            p.stdin = None
        self.assertTrue(select.select([self.waiting], [], [], 15)[0], p.poll())
        self.assertEqual(os.read(self.waiting, 1), b"1")
        return p

    def plan(self, task=TASK):
        self.change("decide", "--text", task["goal"])
        for constraint in task["constraints"]:
            self.change("note", "--kind", "constraint", "--text", constraint)
        draft = self.call("draft", self.cid)["data"]
        self.assertEqual(draft["task"]["edit"], [])
        self.assertFalse(draft["executable"])
        self.pid = self.change("plan", "--task", "-", body=task)["plan_id"]
        self.assertEqual(self.call("plan", self.cid)["data"]["task"], task)
        return self.pid

    def candidate(self):
        self.start()
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        return self.rid

    def apply_args(self):
        return ["apply", self.cid, "--revision", self.rev, "--plan", self.pid, "--run", self.rid]

    def test_full_flow_replay_and_project_check(self):
        self.start()
        self.assertEqual(self.call("list")["data"]["cases"][0]["case_id"], self.cid)
        cmd = ["study", self.cid, "--revision", self.rev, "--question", "0 は？", "--request-id", "ask"]
        preview = self.call(*cmd, expect=3)
        self.assertFalse((self.tools / "calls").exists())
        changed = [*cmd[:5], "other", *cmd[6:]]
        self.call(*changed, "--approval", "-", body=self.consent(preview), expect=1)
        self.assertFalse((self.tools / "calls").exists())
        study = self.call(*cmd, "--approval", "-", body=self.consent(preview))
        self.assertIsNone(study["run_id"])
        self.assertTrue(self.call(*cmd)["replayed"])
        self.call(*cmd, "--approval", "-", body=self.consent(preview, reference="other"), expect=1)
        item = study["data"]["items"][0]
        self.assertIn("or 8", self.call("show", self.cid, "--item", item["id"])["data"]["source_line"])
        comparison = self.effect("compare", "--question", "比較して")
        self.assertEqual(len(comparison["data"]["items"]), 2)
        self.plan()
        run = self.effect("run", "--plan", self.pid)
        self.rid = run["run_id"]
        self.assertEqual(run["verification"]["passed"], 5)
        text = self.screen("resume", self.cid)
        self.assertIn("変更前  合格 2", text)
        self.assertIn("変更後  合格 3", text)
        self.assertNotIn("合格 5", text)
        self.assertIn("原本の全体検証  記録なし", text)
        self.call(*self.apply_args(), expect=4)  # A checked patch alone is insufficient.
        self.effect("review", "--run", self.rid)
        self.effect("verify", "--run", self.rid)
        self.assertEqual(self.call("status", self.cid)["verification"]["source"], "recheck")
        self.assertEqual(fingerprint(self.repo), self.original)
        self.assertEqual([x.split()[0] for x in (self.tools / "calls").read_text().splitlines()],
                         ["inquiry", "compare", "response", "review"])
        a = self.apply_args()
        consent = self.consent(self.call(*a, expect=3))
        (self.repo / "user.txt").write_text("keep")
        self.call(*a, "--approval", "-", body=consent, expect=4)
        consent = self.consent(self.call(*a, expect=3))
        done = self.call(*a, "--approval", "-", body=consent)
        self.assertEqual(done["project"]["status"], "passed")
        self.assertEqual((self.repo / "amount.py").read_text(), FIX)
        self.assertEqual((self.repo / "amount.py").stat().st_mode & 0o777, 0o644)
        self.assertEqual((self.repo / "user.txt").read_text(), "keep")
        self.call(*a, "--approval", "-", body=consent, expect=4)
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["project"]["status"], "passed")
        self.assertTrue(view["project"]["historical"])
        self.assertEqual(view["input_state"], "input_changed")
        self.assertFalse(view["details"]["artifact_available"])
        self.assertEqual(view["details"]["review"]["status"], "superseded")
        self.assertIsNone(view["attempt"])
        reflected = self.call("reflect")["sol"]
        self.assertEqual(reflected["project"]["outcomes"], {"passed": 1})
        self.assertEqual(reflected["coverage"]["check_snapshots"], 0)
        self.assertEqual(reflected["coverage"]["excluded_runs"], 1)
        self.assertIsNone(reflected["current_checks"]["holdout_failure"]["ratio"])
        self.assertEqual(reflected["by_stage"]["run"]["holdout_failures"], 0)
        self.assertEqual(reflected["by_stage"]["verify"]["holdout_failures"], 0)

    def track(self, version, *, expect=0, **change):
        return self.call("track", "zero", "--revision", version, body=change, expect=expect)

    def board(self, *args, **kwargs):
        return self.call("dashboard", "zero", "--work", "--json", *args, **kwargs)

    def test_work_is_bound_to_evidence_and_final_tree(self):
        self.start()
        self.plan()
        started = self.track(0, goal="0 の修正", steps=[
            dict(id="build", name="実装", kind="run", check="変更前2行と変更後3行が合格", case=self.cid,
                 request="bad", at=self.rev, state="approval"),
            dict(id="review", name="独立レビュー", kind="review", check="全差分を確認", after=["build"]),
            dict(id="accept", name="統合", kind="apply", check="適用と全体検証", after=["review"])])
        view = self.board()
        self.assertEqual(view["counts"], {"approval": 1, "blocked": 2})
        self.assertFalse((self.tools / "calls").exists())
        (self.tools / "wrong").touch()
        self.effect("run", "--plan", self.pid, key="bad", expect=1)
        failed = self.board("--step", "build")["steps"][0]
        self.assertEqual(failed["state"], "failed")
        self.assertEqual(failed["verification"]["failed"], 1)
        self.assertEqual(failed["budget"]["remaining"], 11)
        step = self.screen("dashboard", "zero", "--work", "--step", "build")
        self.assertIn("変更前を含む", step)
        self.assertIn("失敗 1", step)
        self.assertNotIn("候補検査", step)
        self.assertIn(f"resume {self.cid}", step)
        self.assertNotIn(self.pid, step)
        self.assertEqual(failed["plan"], self.pid)
        self.assertEqual(self.board("--since", started["cursor"])["steps"][0]["id"], "build")
        (self.tools / "wrong").unlink()
        self.track(1, steps=[dict(id="build", request="run", at=self.rev, state="approval")])
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.assertEqual(self.board()["done"], 1)
        self.track(2, finish="too-early", expect=4)
        self.track(2, steps=[dict(id="review", case=self.cid, request="review", at=self.rev, state="approval")])
        self.effect("review", "--run", self.rid)
        self.assertEqual(self.board()["done"], 2)
        self.track(3, steps=[dict(id="accept", case=self.cid, run=self.rid, state="approval")])
        self.assertEqual(self.board()["counts"]["approval"], 1)
        self.track(4, finish="no-application", expect=4)
        approval = self.consent(self.call(*self.apply_args(), expect=3))
        self.call(*self.apply_args(), "--approval", "-", body=approval)
        self.assertEqual(self.board()["status"], "unverified")
        saved = self.track(4, finish="final-check-1")
        before = [fingerprint(tree) for tree in (self.repo, self.state, self.home, self.tools)]
        self.assertEqual(self.board()["status"], "completed")
        self.assertEqual(self.board("--since", saved["cursor"])["steps"], [])
        self.assertEqual(self.call("resume", "zero", "--work", "--json")["done"], 3)
        self.assertEqual(before, [fingerprint(tree) for tree in (self.repo, self.state, self.home, self.tools)])
        # The same receipt cannot certify an unrelated, newly invented goal.
        unrelated = dict(goal="別の依頼", finish="claim", steps=[
            dict(id="x", name="統合", check="全体検証", kind="apply", case=self.cid, run=self.rid)])
        refused = self.call("track", "other", "--revision", 0, body=unrelated, expect=4)
        self.assertEqual(refused["error"]["code"], "historical_application")
        (self.repo / "amount.py").write_text(SOURCE)
        changed = self.board("--summary")
        self.assertNotEqual(changed["status"], "completed")
        self.assertIn("stale", changed["counts"])
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 3)

    def test_study_and_baseline_are_distinct_from_candidate_and_review(self):
        self.start()
        study_at = self.rev
        self.effect("study", "--question", "境界値")
        self.plan()
        before_at = self.rev
        self.effect("verify", "--plan", self.pid, key="before")
        self.track(0, goal="段階的修正", steps=[
            dict(id="s", name="調査", check="出典", kind="study", case=self.cid, request="study", at=study_at),
            dict(id="b", name="再現", check="変更前検査", kind="verify", case=self.cid, request="before", at=before_at),
            dict(id="r", name="修正", check="変更後検査", kind="run", case=self.cid,
                 request="run", at=self.rev, after=["s", "b"]),
            dict(id="a", name="適用", check="全体検証", kind="apply", after=["r"])])
        self.assertEqual(self.board()["done"], 2)
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.assertEqual(self.board()["done"], 3)
        self.assertEqual(self.board("--step", "b")["steps"][0]["verification"]["scope"], "baseline")
        self.effect("review", "--run", self.rid)
        self.track(1, steps=[dict(id="a", case=self.cid, run=self.rid)])
        self.call(*self.apply_args(), "--approval", "-", body=self.consent(self.call(*self.apply_args(), expect=3)))
        self.track(2, finish="report")
        self.assertEqual(self.board()["status"], "completed")

    def test_replaced_run_cannot_lend_passing_checks_to_a_failed_step(self):
        self.start()
        self.plan()
        self.track(0, goal="0 の修正", steps=[
            dict(id="build", name="実装", kind="run", check="変更後を検査",
                 case=self.cid, request="bad", at=self.rev)])
        wrong = self.tools / "wrong"
        wrong.touch()
        bad = self.effect("run", "--plan", self.pid, key="bad", expect=1)
        wrong.unlink()
        good = self.effect("run", "--plan", self.pid, key="fixed")
        self.assertNotEqual(bad["run_id"], good["run_id"])
        self.assertEqual(good["verification"]["status"], "passed")
        row = self.board("--step", "build")["steps"][0]
        self.assertEqual((row["run"], row["result"], row["state"]), (bad["run_id"], "failed", "stale"))
        self.assertNotIn("verification", row)
        self.assertNotIn("合格", self.screen("dashboard", "zero", "--work", "--step", "build"))

    def test_a_recheck_cannot_overwrite_an_earlier_check_on_the_same_run(self):
        self.candidate()
        self.track(0, goal="同じ候補を検査", steps=[
            dict(id="v", name="再検査", kind="verify", check="候補の検査",
                 case=self.cid, request="first", at=self.rev)])
        broken = self.tools / "fail-check"
        broken.touch()
        self.effect("verify", "--run", self.rid, key="first", expect=1)
        self.assertEqual(self.board("--step", "v")["steps"][0]["verification"]["status"], "failed")
        broken.unlink()
        self.effect("verify", "--run", self.rid, key="second")
        self.assertEqual(self.call("status", self.cid, "--request-id", "first")["status"], "superseded")
        step = self.board("--step", "v")["steps"][0]
        self.assertEqual((step["run"], step["result"], step["state"]), (self.rid, "failed", "stale"))
        self.assertNotIn("verification", step)
        self.assertEqual(self.board()["counts"], {"stale": 1})

    def test_receipt_does_not_mask_missing_public_run_history(self):
        shim = self.tool("sol-view", '''#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
p = subprocess.run([SOL_BINARY, *sys.argv[1:]], capture_output=True, timeout=20)
d = json.loads(p.stdout)
if d.get("command") == "history" and Path(__file__).with_name("omit").exists():
    data = d["data"]
    data["operations"] = [o for o in data["operations"] if o["action"] != "run"]
    data["total"] = len(data["operations"])
print(json.dumps(d))
sys.exit(p.returncode)
'''.replace("SOL_BINARY", repr(str(SOL))))
        self.start(binary=shim)
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        self.track(0, goal="確認", steps=[dict(id="a", name="統合", kind="apply", case=self.cid,
                                            run=self.rid, check="全体検証")])
        self.call(*self.apply_args(), "--approval", "-", body=self.consent(self.call(*self.apply_args(), expect=3)))
        self.track(1, finish="actual-proof")
        self.assertEqual(self.board()["status"], "completed")
        (self.tools / "omit").touch()
        self.assertEqual(self.board()["counts"], {"unknown": 1})
        (self.tools / "omit").unlink()
        self.assertEqual(self.board()["status"], "completed")
        file, = self.policy.parent.glob("sol-bridge/project-*.json")
        doc = json.loads(file.read_bytes())
        doc["reference"] = "different"
        file.write_text(json.dumps(doc))
        self.assertEqual(self.board()["counts"], {"unknown": 1})
        self.assertEqual(self.call("dashboard", self.cid, "--json")["project"]["status"], "unknown")

    def test_two_sequential_applications_need_a_continuous_verification_chain(self):
        self.check_sequential_applications()

    def test_ignored_edit_can_follow_a_regular_application(self):
        self.git("init", "-q", "-b", "codex/fixture")
        (self.repo / ".gitignore").write_text("other.py\n")
        self.check_sequential_applications()

    def test_regular_application_preserves_proof_of_an_earlier_ignored_edit(self):
        self.git("init", "-q", "-b", "codex/fixture")
        (self.repo / ".gitignore").write_text("amount.py\n")
        self.check_sequential_applications()

    def check_sequential_applications(self):
        # Separate candidates on the same original tree. Set up all project files first.
        (self.repo / "other.py").write_text(SOURCE)
        (self.repo / "othercheck.py").write_text((self.repo / "check.py").read_text().replace("from amount", "from other"))
        self.verify.write_text(self.verify.read_text() + "python3 -B othercheck.py normal\n")
        self.start()
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        self.track(0, goal="2件の修正", steps=[
            dict(id="a", kind="apply", name="最初", check="全体検証", case=self.cid, run=self.rid),
            dict(id="b", kind="apply", name="次", check="統合検証", after=["a"])])
        self.call(*self.apply_args(), "--approval", "-", body=self.consent(self.call(*self.apply_args(), expect=3)))
        self.assertEqual(self.board()["done"], 1)
        self.tool("codex", CODEX.replace('Path("amount.py").write_text', 'Path("other.py").write_text'))
        second = self.call("create", "--goal", "次の境界値", "--read", "other.py", "--read", "othercheck.py")
        self.cid, self.rev = second["case_id"], second["revision"]
        task = json.loads(json.dumps(TASK).replace("amount.py", "other.py").replace("check.py", "othercheck.py"))
        task["checks"] = task["checks"][:2]
        self.plan(task)
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        self.track(1, steps=[dict(id="b", case=self.cid, run=self.rid)])
        self.call(*self.apply_args(), "--approval", "-", body=self.consent(self.call(*self.apply_args(), expect=3)))
        self.track(2, finish="integrated")
        self.assertEqual(self.board()["status"], "completed")
        self.assertEqual(self.call("resume", "zero", "--work", "--json")["deliverables"], ["a", "b"])
        self.assertEqual((self.repo / "other.py").read_text(), FIX)
        (self.repo / "amount.py").write_text(SOURCE)
        self.assertNotEqual(self.board()["status"], "completed")

    def test_work_review_resolution_and_failed_verification(self):
        self.candidate()
        (self.tools / "doubt").touch()
        at = self.rev
        self.track(0, goal="修正の受け入れ", steps=[
            dict(id="review", name="レビュー", check="未確認点を解消", kind="review",
                 case=self.cid, request="review", at=at),
            dict(id="accept", name="統合", check="適用と全体検証", kind="apply", after=["review"])])
        self.effect("review", "--run", self.rid)
        self.assertEqual(self.board()["counts"]["decision"], 1)
        case_summary = self.call("dashboard", self.cid, "--compact", "--json")
        self.assertEqual(case_summary["operation"]["unchecked_count"], 1)
        self.verify.write_text("#!/bin/sh\nexit 1\n")
        self.track(1, steps=[dict(id="accept", case=self.cid, run=self.rid, state="approval")])
        approval = self.consent(self.call(*self.apply_args(), expect=3), resolution="manual-checked")
        self.call(*self.apply_args(), "--approval", "-", body=approval, expect=1)
        view = self.board("--step", "accept")["steps"][0]
        self.assertEqual(view["state"], "failed")
        self.assertTrue(view["applied"])
        self.assertEqual(view["project"], "failed")
        self.track(2, finish="failed", expect=4)

    def test_progress_and_resume_are_read_only_and_compact(self):
        self.start()
        (self.tools / "open-question").touch()
        self.effect("study", "--question", "調べる")
        self.plan()
        before = (self.tools / "calls").read_bytes()
        snapshot = self.call("dashboard", self.cid, "--json")
        self.assertEqual(snapshot["status"], "planned")
        self.assertIsNone(snapshot["run_id"])
        self.assertNotIn("details", snapshot)
        resumed = self.call("resume", self.cid, "--json")
        self.assertEqual(resumed["revision"], self.rev)
        self.assertTrue(resumed["plan_valid"])
        self.assertEqual(resumed["plan_id"], self.pid)
        self.assertEqual(resumed["details"]["latest"]["study"]["status"], "succeeded")
        self.assertIn(TASK["goal"], str(resumed))
        self.assertIn("未確認の例", str(resumed))
        self.assertNotIn("FALSE_LEAD", str(resumed))
        self.assertNotIn("check.py", str(resumed))
        self.assertNotIn("independent.py", str(resumed))
        text = self.screen("resume", self.cid)
        self.assertIn("次の操作", text)
        self.assertIn("未指定", text)
        self.assertNotIn("%", text)
        self.assertEqual(before, (self.tools / "calls").read_bytes())
        self.assertEqual(self.call("status", self.cid)["revision"], resumed["revision"])

    def test_interruption_and_recovery_without_resubmission(self):
        self.start()
        self.gate()
        command = ["study", self.cid, "--revision", self.rev, "--request-id", "stop1", "--question", "調査"]
        self.track(0, goal="中断", steps=[dict(id="read", name="調査", check="根拠", kind="study",
                                              case=self.cid, request="stop1", at=self.rev)])
        proc = self.launch(command, self.consent(self.call(*command, expect=3)))
        self.assertEqual(self.board()["counts"], {"running": 1})
        during = self.call("dashboard", self.cid, "--json")
        self.assertEqual(during["operation"]["status"], "running")
        self.assertEqual(during["operation"]["request_id"], "stop1")
        proc.send_signal(signal.SIGTERM)
        out, err = proc.communicate(timeout=10)
        self.assertEqual((proc.returncode, json.loads(out)["error"]["code"]), (130, "interrupted"), err[:120])
        self.assertEqual(json.loads(out)["diagnostic"]["layer"], "unknown")
        resumed = self.call("resume", self.cid, "--json")
        self.assertEqual(resumed["operation"]["status"], "interrupted")
        self.assertFalse(resumed["operation"]["metrics_complete"])
        restarted = self.call("resume", "zero", "--work", "--json")
        self.assertEqual(restarted["counts"], {"interrupted": 1})
        self.assertEqual(restarted["steps"][0]["request"], "stop1")
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_timeout_stops_the_worker_and_reserves_an_unconfirmed_attempt(self):
        self.start("--timeout", "2", "--budget", "2")
        self.gate()
        os.mkfifo(self.tools / "alive")
        alive = os.open(self.tools / "alive", os.O_RDONLY | os.O_NONBLOCK)
        self.addCleanup(os.close, alive)
        cmd = ["study", self.cid, "--revision", self.rev, "--request-id", "timeout", "--question", "確認"]
        proc = self.launch(cmd, self.consent(self.call(*cmd, expect=3)))
        self.assertEqual(os.read(alive, 1), b"1")
        out, err = proc.communicate(timeout=10)
        failure = json.loads(out)
        self.assertEqual((proc.returncode, failure["error"]["code"]), (124, "timeout"), err[:100])
        timing = failure["diagnostic"]
        self.assertEqual((timing["action"], timing["layer"], timing["limit_seconds"]), ("study", "bridge", 2))
        self.assertEqual(timing["stage"], "model")
        self.assertGreaterEqual(timing["elapsed_ms"], 2000)
        self.assertEqual(timing["last_progress"], "unknown")
        self.assertTrue(select.select([alive], [], [], 5)[0], "child kept its output open")
        self.assertEqual(os.read(alive, 1), b"")
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["operation"]["status"], "interrupted")
        self.assertIn("復旧案", view["next"])
        self.assertEqual(view["details"]["budget"]["remaining"], 1)
        self.assertEqual(view["details"]["budget"]["incomplete"], 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_fixed_timeout_recovers_completed_checks_from_the_stopped_run(self):
        self.start("--timeout", "2")
        self.plan()
        self.gate()
        cmd = ["run", self.cid, "--revision", self.rev, "--request-id", "fixed-run", "--plan", self.pid]
        proc = self.launch(cmd, self.consent(self.call(*cmd, expect=3)))
        out, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 124, err)
        failure = json.loads(out)
        d = failure["diagnostic"]
        self.assertEqual((d["action"], d["stage"], d["layer"]), ("run", "model", "bridge"))
        self.assertEqual(d["last_progress"], {"passed": 2, "failed": 0})
        self.assertEqual(failure["recovery"]["suggested"], "split")
        self.assertEqual(failure["run_diagnosis"]["decision"], "inspect_run")
        self.assertNotIn("pending", failure["run_diagnosis"])
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_model_deadline_has_its_own_limit_and_requires_fresh_recovery_consent(self):
        self.start("--timeout", "10", "--budget", "2")
        self.gate()
        command = ["study", self.cid, "--revision", self.rev, "--request-id", "plan-1",
                   "--question", "SENSITIVE_TEST", "--model-timeout", "1"]
        proc = self.launch(command, self.consent(self.call(*command, expect=3)))
        out, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 124, err[:100])
        failure = json.loads(out)
        diagnostic = failure["diagnostic"]
        self.assertEqual((diagnostic["layer"], diagnostic["stage"], diagnostic["limit_seconds"]),
                         ("sol", "model", 1))
        self.assertEqual(failure["operation"]["reason"], "timeout")
        self.assertNotIn("SENSITIVE_TEST", str(failure))
        self.assertNotIn("fixture-approved", str(diagnostic))
        self.call("status", self.cid, "--request-id", "plan-1")
        self.assertEqual(self.call("resume", self.cid, "--json")["details"]["budget"]["remaining"], 1)
        self.check_recovery("SENSITIVE_TEST", "context")

    def test_check_timeout_is_not_the_model_or_bridge_deadline(self):
        self.start("--timeout", "15")
        with (self.repo / "check.py").open("a") as f:
            f.write("if sys.argv[1] == 'normal':\n    import signal\n    signal.pause()\n")
        self.change("refresh")
        self.plan()
        failure = self.effect("verify", "--plan", self.pid, "--check-timeout", "1", expect=124)
        diagnostic = failure["diagnostic"]
        self.assertEqual((diagnostic["layer"], diagnostic["stage"], diagnostic["limit_seconds"]),
                         ("sol", "checks", 1))
        self.assertEqual(diagnostic["last_progress"]["passed"], 1)
        self.assertFalse((self.tools / "calls").exists())

    def check_recovery(self, original, strategy):
        base = ["study", self.cid, "--revision", self.rev, "--request-id", "plan-2", "--question"]
        retry = [*base, "条件を限定して計画する"]
        pending = self.call(*retry, expect=3)
        self.assertTrue(pending["recovery"]["required"])
        self.call(*retry, "--approval", "-", body=self.consent(pending), expect=3)
        self.call(*base, original, "--recover", strategy, expect=4)
        chosen = [*retry, "--recover", strategy]
        preview = self.call(*chosen, expect=3)
        self.assertEqual(preview["budget"]["retry_remaining"], 1)
        approved = self.consent(preview, recovery=preview["recovery"]["digest"], reference="new-consent")
        for bad in [self.consent(preview, reference="new-consent"), dict(approved, actor="rejected"),
                    dict(approved, reference="fixture-approved"), dict(approved, recovery="0"*64)]:
            self.call(*chosen, "--approval", "-", body=bad, expect=3)
        other = "split" if strategy == "context" else "context"
        self.call(*retry, "--recover", other, "--approval", "-", body=approved, expect=3)
        self.call(*base, "別の依頼", "--recover", strategy, "--approval", "-", body=approved, expect=3)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        os.write(self.release, b"1")
        done = self.call(*chosen, "--approval", "-", body=approved)
        self.assertEqual(done["operation"]["reference"], "new-consent")
        self.assertEqual(done["operation"]["request_id"], "plan-2")
        step = next(row for row in done["data"]["items"] if row["kind"] == "next")
        self.assertEqual((step["origin"], step["text"]), ("sol", "0 と未指定を別々に検証"))
        replay = self.call(*chosen, "--approval", "-", body=approved)
        self.assertTrue(replay["replayed"])
        self.assertNotIn("recovery", replay)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 2)
        self.assertEqual(fingerprint(self.repo), self.original)

    def monitored_study(self, window, maximum):
        self.start("--timeout", "15", "--budget", "2")
        self.gate()
        args = ["study", self.cid, "--revision", self.rev, "--request-id", "plan-1",
                "--question", "計画を提案", "--detail", "--wait", str(window), "--max-wait"]
        rejected = self.call(*args, "16", expect=2)
        self.assertEqual(rejected["maximum_seconds"], 15)
        self.assertIn("next", rejected)
        command = [*args, str(maximum)]
        preview = self.call(*command, expect=3)
        approval = self.consent(preview, monitor=preview["monitor"]["digest"])
        self.call(*command, "--approval", "-", body=self.consent(preview), expect=1)
        self.call(*args, "14", "--approval", "-", body=approval, expect=1)
        self.assertFalse((self.tools / "calls").exists())
        return self.launch(command, approval, monitor=True)

    def notification(self, process, expected):
        self.assertTrue(select.select([process.stderr], [], [], 10)[0], "no monitoring decision")
        line = process.stderr.readline()
        self.assertNotIn(b"fixture-approved", line)
        event = json.loads(line)
        self.assertEqual(event["decision"], expected, event)
        return event

    def test_quiet_study_can_continue_in_place_after_parent_investigation(self):
        proc = self.monitored_study(2, 8)
        event = self.notification(proc, "investigate")
        self.assertEqual(event["activity"]["model_calls"], 1)
        self.assertEqual(event["last_progress"], "unknown")
        proc.stdin.write(json.dumps({"continue": event["probe"]}).encode() + b"\n")
        self.notification(proc, "extended")
        quiet = self.notification(proc, "investigate")
        self.assertGreaterEqual(quiet["elapsed_ms"], 2000)
        os.write(self.release, b"1")
        out, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 0, err)
        self.assertEqual(json.loads(out)["data"]["answer"], "survey")
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.assertEqual(self.call("history", self.cid)["data"]["total"], 1)

    def test_quiet_study_without_a_decision_stops_without_claiming_a_loop(self):
        proc = self.monitored_study(2, 8)
        self.notification(proc, "investigate")
        out, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 124, err)
        failure = json.loads(out)
        self.assertEqual(failure["error"]["code"], "timeout")
        diagnostic = failure["diagnostic"]
        self.assertEqual((diagnostic["stage"], diagnostic["activity"]["model_calls"]), ("model", 1))
        self.assertEqual((diagnostic["last_progress"], diagnostic["limit_seconds"]), ("unknown", 2))
        self.assertNotIn("repeat", diagnostic)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_approved_recovery_does_not_reset_unresolved_attempts(self):
        self.start("--budget", "5")
        self.gate()
        for i in (1, 2):
            command = ["study", self.cid, "--revision", self.rev, "--request-id", f"plan-{i}",
                       "--question", f"条件{i}の検証", "--model-timeout", "1"]
            if i == 2:
                command += ["--recover", "context"]
            preview = self.call(*command, expect=3)
            auth = self.consent(preview, reference=f"permission-{i}")
            if i == 2:
                auth["recovery"] = preview["recovery"]["digest"]
            proc = self.launch(command, auth)
            out, err = proc.communicate(timeout=10)
            self.assertEqual(proc.returncode, 124, err)
            self.rev = json.loads(out)["revision"]
        refusal = self.change("study", "--request-id", "plan-3", "--question", "変更",
                              "--recover", "split", expect=4)
        self.assertEqual(refusal["error"]["code"], "retry_limit")
        self.assertEqual(refusal["budget"]["remaining"], 3)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 2)

    def test_checkpoints_extend_the_same_run_without_parent_input(self):
        self.start("--timeout", "15")
        self.plan()
        self.gate()
        cmd = ["run", self.cid, "--plan", self.pid, "--revision", self.rev, "--request-id", "build",
               "--wait", "4", "--max-wait", "10"]
        preview = self.call(*cmd, expect=3)
        approval = self.consent(preview, monitor=preview["monitor"]["digest"])
        proc = self.launch(cmd, approval)
        event = self.notification(proc, "extended")
        self.assertGreater(event["last_progress"]["passed"], 0)
        self.assertGreater(self.notification(proc, "investigate")["elapsed_ms"], 4000)
        os.write(self.release, b"1")
        out, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 0, err)
        self.assertEqual(json.loads(out)["verification"]["status"], "passed")
        self.assertTrue(self.call(*cmd, "--approval", "-", body=approval)["replayed"])
        self.assertEqual(self.call("history", self.cid)["data"]["total"], 1)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_repeat_without_findings_stops_live_worker_before_recovery(self):
        proc = self.monitored_study(3, 10)
        self.notification(proc, "investigate")
        for seq, result in enumerate([1, 2, 0, 0, 0], 1):
            # Each read produces output. The independent observation records whether it taught us anything.
            os.write(self.release, b"r")
            self.assertTrue(select.select([self.waiting], [], [], 5)[0], proc.poll())
            self.assertEqual(os.read(self.waiting, 1), b"r")
            observation = dict(seq=seq, kind="read", work=7, result=result)
            proc.stdin.write(json.dumps(observation).encode() + b"\n")
            if result:
                self.notification(proc, "extended")
        out, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 4, err)
        self.assertNotIn(b"SENSITIVE_TEST", out + err)
        failure = json.loads(out)
        self.assertEqual(failure["error"]["code"], "loop_detected")
        report = failure["diagnostic"]
        self.assertEqual(report["repeat"], {"kind": "read", "work": 7, "count": 3})
        self.assertEqual(report["last_progress"]["result"], 2)
        self.assertEqual(failure["recovery"]["state"], "awaiting_approval")
        self.assertTrue(failure["recovery"]["reason"])
        self.assertEqual(self.call("status", self.cid, "--request-id", "plan-1")["operation"]["status"],
                         "interrupted")
        self.check_recovery("計画を提案", "split")
        refused = self.change("study", "--question", "追加", "--request-id", "extra", expect=4)
        self.assertEqual(refused["error"]["code"], "case_budget")

    def test_terminal_disconnection_reaches_the_worker(self):
        self.call("enable", "--bin", SOL)
        cmd, approval = self.study("disconnect")
        self.gate()
        os.mkfifo(self.tools / "alive")
        alive = os.open(self.tools / "alive", os.O_RDONLY | os.O_NONBLOCK)
        self.addCleanup(os.close, alive)
        child = self.launch(cmd, approval)
        self.assertEqual(os.read(alive, 1), b"1")
        child.send_signal(signal.SIGHUP)
        out, err = child.communicate(timeout=10)
        self.assertEqual(child.returncode, 130, err[:150])
        self.assertEqual(json.loads(out)["error"]["code"], "interrupted")
        self.assertTrue(select.select([alive], [], [], 5)[0])
        self.assertEqual(os.read(alive, 1), b"")

    def test_case_and_stage_limits_count_calls_and_exempt_replay(self):
        self.start("--study-limit", "1", "--budget", "2")
        first = ["study", self.cid, "--revision", self.rev, "--request-id", "study", "--question", "確認"]
        self.effect("study", "--question", "確認")
        refusal = self.change("study", "--request-id", "again", "--question", "追加", expect=4)
        self.assertEqual(refusal["error"]["code"], "stage_budget")
        self.effect("compare", "--question", "比較")
        self.assertTrue(self.call(*first)["replayed"])
        self.plan()
        result = self.change("run", "--plan", self.pid, "--request-id", "over", expect=4)
        self.assertEqual(result["error"]["code"], "case_budget")
        self.assertEqual(result["budget"]["remaining"], 0)
        budget = self.call("resume", self.cid, "--json")["details"]["budget"]
        self.assertEqual(budget["used"], 2)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 2)

    def test_run_timeout_recovers_in_the_same_case_without_resubmitting(self):
        self.start()
        self.effect("study", "--question", "確認")
        # Two new regression tests, one existing control and an independent check.
        task = json.loads(json.dumps(TASK))
        task["checks"].pop(0)
        for name in ("first", "second"):
            path = name + ".py"
            task["edit"].append(path)
            task["checks"].append(dict(id=name, argv=["python3", "-B", path], proof="OK",
                                       replay=dict(tests=[path], failure="FAIL"), covers=[task["goal"]]))
        self.plan(task)
        # Spend one attempt on a CLI failure. A seconds-only retry after a timeout is forbidden.
        (self.tools / "fail").touch()
        self.effect("run", "--plan", self.pid, key="first", expect=1)
        (self.tools / "fail").unlink()
        self.gate()
        result = self.effect("run", "--plan", self.pid, "--model-timeout", "1", key="second", expect=124)
        self.assertEqual(result["error"]["code"], "timeout")
        self.assertEqual(result["diagnostic"]["stage"], "model")
        self.assertEqual(result["recovery"]["state"], "awaiting_approval")
        self.assertEqual(result["recovery"]["suggested"], "split")
        self.assertIn("明示承認", result["next"])
        self.assertIn("run_diagnosis", result)
        diagnosis = result["run_diagnosis"]
        self.assertEqual(diagnosis["decision"], "isolate_regression")
        self.assertEqual(diagnosis["stage"], "model")
        self.assertEqual(diagnosis["status"], "incomplete")
        self.assertEqual(diagnosis["remaining"], dict(case=9, run=2, target=0))
        self.assertEqual(diagnosis["pending"], ["first", "second"])
        self.assertEqual(diagnosis["focus"], "first")
        self.assertEqual(diagnosis["run_id"], result["run_id"])
        self.assertNotIn("independent", str(diagnosis))
        self.assertNotIn("first.py", str(diagnosis))
        self.assertIn("未完了", result["next"])
        self.assertIn("first", result["next"])
        self.assertNotIn("再試行の根拠", result["next"])
        snapshot = [fingerprint(p) for p in (self.state, self.home)]
        denied = self.change("run", "--plan", self.pid, "--request-id", "third", expect=4)
        self.assertEqual(denied["error"]["code"], "retry_limit")
        self.assertEqual(denied["run_diagnosis"], diagnosis)
        self.assertEqual(denied["next"], result["next"])
        self.assertIn("上限", denied["next"])
        shown = self.call("dashboard", self.cid, "--json")
        self.assertIn("resume", shown["next"])
        resumed = self.call("resume", self.cid, "--json")
        self.assertEqual(resumed["run_diagnosis"], diagnosis)
        self.assertEqual(resumed["next"], denied["next"])
        self.assertEqual(resumed["details"]["phases"]["before"], {"passed": 1})
        self.assertEqual(resumed["details"]["phases"]["replay"], {"not_run": 2})
        self.assertEqual(resumed["details"]["phases"]["after"], {"not_run": 4})
        # Status alone mixes before/after checks. It must never credit the candidate.
        self.assertEqual(shown["verification"]["passed"], 1)
        for flags in ([], ["--compact"]):
            with self.subTest(flags=flags):
                summary = self.screen("dashboard", self.cid, *flags)
                self.assertIn(f"resume {self.cid}", summary.splitlines()[0])
                self.assertIn("再実行せず", summary)
                self.assertIn("照会のみ", summary)
                self.assertNotIn("合格 1", summary)
                if not flags:
                    self.assertIn("全7行", summary)
                    self.assertIn("未実施 6", summary)
        compact = self.call("dashboard", self.cid, "--compact", "--json")
        self.assertEqual(compact.get("next"), shown["next"])
        text = self.screen("resume", self.cid)
        self.assertIn("次の操作", text.splitlines()[0])
        self.assertIn("first", text.splitlines()[0])
        self.assertIn("明示承認", text)
        self.assertIn("変更前  合格 1", text)
        self.assertIn("変更後  未実施 4", text)
        self.assertEqual(text.count("合格 1"), 1)
        self.assertIn("実装残り 2  同じ計画の残り 0", text)
        self.assertIn("未実施の回帰検査  first  second", text)
        self.assertNotIn("independent", text)
        self.assertEqual([fingerprint(p) for p in (self.state, self.home)], snapshot)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 3)
        # A later read-only study cannot reopen a blocked implementation.
        (self.tools / "waiting").unlink()
        follow = ["study", self.cid, "--revision", self.rev, "--request-id", "after",
                  "--question", "条件を限定して計画する", "--recover", "split"]
        preview = self.call(*follow, expect=3)
        consent = self.consent(preview, reference="new-consent", recovery=preview["recovery"]["digest"])
        self.call(*follow, "--approval", "-", body=consent)
        after = self.call("resume", self.cid, "--json")
        self.assertEqual(after["operation"]["action"], "study")
        self.assertEqual(after["run_diagnosis"]["remaining"], dict(case=8, run=2, target=0))
        self.assertIn("上限", after["next"])
        (self.repo / "amount.py").write_text(FIX)
        self.assertNotIn("run_diagnosis", self.call("resume", self.cid, "--json"))

    def test_run_diagnosis_does_not_authorize_a_timeout_only_retry(self):
        self.start()
        self.plan()
        self.gate()
        failure = self.effect("run", "--plan", self.pid, "--model-timeout", "1", expect=124)
        args = ["run", "--plan", self.pid, "--request-id", "new", "--model-timeout", "2"]
        preview = self.change(*args, expect=3)
        self.assertTrue(preview["recovery"]["required"])
        denied = self.change(*args, "--approval", "-", body=self.consent(preview), expect=3)
        self.assertEqual(denied["error"]["code"], "recovery_approval_required")
        retry = self.change(*args, "--recover", "split", expect=4)
        self.assertEqual(retry["error"]["code"], "recovery_unchanged")
        self.assertEqual(retry["run_diagnosis"], failure["run_diagnosis"])
        self.assertEqual(failure["run_diagnosis"]["decision"], "inspect_timeout")
        self.assertEqual(failure["run_diagnosis"]["pending"], ["zero"])
        self.assertNotIn("focus", failure["run_diagnosis"])
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_missing_required_edit_is_visible_even_when_every_test_passes(self):
        self.start()
        files = ["amount.py", "extra.py"]
        self.plan(dict(TASK, edit=files, required=files))
        failed = self.effect("run", "--plan", self.pid, expect=1)
        self.assertEqual(failed["verification"]["passed"], 5)
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["details"]["phases"].get("scope"), {"failed": 1})
        self.assertIn("変更範囲  失敗 1", self.screen("resume", self.cid))
        self.assertFalse(view["details"]["artifact_available"])

    def test_failed_baseline_is_not_a_model_timeout(self):
        self.start()
        self.plan(dict(TASK, checks=[dict(TASK["checks"][0], red="UNEXPECTED")]))
        failure = self.effect("run", "--plan", self.pid, expect=1)
        self.assertEqual(failure["run_diagnosis"]["decision"], "inspect_baseline")
        self.assertNotIn("focus", failure["run_diagnosis"])
        text = self.screen("resume", self.cid)
        self.assertIn("変更前  失敗 1", text)
        self.assertIn("変更後  未実施 1", text)
        self.assertNotIn("候補検査（失敗）", text)
        self.assertFalse((self.tools / "calls").exists())
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_same_failure_stops_even_with_spare_budget(self):
        self.start()
        self.plan()
        (self.tools / "wrong").touch()
        original = self.rev
        self.effect("run", "--plan", self.pid, expect=1)
        refusal = self.change("run", "--plan", self.pid, "--request-id", "over", "--attempts", "2", expect=4)
        self.assertEqual(refusal["error"]["code"], "retry_limit")
        self.assertEqual(refusal["run_diagnosis"]["remaining"]["target"], 1)
        self.assertNotIn("上限に達", refusal["next"])
        self.effect("run", "--plan", self.pid, key="once-more", expect=1)
        stop = self.change("run", "--plan", self.pid, "--request-id", "again", expect=4)
        self.assertEqual(stop["error"]["code"], "retry_limit")
        self.assertEqual(stop["run_diagnosis"]["decision"], "inspect_checks")
        self.assertNotIn("focus", stop["run_diagnosis"])
        # Replaying the older failure must not diagnose it using the second run.
        replay = self.call("run", self.cid, "--revision", original, "--plan", self.pid,
                           "--request-id", "run", expect=1)
        self.assertTrue(replay["replayed"])
        self.assertNotIn("run_diagnosis", replay)
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["operation"]["status"], "failed")
        self.assertEqual(view["details"]["budget"]["retry_remaining"], 0)
        self.assertIn("上限", view["next"])
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 2)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_recovery_lookup_failure_preserves_original_error(self):
        shim = self.tool("shim", '''#!/usr/bin/env python3
import os, sys
if sys.argv[2] == "status":
    print("SENSITIVE_TEST")
    sys.exit(1)
os.execv(SOL_BINARY, [SOL_BINARY, *sys.argv[1:]])
'''.replace("SOL_BINARY", repr(str(SOL))))
        self.start(binary=shim)
        self.plan()
        self.gate()
        result = self.effect("run", "--plan", self.pid, "--model-timeout", "1", expect=124)
        self.assertEqual(result["error"]["code"], "timeout")
        self.assertEqual(result["diagnostic"]["layer"], "sol")
        self.assertEqual(result["recovery"]["state"], "awaiting_approval")
        self.assertIn("明示承認", result["next"])
        self.assertEqual(result["run_diagnosis"], {"decision": "unknown"})
        self.assertNotIn("SENSITIVE_TEST", str(result))
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_failed_study_limit_is_not_carried_to_new_inputs(self):
        self.start()
        (self.tools / "fail").touch()
        for key in ("first", "second"):
            self.effect("study", "--question", "原因", key=key, expect=1)
        old = self.call("resume", self.cid, "--json")
        self.assertEqual(old["details"]["budget"]["retry_remaining"], 0)
        (self.repo / "amount.py").write_text(FIX)
        self.change("refresh")
        view = self.call("resume", self.cid, "--json")
        self.assertIsNone(view["operation"]["current"])
        self.assertNotIn("retry_remaining", view["details"]["budget"])
        self.assertNotIn("上限", view["next"])
        self.assertNotIn("resume", view["next"])
        self.assertEqual(view["details"]["budget"]["used"], 2)
        fresh = self.change("study", "--question", "原因", "--request-id", "fresh", expect=3)
        self.assertEqual(fresh["budget"]["retry_remaining"], 2)

    def study(self, key, path="amount.py", parallel=False):
        doc = self.call("create", "--goal", key, "--read", path)
        cmd = ["study", doc["case_id"], "--revision", doc["revision"], "--request-id", key,
               "--question", "調べる"]
        if parallel:
            cmd += ["--independent", "pair-approval"]
        preview = self.call(*cmd, expect=3)
        approval = self.consent(preview, **({"independent": "pair-approval"} if parallel else {}))
        return cmd, approval

    def test_git_marked_tmp_and_unwritable_var_tmp_use_isolated_scratch(self):
        outer = self.repo.parent
        self.git("init", "-q", "-b", "codex/demo")
        self.original = fingerprint(self.repo)
        (outer / ".codex-harness-profile").write_text(f"profile=legacy\nproject_rel={self.repo.name}\n")
        verify = outer / "verify.sh"
        verify.write_text('#!/bin/sh\ntest "$1" = --full && touch ran\n')
        verify.chmod(0o700)
        options = ["--harness-root", outer]
        # Model the two system locations without touching the host's /tmp or /var/tmp.
        tmp = self.home.parent / "SENSITIVE_TEST"
        (tmp / ".git").mkdir(parents=True)
        private = tmp / "private"
        private.mkdir(mode=0o700)
        blocked = self.home.parent / "blocked"
        blocked.mkdir(mode=0o500)
        self.env["TMPDIR"] = str(private)
        wrapper = self.tools / "sandbox.py"
        wrapper.write_text(f"""import runpy, sys
from pathlib import Path
paths = {{"/tmp": Path({str(tmp)!r}), "/var/tmp": Path({str(blocked)!r})}}
resolve = Path.resolve
def system_paths(path, *args, **kwargs):
    return resolve(paths.get(str(path), path), *args, **kwargs)
Path.resolve = system_paths
def check_temp(event, args):
    if event == "subprocess.Popen":
        env = args[3] or {{}}
        for key in ("SOL_TMPDIR", "TMPDIR"):
            if env.get(key):
                assert Path(env[key]).name.startswith(".sol-tmp-"), key
sys.addaudithook(check_temp)
sys.argv[0] = {str(BRIDGE)!r}
runpy.run_path(sys.argv[0], run_name="__main__")
""")
        with patch.object(sys.modules[__name__], "BRIDGE", wrapper):
            view = self.call("doctor", "--read-only", *options)
            self.assertEqual(view["runtime"]["full_check"], "outer")
            self.assertEqual(view["runtime"]["temporary"], "untested")
            self.assertFalse(self.state.exists())
            report = self.call("doctor", "--bin", SOL, *options)
            self.assertEqual(view["runtime"]["scratch_source"], "state")
            self.assertEqual(view["runtime"]["scratch_rejections"],
                             {"TMPDIR": "git_managed", "/tmp": "git_managed", "/var/tmp": "not_writable"})
            self.assertNotIn("SENSITIVE_TEST", str(view))
            self.assertEqual(report["runtime"]["temporary"], "ok")
            self.assertEqual(report["runtime"]["scratch_source"], "state")
            self.assertEqual(report["runtime"]["scratch_rejections"], view["runtime"]["scratch_rejections"])
            self.assertFalse(self.state.exists() or (self.policy.parent / "sol-bridge").exists())
            self.assertFalse((self.tools / "calls").exists())
            self.start(*options)
            self.assertEqual(self.call("doctor")["runtime"]["scratch_source"], "state")
            saved = fingerprint(self.state)
            self.assertEqual(self.call("list")["data"]["cases"][0]["case_id"], self.cid)
            self.assertEqual(fingerprint(self.state), saved)
            self.assertEqual(self.effect("study", "--question", "0 は？")["status"], "research")
            self.plan()
            run = self.effect("run", "--plan", self.pid)["run_id"]
            saved = fingerprint(self.state)
            self.assertTrue(self.call("artifacts", self.cid, "--run", run)["data"]["patch"]["verified"])
            self.assertEqual(fingerprint(self.state), saved)
        marker, = (self.policy.parent / "sol-bridge").glob("*.json")
        self.assertNotIn("scratch", json.loads(marker.read_bytes()))
        self.assertFalse(list(self.home.parent.rglob(".sol-tmp-*")))
        self.assertFalse((outer / "ran").exists())
        self.assertEqual(list(private.iterdir()), [])
        self.assertEqual(list((tmp / ".git").iterdir()), [])
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_runtime_storage_and_sandbox_diagnostics(self):
        env = dict(self.env, TMPDIR=str(self.repo))
        report = self.call("doctor", "--bin", SOL, env=env)
        probe = report["runtime"]
        self.assertEqual(probe["scratch_source"], "fallback")
        self.assertEqual(probe["sandbox"], "untested")
        self.assertFalse(self.state.exists())
        self.assertFalse((self.tools / "calls").exists())
        if "runtime_probe" not in report["capabilities"]["features"]:
            self.assertEqual(probe["sol_probe"], "unsupported")
            self.assertEqual((probe["storage"], probe["locks"]), ("untested", "untested"))
            refused = self.call("doctor", "--bin", SOL, "--sandbox", env=env, expect=1)
            self.assertEqual(refused["error"]["code"], "probe_unsupported")
            self.start()
            saved = self.state.rename(self.state.with_name("saved"))
            self.assertEqual(self.call("list", expect=1)["error"]["code"], "state_changed")
            self.assertFalse(self.state.exists())
            saved.rename(self.state)
            self.assertEqual(self.call("list")["data"]["total"], 1)
            self.assertEqual(fingerprint(self.repo), self.original)
            return
        self.assertEqual(probe["sol_probe"], "ok")
        self.assertEqual((probe["storage"], probe["locks"]), ("ok", "ok"))
        self.tool("codex", """#!/bin/sh
test "$*" = 'sandbox -P :workspace -- /usr/bin/true' || exit 90
exit 0
""")
        self.assertEqual(self.call("doctor", "--bin", SOL, "--sandbox", env=env)["runtime"]["sandbox"], "ok")
        self.tool("codex", "#!/bin/sh\nexit 71\n")
        self.assertEqual(self.call("doctor", "--bin", SOL, "--sandbox")["runtime"]["sandbox"], "unavailable")
        self.start()
        folder, = (path for path in self.state.iterdir() if path.is_dir())
        folder.rename(self.state / "saved")
        self.assertEqual(self.call("list", expect=1)["error"]["code"], "storage_error")
        self.assertFalse(folder.exists())
        (self.state / "saved").rename(folder)
        self.assertEqual(self.call("list")["data"]["total"], 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_existing_registration_resumes_only_the_matching_private_store(self):
        self.start()
        self.plan()
        directory = self.policy.parent / "sol-bridge"
        marker, = directory.glob("*.json")
        original = marker.read_bytes()
        database, = self.state.glob("*/*/case.sqlite3")
        before = database.read_bytes()
        other = self.home / "managed"
        other.mkdir()
        (other / ".git").mkdir()
        policy = other / self.policy.relative_to(self.home / ".codex")
        policy.parent.mkdir(exist_ok=True)
        shutil.copyfile(self.policy, policy)
        self.env["CODEX_HOME"] = str(other)
        del self.env["SOL_STATE_DIR"]
        self.assertEqual(self.call("list", expect=1)["error"]["code"], "unsafe_home")
        self.env["SOL_BRIDGE_DIR"] = str(directory)
        result = self.call("doctor", "--read-only")
        self.assertTrue(result["enabled"] and result["runtime"]["registration_bound"])
        self.assertEqual(result["runtime"]["registration_source"], "explicit")
        self.assertEqual(self.call("list")["data"]["cases"][0]["case_id"], self.cid)
        self.assertEqual(self.call("resume", self.cid, "--json")["plan_id"], self.pid)
        self.assertEqual(database.read_bytes(), before)
        self.assertEqual(marker.read_bytes(), original)
        self.assertFalse((policy.parent / "sol-bridge").exists())
        saved = self.state.rename(self.state.with_name("saved"))
        for args in (["list"], ["doctor", "--read-only"], ["disable"]):
            self.assertEqual(self.call(*args, expect=1)["error"]["code"], "state_changed")
        self.assertFalse(self.state.exists())
        saved.rename(self.state)
        config = json.loads(original)
        if "state_id" in config:
            directory = database.parent.parent
            moved = directory.rename(self.state / "detached")
            directory.mkdir(mode=0o700)
            for args in (["list"], ["doctor", "--read-only"]):
                self.assertEqual(self.call(*args, expect=1)["error"]["code"], "storage_error")
            directory.rmdir()
            moved.rename(directory)
        # Also check a real pre-binding registration, including a rename with the same device/inode.
        legacy = {k: config[k] for k in ("version", "binary", "state", "project_id", "timeout")}
        marker.write_text(json.dumps(legacy))
        self.assertFalse(self.call("doctor", "--read-only")["runtime"]["registration_bound"])
        self.assertEqual(self.call("list")["data"]["total"], 1)
        moved = self.repo.rename(self.repo.with_name("moved"))
        for args in (["list"], ["doctor", "--read-only"], ["disable"]):
            self.assertEqual(self.call(*args, cwd=moved, expect=1)["error"]["code"], "wrong_project")
        moved.rename(self.repo)
        self.assertEqual(json.loads(marker.read_bytes()), legacy)
        self.assertEqual(database.read_bytes(), before)
        self.assertFalse((self.tools / "calls").exists())

    def test_locked_case_is_visible_to_doctor(self):
        import sqlite3
        self.start()
        db, = self.state.glob("*/*/case.sqlite3")
        before = db.read_bytes()
        with sqlite3.connect(db) as connection:
            connection.execute("BEGIN EXCLUSIVE")
            self.assertEqual(self.call("doctor", expect=1)["error"]["code"], "storage_error")
        connection.close()
        self.assertEqual(self.call("doctor")["runtime"]["cases_checked"], 1)
        self.assertEqual(db.read_bytes(), before)
        self.assertFalse((self.tools / "calls").exists())

    def test_explicit_outer_verification_is_bound_to_the_checkout_and_approval(self):
        outer = self.repo.parent / "outer"
        outer.mkdir()
        self.repo = self.repo.rename(outer / "dev")
        (self.repo / ".codex").rename(outer / ".codex")
        self.git("init", "-q", "-b", "codex/demo")
        profile = outer / ".codex-harness-profile"
        options = ["--harness-root", str(outer)]
        profile.write_text("profile=standard\nproject_rel=other\n")
        denied = self.call("enable", "--bin", SOL, *options, expect=4)
        self.assertEqual(denied["error"]["code"], "invalid_harness_root")
        profile.write_text("profile=standard\nproject_rel=dev\n")
        verify = outer / ".codex/verify.sh"
        verify.write_text('#!/bin/sh\ntest "$1" = --full && cd dev && python3 -B check.py zero\n')
        self.start(*options)
        self.assertEqual(self.call("doctor")["runtime"]["full_check"], "outer")
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        args = self.apply_args()
        preview = self.call(*args, expect=3)
        self.assertIn("harness_sha256", preview["approval"]["target"])
        working = verify.read_bytes()
        verify.write_text('#!/bin/sh\n# --full\ntest "$#" = 0 || exit 2\ntouch ran\n')
        refused = self.call(*args, "--approval", "-", body=self.consent(preview), expect=4)
        self.assertEqual(refused["error"]["code"], "full_check_unconfirmed")
        self.assertFalse(refused["applied"])
        self.assertFalse((outer / "ran").exists())
        self.assertEqual((self.repo / "amount.py").read_text(), SOURCE)
        self.assertFalse(list((self.policy.parent / "sol-bridge").glob("project-*.json")))
        verify.write_bytes(working)
        profile.write_text("profile=standard\nproject_rel=dev\n# updated\n")
        self.call(*args, "--approval", "-", body=self.consent(preview), expect=4)
        self.assertEqual((self.repo / "amount.py").read_text(), SOURCE)
        current = self.call(*args, expect=3)
        result = self.call(*args, "--approval", "-", body=self.consent(current))
        self.assertEqual(result["project"]["status"], "passed")
        self.assertFalse((self.repo / ".codex").exists())
        self.assertFalse((self.repo / ".codex-harness-profile").exists())

    def test_legacy_outer_without_full_support_blocks_only_application(self):
        outer = self.repo.parent / "outer"
        outer.mkdir()
        self.repo = self.repo.rename(outer / "dev")
        (self.repo / ".codex").rename(outer / ".codex")
        self.git("init", "-q", "-b", "codex/demo")
        (outer / ".codex-harness-profile").write_text("profile=legacy\nproject_rel=dev\n")
        verify = outer / "verify.sh"
        verify.write_text('#!/bin/sh\ntouch ran\ntest "$#" = 0 || exit 2\ncd dev && python3 -B check.py zero\n')
        verify.chmod(0o700)
        options = ["--harness-root", str(outer)]
        for flags in (["--bin", SOL], ["--read-only"]):
            report = self.call("doctor", *flags, *options)
            self.assertEqual(report["runtime"]["full_check"], "unconfirmed")
            self.assertIn("--full", report["next"])
            self.assertFalse((outer / "ran").exists())
        self.start(*options)
        self.assertEqual(self.call("list")["data"]["total"], 1)
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        args = self.apply_args()
        self.track(0, goal="外側の検査", steps=[dict(id="apply", kind="apply", name="適用", check="全体検証",
                                                case=self.cid, run=self.rid)])
        calls = (self.tools / "calls").read_bytes()
        before = fingerprint(self.repo)
        refused = self.call(*args, expect=4)
        self.assertEqual(refused["error"]["code"], "full_check_unconfirmed")
        self.assertFalse(refused["applied"])
        self.assertNotIn("approval", refused)
        self.assertFalse((outer / "ran").exists())
        self.assertEqual(fingerprint(self.repo), before)
        self.assertFalse(list((self.policy.parent / "sol-bridge").glob("project-*.json")))
        verify.write_text('#!/bin/sh\nset -eu\n[ "$1" = "--full" ] || exit 2\ncd dev\npython3 -B check.py zero\n')
        self.assertEqual(self.call("doctor", "--read-only")["runtime"]["full_check"], "outer")
        preview = self.call(*args, expect=3)
        self.assertEqual(preview["approval"]["target"]["command"], ["verify.sh", "--full"])
        result = self.call(*args, "--approval", "-", body=self.consent(preview))
        self.assertEqual(result["project"]["status"], "passed")
        self.assertEqual(self.track(1, finish="checked")["status"], "completed")
        # Old receipts must remain readable even if the current outer check cannot certify this tree.
        working = verify.read_bytes()
        verify.write_text("#!/bin/sh\ntouch ran\ncd dev && python3 -B check.py zero\n")
        before = [fingerprint(tree) for tree in (self.repo, self.home, self.state)]
        self.assertEqual(self.board()["counts"], {"unverified": 1})
        resumed = self.call("resume", "zero", "--work", "--json")
        self.assertNotEqual(resumed["status"], "completed")
        self.assertEqual(resumed["deliverables"], [])
        for row in (self.board("--step", "apply")["steps"][0], resumed["steps"][0]):
            self.assertEqual((row["applied"], row["project"], row["historical"]), (True, "passed", True))
            self.assertEqual(row["reason"], "full_check_unconfirmed")
        self.assertEqual(self.track(2, finish="again", expect=4)["error"]["code"], "not_verified")
        self.assertEqual(self.call(*args, expect=4)["error"]["code"], "application_recorded")
        self.assertEqual(before, [fingerprint(tree) for tree in (self.repo, self.home, self.state)])
        self.assertFalse((outer / "ran").exists())
        verify.write_bytes(working)
        verify.chmod(0o600)
        self.assertEqual(self.board("--step", "apply")["steps"][0]["reason"], "full_check_required")
        verify.chmod(0o700)
        profile = outer / ".codex-harness-profile"
        saved = profile.rename(outer / "detached-profile")
        self.assertEqual(self.board("--step", "apply")["steps"][0]["reason"], "invalid_harness_root")
        saved.rename(profile)
        self.assertEqual(self.board()["status"], "completed")
        self.assertEqual((self.tools / "calls").read_bytes(), calls)
        self.assertFalse((self.repo / ".codex").exists())

    def test_serial_across_two_codex_homes(self):
        self.call("enable", "--bin", SOL)
        cmd, authorization = self.study("first")
        second, consent = self.study("second")
        other = self.home / "another"
        other.mkdir()
        shutil.copyfile(self.policy, other / self.policy.name)
        env = dict(self.env, CODEX_HOME=str(other))
        self.call("enable", "--bin", SOL, env=env)
        self.gate()
        process = self.launch(cmd, authorization)
        try:
            busy = self.call(*second, "--approval", "-", body=consent, env=env, expect=4)
            self.assertEqual(busy["error"]["code"], "jobs_busy")
            self.assertEqual(self.call("list", env=env)["data"]["total"], 2)
        finally:
            os.write(self.release, b"1")
            process.communicate(timeout=15)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_serial_default_and_concurrent_change(self):
        self.call("enable", "--bin", SOL)
        cmd, authorization = self.study("first")
        second, approval = self.study("second")
        self.gate()
        process = self.launch(cmd, authorization)
        blocked = self.call(*second, "--approval", "-", body=approval, expect=4)
        self.assertEqual(blocked["error"]["code"], "jobs_busy")
        self.call("disable", expect=4)
        (self.repo / "amount.py").write_text(SOURCE + "# updated during work\n")
        os.write(self.release, b"1")
        out, err = process.communicate(timeout=10)
        self.assertIn(process.returncode, (1, 4), (out[:260], err[:250]))
        self.assertNotEqual(json.loads(out)["outcome"], "succeeded")
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_parallel_disjoint_cases_only_and_recover_just_one(self):
        self.call("enable", "--bin", SOL, "--jobs", "2")
        (self.repo / "alt.py").write_text(SOURCE)
        (self.repo / "third.py").write_text(SOURCE)
        (self.tools / "one-failure").touch()
        original = fingerprint(self.repo)
        first, a = self.study("first", parallel=True)
        second, b = self.study("second", "alt.py", parallel=True)
        overlap, c = self.study("overlap", parallel=True)
        third, d = self.study("third", "third.py", parallel=True)
        self.track(0, goal="独立調査", steps=[
            dict(id=cmd[5], name=cmd[5], kind="study", case=cmd[1], request=cmd[5],
                 at=cmd[3], check="出典を確認") for cmd in (first, second)] + [
            dict(id="join", name="統合", after=["first", "second"], check="矛盾を照合")])
        self.call(*first, "--approval", "-", body=dict(a, independent="other"), expect=1)
        self.assertFalse((self.tools / "calls").exists())
        self.gate()
        one = self.launch(first, a)
        busy = self.call(*first, "--approval", "-", body=a, expect=4)
        self.assertEqual(busy["error"]["code"], "busy")
        mismatch = self.call(*second[:-1], "other-pair", "--approval", "-",
                             body=dict(b, independent="other-pair"), expect=4)
        self.assertEqual(mismatch["error"]["code"], "different_pair")
        refused = self.call(*overlap, "--approval", "-", body=c, expect=4)
        self.assertEqual(refused["error"]["code"], "overlapping_study")
        two = self.launch(second, b)
        limited = self.call(*third, "--approval", "-", body=d, expect=4)
        self.assertEqual(limited["error"]["code"], "jobs_busy")
        with ThreadPoolExecutor(max_workers=2) as pool:
            check = lambda cmd: self.call("dashboard", cmd[1], "--json")["operation"]["status"]
            self.assertEqual(list(pool.map(check, (first, second))), ["running", "running"])
        self.assertEqual(self.board()["counts"], {"running": 2, "blocked": 1})
        os.write(self.release, b"11")
        replies = [json.loads(p.communicate(timeout=15)[0]) for p in (one, two)]
        self.assertEqual([p.returncode for p in (one, two)], [0, 1])
        self.assertEqual([r["operation"]["status"] for r in replies], ["succeeded", "failed"])
        self.assertEqual(self.board()["counts"], {"done": 1, "failed": 1, "blocked": 1})
        self.assertEqual(self.board("--step", "first")["steps"][0]["budget"]["remaining"], 11)
        (self.tools / "one-failure").unlink()
        self.assertTrue(self.call(*first)["replayed"])
        self.cid = second[1]
        self.rev = self.call("resume", self.cid, "--json")["revision"]
        self.track(1, steps=[dict(id="second", request="recover", at=self.rev)])
        os.write(self.release, b"1")
        self.effect("study", "--question", "再確認", key="recover")
        self.assertEqual(self.board()["counts"], {"done": 2, "ready": 1})
        self.assertEqual(self.board("--step", "second")["steps"][0]["budget"]["remaining"], 10)
        sources = [i["path"] for c in (first, second) for i in self.call("show", c[1])["data"]["items"]
                   if i["kind"] == "finding"]
        self.assertEqual(sources, ["amount.py", "alt.py"])
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 3)
        self.assertEqual(fingerprint(self.repo), original)

    def test_withdrawal_while_running_cannot_accept_old_result(self):
        self.start()
        self.plan()
        items = self.call("show", self.cid)["data"]["items"]
        decision = next(i for i in items if i["kind"] == "decision")
        cmd = ["run", self.cid, "--revision", self.rev, "--request-id", "build", "--plan", self.pid]
        self.gate()
        proc = self.launch(cmd, self.consent(self.call(*cmd, expect=3)))
        self.rev = self.call("status", self.cid)["revision"]
        self.change("withdraw", "--item", decision["id"], "--reason", "仕様変更")
        os.write(self.release, b"1")
        out, err = proc.communicate(timeout=15)
        self.assertIn(proc.returncode, (1, 4), (out[:200], err[:200]))
        view = self.call("resume", self.cid, "--json")
        self.assertFalse(view["plan_valid"])
        self.assertFalse(view["details"]["artifact_available"])
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_original_change_during_implementation_keeps_the_users_edit(self):
        self.start()
        self.plan()
        cmd = ["run", self.cid, "--revision", self.rev, "--request-id", "build", "--plan", self.pid]
        self.gate()
        proc = self.launch(cmd, self.consent(self.call(*cmd, expect=3)))
        (self.repo / "amount.py").write_text(SOURCE + "# simultaneous edit\n")
        edited = fingerprint(self.repo)
        os.write(self.release, b"1")
        out, err = proc.communicate(timeout=15)
        self.assertIn(proc.returncode, (1, 4), (out[:180], err[:120]))
        view = self.call("resume", self.cid, "--json")
        self.assertFalse(view["plan_valid"])
        self.assertFalse(view["details"]["artifact_available"])
        self.assertEqual(fingerprint(self.repo), edited)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_replaced_plan_does_not_inherit_baseline(self):
        self.start()
        self.plan()
        self.effect("verify", "--plan", self.pid)
        self.change("plan", "--task", "-", body=TASK)
        view = self.call("resume", self.cid, "--json")
        self.assertNotIn("verify", view["details"]["latest"])
        self.assertFalse(view["operation"]["current"])

    def test_open_question_disposition_agrees_with_dashboard(self):
        self.start()
        (self.tools / "open-question").touch()
        self.effect("study", "--question", "未解決点")
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["open_count"], 1)
        preview = self.call(*self.apply_args(), expect=3)
        self.assertEqual(preview["approval"]["target"]["open_count"], 1)
        self.call(*self.apply_args(), "--approval", "-", body=self.consent(preview), expect=3)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_active_review_keeps_exact_candidate_checks_and_does_not_finish(self):
        self.start()
        self.plan()
        self.track(0, goal="進行中の候補", steps=[
            dict(id="b", name="実装", check="回帰検査", kind="run", case=self.cid, request="build", at=self.rev),
            dict(id="v", name="再検査", check="同じ候補", kind="verify", after=["b"]),
            dict(id="r", name="レビュー", check="全範囲", kind="review", after=["v"])])
        self.gate()
        (self.tools / "wrong").touch()
        cmd = ["run", self.cid, "--revision", self.rev, "--request-id", "build",
               "--plan", self.pid, "--attempts", "2"]
        proc = self.launch(cmd, self.consent(self.call(*cmd, expect=3)))
        self.assertEqual(self.board()["counts"], {"running": 1, "blocked": 2})
        self.assertEqual(self.board("--step", "b")["steps"][0]["budget"]["remaining"], 10)
        os.write(self.release, b"1")
        self.assertTrue(select.select([self.waiting], [], [], 15)[0], proc.poll())
        self.assertEqual(os.read(self.waiting, 1), b"1")
        self.assertEqual(self.board()["counts"], {"retrying": 1, "blocked": 2})
        (self.tools / "wrong").unlink()
        os.write(self.release, b"1")
        out, err = proc.communicate(timeout=15)
        self.assertEqual(proc.returncode, 0, err[:120])
        result = json.loads(out)
        self.rev, self.rid = result["revision"], result["run_id"]
        self.track(1, steps=[dict(id="v", case=self.cid, request="verify", at=self.rev)])
        self.effect("verify", "--run", self.rid)
        self.track(2, steps=[dict(id="r", case=self.cid, request="audit", at=self.rev)])
        cmd = ["review", self.cid, "--revision", self.rev, "--request-id", "audit", "--run", self.rid]
        proc = self.launch(cmd, self.consent(self.call(*cmd, expect=3)))
        self.assertEqual(self.call("status", self.cid)["verification"]["status"], "running")
        self.assertEqual(self.board()["counts"], {"done": 2, "running": 1})
        step = self.board("--step", "v")["steps"][0]
        self.assertEqual((step["verification"]["status"], step["verification"]["source"]), ("passed", "recheck"))
        self.assertEqual(self.call("resume", "zero", "--work", "--json")["focus"], ["r"])
        self.track(3, finish="still-running", expect=4)
        os.write(self.release, b"1")
        out, err = proc.communicate(timeout=15)
        self.assertEqual(proc.returncode, 0, err[:120])
        self.assertEqual(self.board()["counts"], {"done": 3})
        self.assertEqual(self.board()["status"], "unverified")
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 3)

    def test_parent_can_put_a_success_on_hold_or_retire_it(self):
        self.start()
        self.track(0, goal="調査", steps=[
            dict(id="s", name="調査", kind="study", check="根拠を確認", case=self.cid,
                 request="study", at=self.rev, state="approval"),
            dict(id="d", name="判断", check="反証を確認", after=["s"])])
        self.effect("study", "--question", "調査")
        self.assertEqual(self.board()["counts"], {"done": 1, "ready": 1})
        self.track(1, steps=[dict(id="s", state="decision")])
        self.assertEqual(self.board()["counts"], {"decision": 1, "blocked": 1})
        self.track(2, steps=[dict(id="s", state="stale")])
        paused = self.board("--step", "s")["steps"][0]
        self.assertEqual(paused["state"], "stale")
        self.assertNotIn("request", paused)
        self.track(3, steps=[dict(id="s", kind="parent", state="pending")])
        self.assertEqual(self.board()["counts"], {"ready": 1, "blocked": 1})
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_an_unlinked_failed_review_cannot_disappear_from_compact(self):
        self.start()
        self.plan()
        self.track(0, goal="修正", steps=[
            dict(id="s", name="実装", kind="run", check="回帰検査", case=self.cid,
                 request="run", at=self.rev)])
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.assertEqual(self.board()["done"], 1)
        (self.tools / "fail").touch()
        self.effect("review", "--run", self.rid, expect=1)
        board = self.board()
        self.assertEqual(board["done"], 1)
        self.assertEqual(board["other_operations"], {"failed": 1})
        view = self.call("resume", "zero", "--work", "--json")
        self.assertEqual(view["attention"][0]["case"], self.cid)
        self.assertEqual(view["attention"][0]["action"], "review")
        self.assertEqual(self.board("--since", board["cursor"])["other_operations"], {"failed": 1})
        (self.tools / "fail").unlink()
        self.effect("review", "--run", self.rid, key="review2")
        self.assertNotIn("other_operations", self.board())

    def test_newest_review_failure_blocks_old_success(self):
        self.start("--budget", "20", "--study-limit", "13")
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.track(0, goal="レビュー", steps=[dict(id="r", name="レビュー", check="差分を確認", kind="review",
                                               case=self.cid, request="review", at=self.rev)])
        self.effect("review", "--run", self.rid)
        self.assertEqual(self.board()["done"], 1)
        self.call(*self.apply_args(), expect=3)
        (self.tools / "fail").touch()
        self.effect("review", "--run", self.rid, key="second", expect=1)
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["details"]["latest"]["review"]["status"], "failed")
        self.assertEqual(self.board()["done"], 0)
        self.assertEqual(view["details"]["review"]["status"], "failed")
        self.call(*self.apply_args(), expect=4)
        # Later investigations must not make an old review count again on a shorter history page.
        (self.tools / "fail").unlink()
        for i in range(13):
            self.effect("study", "--question", f"条件の確認{i}", key=f"study-{i}")
        self.assertEqual(self.board()["counts"], {"stale": 1})
        self.assertEqual(self.board("--step", "r")["counts"], {"stale": 1})
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_contradictory_replay_and_tampered_preview(self):
        shim = self.tool("shim", '''#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
p = subprocess.run([SOL_BINARY, *sys.argv[1:]], capture_output=True, timeout=20)
d = json.loads(p.stdout)
if d["replayed"]:
    d["operation"]["status"] = "failed"
if p.returncode == 3 and Path(__file__).with_name("tamper").exists():
    d["approval"]["target"]["question_sha256"] = "d"*64
print(json.dumps(d))
sys.exit(p.returncode)
'''.replace("SOL_BINARY", repr(str(SOL))))
        self.start(binary=shim)
        cmd = ["study", self.cid, "--revision", self.rev, "--question", "0 は？", "--request-id", "ask"]
        approval = self.consent(self.call(*cmd, expect=3))
        self.call(*cmd, "--approval", "-", body=approval)
        self.call(*cmd, expect=1)
        (self.tools / "tamper").touch()
        self.change("study", "--request-id", "new", "--question", "確認", expect=1)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_worker_hook_inside_sol_copy(self):
        self.start()
        (self.tools / "hook").write_text(str(HARNESS))
        self.effect("study", "--question", "独立した調査")
        self.assertTrue((self.tools / "hook-complete").exists())
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_existing_case_content_is_checked_before_transmission(self):
        self.start()
        sample = "sk-" + "Z" * 30
        self.change("note", "--kind", "constraint", "--text", sample, expect=2)
        external = subprocess.run([SOL, "case", "note", self.cid, "--revision", str(self.rev), "--kind",
                                   "constraint", "--text", sample, "--repo", self.repo, "--json"],
                                  env=self.env, cwd=self.repo, capture_output=True, check=True, timeout=15)
        self.rev = json.loads(external.stdout)["revision"]
        refused = self.change("study", "--request-id", "external", "--question", "確認", expect=2)
        self.assertEqual(refused["error"]["code"], "policy_blocked")
        self.assertNotIn(sample, json.dumps(refused))
        self.assertFalse((self.tools / "calls").exists())

    def test_allowed_name_does_not_make_credential_text_safe(self):
        (self.repo / "amount.py").write_text(SOURCE + "# sk-" + "Z" * 30 + "\n")
        self.start()
        refused = self.change("study", "--request-id", "file", "--question", "確認", expect=2)
        self.assertEqual(refused["error"]["code"], "policy_blocked")
        self.assertFalse((self.tools / "calls").exists())

    def test_candidate_is_checked_before_review(self):
        (self.tools / "sensitive").touch()
        self.candidate()
        cmd = ["review", self.cid, "--revision", self.rev, "--run", self.rid, "--request-id", "inspect"]
        for args, body in [([], None), (["--approval", "-"], dict(actor="human", reference="ref", digest="0"*64))]:
            refused = self.call(*cmd, *args, body=body, expect=2)
            self.assertEqual(refused["error"]["code"], "policy_blocked")
            self.assertNotIn("Z" * 30, json.dumps(refused))
        self.assertEqual(self.call("history", self.cid)["data"]["total"], 1)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_approval_references_are_screened_before_persistence(self):
        self.start()
        cmd = ["study", self.cid, "--revision", self.rev, "--request-id", "ask", "--question", "条件"]
        preview = self.call(*cmd, expect=3)
        secret = "sk-" + "Z" * 30
        bad = self.call(*cmd, "--approval", "-", body=self.consent(preview, reference=secret), expect=2)
        self.assertEqual(bad["error"]["code"], "policy_blocked")
        self.assertNotIn(secret, json.dumps(bad))
        self.assertFalse((self.tools / "calls").exists())
        self.assertEqual(self.call("history", self.cid)["data"]["total"], 0)
        self.call(*cmd, "--approval", "-", body=self.consent(preview))

    def test_updated_policy_applies_to_existing_operation_output(self):
        self.start()
        self.effect("study", "--question", "確認")
        self.assertIn("fixture-approved", json.dumps(self.call("history", self.cid)))
        policy = self.policy.read_text()
        self.policy.write_text(policy.replace("regexes = [", 'regexes = ["fixture-approved",'))
        for action in ("history", "status", "show"):
            stopped = self.call(action, self.cid, expect=2)
            self.assertEqual(stopped["error"]["code"], "policy_blocked")
            self.assertNotIn("fixture-approved", json.dumps(stopped))
        self.policy.write_text(policy)
        self.assertEqual(self.call("status", self.cid)["operation"]["status"], "succeeded")
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_templates_are_not_full_checks(self):
        self.candidate()
        self.effect("review", "--run", self.rid)
        for source in ["tests/fixtures/empty-verify-v1.txt", "templates/project-codex/.codex/verify.sh"]:
            self.verify.write_bytes((ROOT / source).read_bytes())
            refusal = self.call(*self.apply_args(), expect=4)
            self.assertEqual(refusal["error"]["code"], "full_check_required")
        self.assertEqual((self.repo / "amount.py").read_text(), SOURCE)

    def test_policy_protects_inherited_scope_on_model_request(self):
        self.start()
        study = self.effect("study", "--question", "確認", key="before")
        item = study["data"]["items"][0]["id"]
        self.assertFalse(self.call("artifacts", self.cid)["data"]["patch"]["verified"])
        policy = self.policy.read_text()
        self.policy.write_text(policy.replace("blocked_globs = [", 'blocked_globs = ["**/amount.py",'))
        self.change("study", "--request-id", "ask", "--question", "確認", expect=2)
        self.change("scope", "--read", "amount.py", expect=2)
        self.call("show", self.cid, "--item", item, expect=2)
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)
        self.policy.write_text(policy)
        self.assertIn("or 8", self.call("show", self.cid, "--item", item)["data"]["source_line"])
        self.change("study", "--request-id", "ask", "--question", "確認", expect=3)

    def test_stale_source_and_old_plan(self):
        self.start()
        self.plan()
        (self.repo / "amount.py").write_text(SOURCE + "# source changed\n")
        self.assertEqual(self.call("status", self.cid)["input_state"], "input_changed")
        invalid = self.call("resume", self.cid, "--json")
        self.assertEqual(invalid["input_state"], "input_changed")
        self.assertFalse(invalid["plan_valid"])
        self.assertNotIn("conditions", invalid["details"])
        self.change("run", "--request-id", "stale", "--plan", self.pid, expect=4)
        self.assertFalse((self.tools / "calls").exists())
        reset = self.call("resume", self.cid, "--json")
        self.assertFalse(reset["plan_valid"])
        self.assertIsNone(reset["plan_id"])
        self.assertEqual(reset["input_invalidations"], 1)
        self.change("refresh")
        self.effect("study", "--question", "条件の再評価", key="again")
        self.assertEqual(self.call("resume", self.cid, "--json")["input_state"], "current")
        self.change("decide", "--text", TASK["goal"])
        latest = self.change("plan", "--task", "-", body=TASK)
        self.assertNotEqual(latest["plan_id"], self.pid)
        result = self.effect("run", "--plan", latest["plan_id"], key="replanned")
        self.assertEqual(result["status"], "checked")

    def test_refreshed_source_cannot_retain_a_superseded_study(self):
        self.start()
        self.track(0, goal="調査", steps=[dict(id="s", name="調査", check="根拠を引用", kind="study",
                                             case=self.cid, request="study", at=self.rev)])
        self.effect("study", "--question", "元の原因")
        self.assertEqual(self.board()["done"], 1)
        before = self.call("resume", self.cid, "--json")
        self.assertIn("study", before["details"]["latest"])
        self.assertTrue(before["operation"]["current"])
        (self.repo / "amount.py").write_text(FIX)
        self.change("refresh")
        after = self.call("resume", self.cid, "--json")
        self.assertFalse(after["operation"]["current"])
        self.assertNotIn("study", after["details"]["latest"])
        self.assertEqual(self.board()["counts"], {"stale": 1})
        self.assertIn("再調査", after["next"])
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 1)

    def test_work_head_and_linked_worktree_are_not_interchangeable(self):
        git = self.git
        git("init", "-q", "-b", "codex/first")
        git("add", "--", "amount.py")
        git("-c", "user.name=Demo", "-c", "user.email=test@example.com", "commit", "-qm", "fixture")
        other = self.repo.parent / "second"
        git("worktree", "add", "-q", "-b", "codex/second", str(other))
        self.start()
        self.track(0, goal="作業中", steps=[dict(id="a", name="要件", check="対照", state="done", proof="ref")])
        self.assertEqual(self.board()["done"], 1)
        self.call("enable", "--bin", SOL, cwd=other)
        self.assertEqual(self.call("works", cwd=other)["works"], [])
        self.assertEqual(self.board(cwd=other, expect=1)["status"], "unknown")
        git("switch", "-qc", "codex/other")
        self.assertFalse(self.board()["same_head"])
        self.assertEqual(self.board()["counts"], {"stale": 1})
        self.track(1, decisions=["不一致"], expect=4)
        git("switch", "-q", "codex/first")
        self.assertTrue(self.board()["same_head"])
        self.assertEqual(self.board()["done"], 1)
        self.track(1, steps=[dict(id="b", name="調査", kind="study", after=["a"], check="根拠",
                                 case=self.cid, request="ask", at=self.rev, state="approval")])
        git("add", "--", "check.py")
        git("-c", "user.name=Demo", "-c", "user.email=test@example.com", "commit", "-qm", "step")
        head = git("rev-parse", "HEAD")
        changed = self.call("resume", "zero", "--work", "--json")
        self.assertFalse(changed["same_head"])
        self.assertEqual(changed["counts"], {"stale": 2})
        self.track(2, adopt_head="f" * 64, expect=4)
        self.track(2, adopt_head=changed["current_head"], finish="injected", expect=2)
        updated = self.track(2, adopt_head=changed["current_head"])
        self.assertEqual(set(updated["invalidated"]), {"a", "b"})
        self.assertTrue(self.board()["same_head"])
        self.assertEqual(self.board()["done"], 0)
        self.assertNotIn("proof", self.board("--step", "a")["steps"][0])
        self.assertNotIn("case", self.board("--step", "b")["steps"][0])
        self.track(3, steps=[dict(id="a", state="done", proof="new-check")])
        self.assertEqual(self.board()["done"], 1)
        self.assertEqual(git("rev-parse", "HEAD"), head)
        self.assertFalse((self.tools / "calls").exists())

    def test_missing_case_does_not_hide_known_progress(self):
        self.start()
        self.track(0, goal="一部欠損", steps=[
            dict(id="a", name="要件", check="対照", state="done", proof="ref"),
            dict(id="lost", name="調査", check="証拠", kind="study", case="missing", request="q", at=1),
            dict(id="join", name="統合", check="検証", after=["lost"])])
        view = self.board("--summary")
        self.assertEqual(view["counts"], {"done": 1, "unknown": 1, "blocked": 1})
        self.assertIsNone(view["open"])
        self.assertFalse((self.tools / "calls").exists())

    def test_subproject_does_not_opt_in_parent_or_sibling(self):
        outer = self.repo.parent / "mono"
        outer.mkdir()
        other = outer / "other"
        other.mkdir()
        self.repo = self.repo.rename(outer / "日本語 service")
        subprocess.run(["git", "init", "-q", "-b", "codex/demo", "--separate-git-dir",
                        str(outer.parent / "git-data"), str(outer)], check=True, timeout=10,
                       env={"HOME": str(self.home), "PATH": self.env["PATH"], "TMPDIR": tempfile.gettempdir()})
        cid = self.start()
        for location in (outer, other):
            self.assertEqual(self.call("list", cwd=location, expect=1)["error"]["code"], "not_enabled")
            self.call("enable", "--bin", SOL, cwd=location)
            self.assertEqual(self.call("list", cwd=location)["data"]["total"], 0)
            self.call("status", cid, cwd=location, expect=1)
        self.assertEqual(self.call("list")["data"]["cases"][0]["case_id"], cid)
        self.assertFalse((self.tools / "calls").exists())

    def test_product_only_checkout_and_outer_verification(self):
        outer = self.repo
        product = outer / "製品 app"
        env = dict(HOME=str(self.home), PATH=self.env["PATH"], TMPDIR=tempfile.gettempdir())
        for directory in (outer, product):
            subprocess.run(["git", "init", "-q", "-b", "codex/demo", directory], env=env, check=True, timeout=10)
        (outer / "amount.py").rename(product / "amount.py")
        (outer / "docs").mkdir()
        spec = outer / "docs/spec.md"
        spec.write_text("OUTER_CONTEXT_SENTINEL\n")
        (outer / "AGENTS.md").write_text("OUTER_CONTEXT_SENTINEL\n")
        scaffold = BRIDGE.parents[2] / "project-init/scripts/scaffold.sh"
        subprocess.run(["bash", scaffold, "--nested", "--profile", "legacy", outer, product],
                       env=env, check=True, capture_output=True, timeout=10)
        for name in ("check.py", "independent.py"):
            (outer / name).rename(outer / "harness-tests" / name)
        (outer / "harness-tests/helper.py").write_text("EXPECTED = 8\n")
        # Two possible entry points. Only the outer legacy script should run.
        self.verify.write_text("#!/bin/sh\nexit 91\n")
        verify = outer / "verify.sh"
        verify.write_text('#!/bin/sh\nset -eu\ntest "$1" = --full\ntest -f docs/spec.md\n'
                          '(cd harness-tests && python3 -E -c "from helper import EXPECTED; assert EXPECTED == 8")\n'
                          'export PYTHONPATH="$PWD/製品 app"\npython3 -B harness-tests/check.py zero\n'
                          'python3 -B harness-tests/check.py normal\npython3 -B harness-tests/independent.py\n')
        self.call("enable", "--bin", SOL)
        self.call("create", "--goal", "確認", "--read", "../docs/spec.md", expect=2)
        case = self.call("create", "--goal", "確認", "--read", "amount.py")
        self.cid = case["case_id"]
        self.rev = case["revision"]
        self.assertEqual(self.call("show", self.cid)["data"]["files"], ["amount.py"])
        task = dict(TASK, include=["amount.py"], checks=[
            dict(TASK["checks"][0], argv=["python3", "-B", "-c",
                 "from amount import amount\nassert amount(0) == 0, 'ZERO_BAD'\nprint('ZERO_OK')"], match="contains"),
            dict(TASK["checks"][1], argv=["python3", "-B", "-c",
                 "from amount import amount\nassert amount(None) == 8\nprint('DEFAULT_OK')"]),
        ])
        self.plan(task)
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        args = self.apply_args()
        preview = self.call(*args, expect=3)
        target = preview["approval"]["target"]
        self.assertEqual(target["command"], ["verify.sh", "--full"])
        self.assertEqual(target["project_rel"], product.name)
        self.assertEqual((product / "amount.py").read_text(), SOURCE)
        verify.write_text(verify.read_text() + "# new revision\n")
        stale = self.call(*args, "--approval", "-", body=self.consent(preview), expect=4)
        self.assertEqual(stale["error"]["code"], "approval_mismatch")
        self.assertEqual((product / "amount.py").read_text(), SOURCE)
        prior = self.consent(self.call(*args, expect=3))
        check = outer / "harness-tests/check.py"
        check.write_text(check.read_text() + "# updated external check\n")
        stale = self.call(*args, "--approval", "-", body=prior, expect=4)
        self.assertEqual(stale["error"]["code"], "approval_mismatch")
        self.assertEqual((product / "amount.py").read_text(), SOURCE)
        approved = self.consent(self.call(*args, expect=3))
        done = self.call(*args, "--approval", "-", body=approved)
        self.assertEqual(done["project"]["status"], "passed")
        self.assertEqual(self.call("resume", self.cid, "--json")["project"]["status"], "passed")
        self.assertEqual((product / "amount.py").read_text(), FIX)
        self.assertTrue(list((outer / "harness-tests/__pycache__").glob("helper.*.pyc")))
        self.assertEqual({p.name for p in product.iterdir()}, {".git", "amount.py"})
        self.assertFalse((outer / "amount.py").exists())
        self.assertEqual(spec.read_text(), "OUTER_CONTEXT_SENTINEL\n")

    def test_case_cannot_accept_another_cases_verified_run(self):
        a = self.candidate()
        self.effect("review", "--run", a)
        first = self.apply_args()
        old = self.call(*first, expect=3)
        b = self.candidate()
        self.assertNotEqual(a, b)
        self.effect("review", "--run", b)
        other = self.apply_args()
        self.call(*other, "--approval", "-", body=self.consent(old), expect=4)
        self.call(*first[:-1], b, expect=1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_changed_artifact_cannot_be_released(self):
        self.candidate()
        self.effect("review", "--run", self.rid)
        a = self.apply_args()
        consent = self.consent(self.call(*a, expect=3))
        patch = self.call("artifacts", self.cid, "--run", self.rid)["data"]["patch"]
        Path(patch["path"]).write_bytes(b"damaged")
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["status"], "artifact_invalid")
        self.assertIn("破損", view["next"])
        self.assertFalse(view["details"]["artifact_available"])
        self.call(*a, "--approval", "-", body=consent, expect=1)
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_large_partial_review_never_becomes_a_complete_review(self):
        (self.tools / "large").touch()
        self.candidate()
        result = self.effect("review", "--run", self.rid, expect=4)
        self.assertEqual(result["error"]["code"], "partial_result")
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["details"]["review"]["status"], "partial")
        self.assertIn("レビュー", view["next"])
        self.call(*self.apply_args(), expect=4)
        self.assertEqual(fingerprint(self.repo), self.original)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo,
                                       env=dict(HOME=str(self.home), PATH=self.env["PATH"],
                                                TMPDIR=tempfile.gettempdir()), timeout=10)

    def test_explicit_ignored_edit_stays_verified_until_it_changes(self):
        self.git("init", "-q", "-b", "codex/fixture")
        (self.repo / ".gitignore").write_text("amount.py\nscratch.log\n")
        self.assertNotIn(b"amount.py", self.git("ls-files", "--others", "--exclude-standard"))
        self.candidate()
        self.effect("review", "--run", self.rid)
        self.track(0, goal="明示した変更", steps=[dict(id="a", name="適用", check="全体", kind="apply",
                                                case=self.cid, run=self.rid)])
        cmd = self.apply_args()
        report = self.call(*cmd, "--approval", "-", body=self.consent(self.call(*cmd, expect=3)))
        self.assertEqual(report["project"]["status"], "passed")
        self.assertEqual(self.board()["counts"], {"done": 1})
        self.track(1, finish="checked")
        (self.repo / "scratch.log").write_text("unrelated")
        self.assertEqual(self.call("resume", "zero", "--work", "--json")["status"], "completed")
        (self.repo / "amount.py").write_text(SOURCE)
        self.assertEqual(self.board()["counts"], {"stale": 1})
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 2)
        # A valid checksum does not authorize a path outside the approved root.
        file, = self.policy.parent.glob("sol-bridge/project-*.json")
        saved = json.loads(file.read_bytes())
        self.assertEqual(saved["progress"]["ignored"], ["amount.py"])
        self.assertNotIn(str(self.repo), str(saved))
        self.assertNotIn(FIX.splitlines()[1].strip(), str(saved))
        saved.pop("checksum")
        saved["progress"]["ignored"] = ["../other.py"]
        saved["checksum"] = hashlib.sha256(json.dumps(saved, sort_keys=True).encode()).hexdigest()
        file.write_text(json.dumps(saved))
        self.assertEqual(self.board()["counts"], {"unknown": 1})

    def test_git_index_and_local_edits_are_preserved(self):
        git = self.git
        git("init", "-q", "-b", "codex/fixture")
        git("add", "--", "amount.py", "check.py")
        staged = git("ls-files", "-s")
        note = self.repo / "check.py"
        note.write_text(note.read_text() + "# previously edited\n")
        edited = note.read_bytes()
        self.candidate()
        self.effect("review", "--run", self.rid)
        self.track(0, goal="原本", steps=[dict(id="a", name="適用", check="全体", kind="apply",
                                            case=self.cid, run=self.rid)])
        cmd = self.apply_args()
        first = self.call(*cmd, expect=3)
        self.assertEqual(first["approval"]["target"]["verification"]["scope"], "candidate")
        self.call(*cmd, "--approval", "-", body=self.consent(first))
        self.assertEqual((self.repo / "amount.py").read_text(), FIX)
        self.assertEqual(staged, git("ls-files", "-s"))
        self.assertEqual(edited, note.read_bytes())
        self.track(1, finish="checked")
        # Git status can execute repository-configured programs. The read path must not.
        sentinel = self.tools / "unexpected"
        self.tool("monitor", "#!/bin/sh\ntouch " + str(sentinel) + "\n")
        git("config", "core.fsmonitor", str(self.tools / "monitor"))
        self.assertEqual(self.board()["status"], "completed")
        self.assertFalse(sentinel.exists())
        note.write_text("changed after the full check")
        self.assertNotEqual(self.board()["status"], "completed")

    def test_blocked_check_is_never_launched(self):
        self.start()
        task = json.loads(json.dumps(TASK))
        task["checks"][0]["argv"] = ["git", "add", "-A"]
        result = self.change("plan", "--task", "-", body=task, expect=2)
        self.assertEqual(result["error"]["code"], "policy_blocked")
        self.assertFalse((self.tools / "calls").exists())

    def test_original_check_timeout_never_offers_a_second_application(self):
        self.start("--timeout", "3")
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        self.verify.write_text('#!/usr/bin/env python3\nimport signal\nprint("SENSITIVE_TEST",flush=True)\nsignal.pause()\n')
        cmd = self.apply_args()
        approval = self.consent(self.call(*cmd, expect=3))
        result = self.call(*cmd, "--approval", "-", body=approval, expect=124)
        self.assertTrue(result["applied"])
        self.assertEqual(result["project"]["status"], "timeout")
        self.assertNotIn("SENSITIVE_TEST", str(result))
        self.assertEqual(result["diagnostic"]["action"], "project_check")
        self.assertEqual(result["diagnostic"]["limit_seconds"], 3)
        self.assertEqual((self.repo / "amount.py").read_text(), FIX)
        blocked = self.call(*cmd, "--approval", "-", body=approval, expect=4)
        self.assertEqual(blocked["error"]["code"], "application_recorded")

    def test_manual_review_and_project_failure_are_not_success(self):
        self.candidate()
        (self.tools / "doubt").touch()
        self.effect("review", "--run", self.rid)
        self.verify.write_text("#!/bin/sh\nexit 9\n")
        a = self.apply_args()
        preview = self.call(*a, expect=3)
        self.call(*a, "--approval", "-", body=self.consent(preview), expect=3)
        for bad in [dict(resolution="sk-" + "Z" * 30), dict(reference="sk-" + "Z" * 30, resolution="manual")]:
            refused = self.call(*a, "--approval", "-", body=self.consent(preview, **bad), expect=2)
            self.assertEqual(refused["error"]["code"], "policy_blocked")
            self.assertNotIn("Z" * 30, json.dumps(refused))
        self.assertEqual((self.repo / "amount.py").read_text(), SOURCE)
        result = self.call(*a, "--approval", "-", body=self.consent(preview, resolution="manual-1"), expect=1)
        self.assertTrue(result["applied"])
        self.assertEqual(result["project"]["status"], "failed")
        self.assertEqual(result["verification"]["status"], "passed")
        view = self.call("dashboard", self.cid, "--json")
        self.assertEqual(view["project"]["status"], "failed")
        (self.repo / "amount.py").write_text(SOURCE)
        self.assertEqual(self.call(*a, expect=4)["error"]["code"], "application_recorded")

    def interrupt_apply(self, after):
        self.candidate()
        self.effect("review", "--run", self.rid)
        args = self.apply_args()
        approval = self.consent(self.call(*args, expect=3))
        self.gate()
        self.tool("git", '''#!/usr/bin/env python3
from pathlib import Path
import os, subprocess, sys
git = REAL_GIT
if Path.cwd() == Path(PROJECT) and sys.argv[1:] == ["apply", "--whitespace=error-all", "-"]:
    if AFTER_WRITE:
        subprocess.run([git, *sys.argv[1:]], check=True, timeout=5)
    with open(Path(__file__).with_name("waiting"), "wb", buffering=0) as gate:
        gate.write(b"1")
    Path(__file__).with_name("release").read_bytes()
    sys.exit(1)
os.execv(git, [git, *sys.argv[1:]])
'''.replace("REAL_GIT", repr(shutil.which("git"))).replace("PROJECT", repr(str(self.repo)))
            .replace("AFTER_WRITE", str(after)))
        proc = self.launch(args, approval)
        proc.send_signal(signal.SIGTERM)
        output, error = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 130, error[:150])
        self.assertEqual(json.loads(output)["error"]["code"], "interrupted")
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["project"], {"applied": None, "status": "unknown"})
        self.assertIn("原本", view["next"])
        self.assertEqual(self.call(*args, expect=4)["error"]["code"], "application_recorded")
        self.assertEqual((self.repo / "amount.py").read_text(), FIX if after else SOURCE)

    def test_interruption_before_git_write(self):
        self.interrupt_apply(False)

    def test_interruption_after_git_write(self):
        self.interrupt_apply(True)

    def test_failed_correction_warns_even_when_the_old_plan_still_looks_valid(self):
        self.start()
        self.plan()
        revision = self.rev
        marker, = self.policy.parent.glob("sol-bridge/*.json")
        integer = "0 を整数のまま返す"
        correction = ("note", "--kind", "constraint", "--text", integer)
        marker.chmod(0o400)
        try:
            failure = self.change(*correction, expect=1)
        finally:
            marker.chmod(0o600)
        self.assertEqual(failure["error"]["code"], "registration_read_only")
        self.assertIn("古い計画で進まず", failure["next"])
        self.assertIn("show", failure["next"])
        current = self.call("status", self.cid)
        self.assertEqual((current["revision"], current["plan_valid"]), (revision, True))
        self.assertEqual(self.call("draft", self.cid)["data"]["task"]["constraints"], TASK["constraints"])
        self.change(*correction)
        self.assertFalse(self.call("status", self.cid)["plan_valid"])
        self.assertEqual(self.call("draft", self.cid)["data"]["task"]["constraints"],
                         [*TASK["constraints"], integer])
        self.assertFalse((self.tools / "calls").exists())
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_holdout_catches_a_public_pass(self):
        self.start()
        self.plan()
        # A correction adds a condition. Dropping the existing default would change the request.
        integer = "0 を整数のまま返す"
        self.change("note", "--kind", "constraint", "--text", integer, "--human-ref", "fixture-correction")
        conditions = [*TASK["constraints"], integer]
        self.assertEqual(self.call("draft", self.cid)["data"]["task"]["constraints"], conditions)
        zero, control, independent = TASK["checks"]
        typed = dict(independent, covers=[integer])
        dropped = dict(TASK, constraints=[integer], checks=[zero, typed])
        self.change("plan", "--task", "-", body=dropped, expect=2)
        task = dict(TASK, constraints=conditions, checks=[zero, control, typed])
        self.pid = self.change("plan", "--task", "-", body=task)["plan_id"]
        (self.tools / "wrong").touch()
        failed = self.effect("run", "--plan", self.pid, expect=1)
        self.assertEqual(failed["operation"]["holdout_failures"], 1)
        current = self.call("status", self.cid, "--request-id", "run")
        self.assertEqual(current["operation"]["status"], "failed")
        self.assertNotEqual(current["verification"]["status"], "passed")
        view = self.call("resume", self.cid, "--json")
        self.assertEqual(view["operation"]["status"], "failed")
        self.assertEqual([r["text"] for r in view["details"]["conditions"] if r["kind"] == "constraint"], conditions)
        self.assertGreater(view["details"]["phases"]["holdout"]["failed"], 0)
        self.assertFalse(view["details"]["artifact_available"])
        self.assertEqual(fingerprint(self.repo), self.original)

    def test_reflect_mixed_cases_and_replay_without_writes(self):
        self.start()
        (self.tools / "hook").write_text(str(HARNESS))
        request = ["study", self.cid, "--revision", self.rev, "--request-id", "study", "--question", "確認"]
        self.effect("study", "--question", "確認")
        self.assertTrue(self.call(*request)["replayed"])
        (self.tools / "hook").unlink()
        self.plan()
        self.rid = self.effect("run", "--plan", self.pid)["run_id"]
        self.effect("review", "--run", self.rid)
        consent = self.consent(self.call(*self.apply_args(), expect=3))
        self.call(*self.apply_args(), "--approval", "-", body=consent)
        (self.repo / "amount.py").write_text(SOURCE)
        first = self.cid
        self.start()
        self.plan()
        (self.tools / "wrong").touch()
        failed = self.effect("run", "--plan", self.pid, "--attempts", "2", expect=1)
        self.assertEqual(failed["operation"]["attempt_count"], 2)
        second = self.cid
        self.start()
        self.gate()
        cmd = ["study", self.cid, "--revision", self.rev, "--request-id", "stop1", "--question", "調査"]
        p = self.launch(cmd, self.consent(self.call(*cmd, expect=3)))
        p.terminate()
        p.communicate(timeout=10)
        self.assertEqual(p.returncode, 130)
        self.assertEqual(self.call("status", self.cid)["operation"]["status"], "interrupted")
        counts = [self.call("history", c)["data"]["total"] for c in (first, second, self.cid)]
        before = [fingerprint(tree) for tree in (self.repo, self.state, self.home)]
        script = BRIDGE.parents[2] / "harness-reflect/scripts/summarize.sh"
        raw = subprocess.check_output(["bash", script, "30", "--sol"], env=self.env, cwd=self.repo,
                                      text=True, timeout=30)
        report = json.loads(raw)
        sol = report["sol"]
        self.assertEqual(sol["operations"], sum(counts))
        self.assertEqual((sol["cases_active"], sol["runs"]), (3, 2))
        self.assertEqual(sol["first_attempt_pass"]["ratio"], 0.5)
        self.assertEqual(sol["run_retry"]["ratio"], 0.5)
        self.assertEqual(sol["interrupted_cases"]["numerator"], 1)
        self.assertEqual(sol["by_stage"]["run"]["model_calls"], 3)
        self.assertEqual(sol["by_stage"]["run"]["tokens_shown"], 300)
        self.assertEqual(sol["by_stage"]["run"]["holdout_failures"], failed["operation"]["holdout_failures"])
        self.assertEqual(sol["by_stage"]["run"]["retry_tokens_shown"], 100)
        self.assertEqual(sol["by_stage"]["run"]["retry_calls"], 1)
        self.assertIsNone(sol["by_stage"]["study"]["tokens_shown"])
        self.assertEqual(sol["current_checks"]["holdout_failure"]["numerator"], 1)
        self.assertEqual(sol["current_checks"]["holdout_failure"]["denominator"], 2)
        self.assertEqual(sol["project"]["outcomes"], {"passed": 1})
        self.assertEqual(report["hooks"]["by_role"], {"sol_worker": 7})
        self.assertEqual(report["hooks"]["blocks_by_role"], {"sol_worker": 2})
        for private in (first, second, self.cid, self.rid, str(self.repo), "test-child", "amount.py",
                        "fixture-approved", "FALSE_LEAD", "independent"):
            self.assertNotIn(private, raw)
        self.assertEqual(before, [fingerprint(tree) for tree in (self.repo, self.state, self.home)])
        self.assertEqual(len((self.tools / "calls").read_text().splitlines()), 6)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sol", type=Path, required=True)
    parser.add_argument("--bridge", type=Path, default=BRIDGE, help="source or installed skill entry point")
    args, tests = parser.parse_known_args()
    SOL = args.sol.resolve(strict=True)
    BRIDGE = args.bridge.resolve(strict=True)
    if (BRIDGE.parents[4] / ".codex-plugin/plugin.json").is_file():
        HARNESS = BRIDGE.parents[4] / "bin/harness"
    unittest.main(argv=[sys.argv[0], *tests], verbosity=2)
