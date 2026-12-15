#!/usr/bin/env python3
"""Boundary tests without an installed Sol, model, credentials or network."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "codex/skills/sol/scripts/bridge.py"
CAPS = {
    "schema_version": 1, "command": "capabilities", "outcome": "succeeded", "status": "ready",
    "project_id": None, "case_id": None, "revision": None, "plan_id": None, "run_id": None,
    "error": None, "operation": None, "approval": {"required": False}, "next_actions": [],
    "replayed": False, "data": {
        "commands": "capabilities list create status show history scope refresh study compare note confirm decide reject withdraw draft plan run verify review checks artifacts".split(),
        "model": "gpt-6.2-sol", "max_attempts": 3, "diff_limit": 12000, "schema_versions": [1],
        "approval_actions": ["study", "compare", "run", "verify", "review"],
        "features": ["revision", "holdout", "replay", "local_history", "idempotency"],
    },
}
STUB = '''#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,os,sys
folder = Path(__file__).parent
assert "SOL_BRIDGE_DIR" not in os.environ
assert sys.argv[1] == "case"
expected = folder / "expected-project"
if expected.exists():
    assert Path.cwd() == Path(expected.read_text())
    assert sys.argv[sys.argv.index("--repo") + 1] == expected.read_text()
action = sys.argv[2]
with (folder/"log").open("a") as f:
    print(action, file=f)
if action == "capabilities":
    sys.stdout.buffer.write((folder/"response").read_bytes())
    sys.exit(int((folder/"code").read_text()))
reply = json.loads((folder/"base").read_bytes())
root = Path.cwd()
meta = root.stat()
project = hashlib.sha256(json.dumps([os.fsencode(root).hex(), meta.st_dev, meta.st_ino]).encode()).hexdigest()
reply.update(command=action, project_id=project, data={"total":0, "cases":[]})
if action == "list" and (folder/"list-error").exists():
    reply["data"] = dict(total=1, cases=[dict(case_id="case-a", error=(folder/"list-error").read_text())])
if (folder/"other").exists():
    reply["project_id"] = "b"*64
if (folder/"missing-data").exists():
    reply["data"] = {}
print(json.dumps(reply))
'''


class Protocol(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "作業 先"
        self.repo.mkdir()
        self.home = self.root / "home"
        self.home.mkdir()
        self.sol = self.root / "sol"
        self.sol.write_text(STUB)
        self.sol.chmod(0o755)
        self.response = self.root / "response"
        self.response.write_text(json.dumps(CAPS))
        (self.root / "base").write_text(json.dumps(CAPS))
        (self.root / "code").write_text("0")
        self.env = dict(HOME=str(self.home), PATH=os.environ["PATH"], CODEX_HOME=str(self.home / ".codex"))
        self.config = self.home / ".codex"
        self.config.mkdir()
        self.env["CODEX_HARNESS_BIN"] = str(Path(os.environ.get("CODEX_HARNESS_BIN",
                                                               ROOT / "target/debug/codex-harness")).resolve())
        shutil.copyfile(ROOT / "codex/harness-policy.toml", self.config / "harness-policy.toml")
        for name in ["AGENTS.md", "config.toml"]:
            (self.config / name).write_text("preserve")

    def cli(self, *args, exit=0, env=None, cwd=None, body=None):
        res = subprocess.run([sys.executable, "-I", "-B", BRIDGE, *args],
                             cwd=cwd or self.repo, env=env or self.env, input=json.dumps(body) if body is not None else "", text=True,
                             capture_output=True, timeout=15)
        self.assertEqual(res.returncode, exit, res.stdout[:500] + res.stderr[:200])
        self.assertNotIn("SENSITIVE_TEST", res.stderr + res.stdout)
        return json.loads(res.stdout)

    def test_registered_workspace_selects_only_its_declared_checkout(self):
        product = self.repo / "製品 app"
        for directory in [self.repo, product, self.repo / "other"]:
            subprocess.run(["git", "init", "-q", "-b", "feat/test", directory],
                           env=self.env, check=True, timeout=5)
        (self.root / "expected-project").write_text(str(product))
        profile = self.repo / ".codex-harness-profile"
        profile.write_text("profile=legacy\nproject_rel=製品 app\n")
        passive = self.cli("doctor", "--read-only", env=dict(self.env, PATH=""))
        self.assertEqual(passive["project_rel"], product.name)
        self.assertFalse((self.root / "log").exists())
        settings = self.cli("enable", "--bin", self.sol)
        self.assertEqual(settings["project_rel"], product.name)
        self.assertEqual(settings["verify"], "verify.sh")
        self.assertTrue(self.cli("doctor")["enabled"])
        self.assertEqual(self.cli("list")["data"]["total"], 0)
        self.assertEqual(self.cli("list", cwd=product, exit=1)["error"]["code"], "not_enabled")
        self.assertEqual([p.name for p in product.iterdir()], [".git"])
        calls = (self.root / "log").read_bytes()
        (product / ".sol-worker").touch()
        self.assertEqual(self.cli("list", exit=1)["error"]["code"], "recursive_call")
        (product / ".sol-worker").unlink()
        for text in ["project_rel=other", "project_rel=製品 app"]:
            profile.write_text(text)
            self.assertEqual(self.cli("list", exit=1)["error"]["code"], "layout_changed")
        profile.unlink()
        self.assertEqual(self.cli("list", exit=1)["error"]["code"], "layout_changed")
        (self.repo / "alias").symlink_to(product)
        for text in ["project_rel=alias", "project_rel=missing", "project_rel=other\nproject_rel=製品 app"]:
            profile.write_text(text)
            self.assertEqual(self.cli("list", exit=1)["error"]["code"], "invalid_layout")
        self.assertEqual((self.root / "log").read_bytes(), calls)
        self.assertFalse(self.cli("disable")["enabled"])

    def test_parent_tools_work_but_product_cannot_supply_the_layout_resolver(self):
        product = self.repo / "checkout"
        subprocess.run(["git", "init", "-q", "-b", "feat/test", product],
                       env=self.env, check=True, timeout=5)
        (self.repo / ".codex-harness-profile").write_text("project_rel=checkout\n")
        (self.root / "expected-project").write_text(str(product))
        tools = self.repo / "tools"
        tools.mkdir()
        for name, binary in [("harness", self.env["CODEX_HARNESS_BIN"]), ("sol", self.sol)]:
            program = tools / name
            program.write_text("#!/bin/sh\nexec " + shlex.quote(str(binary)) + ' "$@"\n')
            program.chmod(0o755)
        env = dict(self.env, CODEX_HARNESS_BIN=str(tools / "harness"))
        self.assertTrue(self.cli("enable", "--bin", tools / "sol", env=env)["enabled"])
        self.assertEqual(self.cli("list", env=env)["data"]["total"], 0)
        self.assertEqual([p.name for p in product.iterdir()], [".git"])
        unsafe = product / "resolver"
        unsafe.write_text("#!/bin/sh\ntouch resolver-ran\nexit 1\n")
        unsafe.chmod(0o755)
        env = dict(self.env, CODEX_HARNESS_BIN=str(unsafe))
        self.assertEqual(self.cli("list", env=env, exit=1)["error"]["code"], "guard_changed")
        self.cli("disable")
        result = self.cli("doctor", "--bin", tools / "sol", env=env, exit=1)
        self.assertEqual(result["error"]["code"], "harness_unavailable")
        self.assertFalse((self.repo / "resolver-ran").exists())
        self.assertFalse((product / "resolver-ran").exists())

    def test_private_workspace_registration_detects_replaced_checkout_and_disables_with_broken_profile(self):
        env = dict(self.env, SOL_BRIDGE_DIR=str(self.root / "private"))
        profile = self.repo / ".codex-harness-profile"
        product = self.repo / "product"
        profile.write_text("project_rel=product\n")
        subprocess.run(["git", "init", "-q", "-b", "codex/test", product], env=env, check=True, timeout=5)
        configured = self.cli("enable", "--bin", self.sol, env=env)
        self.assertEqual(configured["runtime"]["full_check"], "unavailable")
        self.assertTrue(self.cli("doctor", "--read-only", env=env)["enabled"])
        self.assertEqual(self.cli("doctor", "--harness-root", self.root, env=env, exit=2)["error"]["code"],
                         "invalid_harness_root")
        log = (self.root / "log").read_bytes()
        saved = product.rename(self.repo / "previous")
        subprocess.run(["git", "init", "-q", "-b", "codex/test", product], env=env, check=True, timeout=5)
        self.assertEqual(self.cli("list", env=env, exit=1)["error"]["code"], "wrong_project")
        product.rename(self.repo / "replacement")
        saved.rename(product)
        profile.write_text("project_rel=removed\n")
        self.assertEqual(self.cli("list", env=env, exit=1)["error"]["code"], "invalid_layout")
        self.assertFalse(self.cli("disable", env=env)["enabled"])
        self.assertEqual((self.root / "log").read_bytes(), log)

    def test_opt_in_and_missing(self):
        self.cli("doctor", "--bin", self.root / "missing", exit=1)
        self.assertFalse(self.cli("doctor", "--bin", self.sol)["enabled"])
        self.cli("list", exit=1)
        self.cli("enable", "--bin", self.sol)
        self.assertTrue(self.cli("doctor")["enabled"])
        self.assertEqual(self.cli("list")["data"]["total"], 0)
        (self.root / "other").touch()
        self.cli("list", exit=1)
        self.sol.rename(self.root / "moved")
        self.cli("list", exit=1)
        self.cli("disable")
        self.cli("list", exit=1)
        for name in ["AGENTS.md", "config.toml"]:
            self.assertEqual((self.config / name).read_text(), "preserve")
        self.assertEqual(list(self.repo.iterdir()), [])

    def track(self, n, *, exit=0, **body):
        return self.cli("track", "search", "--revision", str(n), body=body, exit=exit)

    def board(self, *args, **kwargs):
        return self.cli("dashboard", "search", "--work", "--json", *args, **kwargs)

    def test_progress_is_optional_incremental_and_never_self_certifies(self):
        self.cli("enable", "--bin", self.sol)
        self.assertEqual(self.cli("works")["works"], [])
        folder = self.config / "sol-bridge"
        self.assertEqual(len(list(folder.iterdir())), 1)
        first = self.track(0, goal="検索", constraints=["個人情報を返さない"], decisions=["部分一致"],
                           steps=[dict(id="a", name="要件", check="境界値を明記", state="running"),
                                  dict(id="b", name="設計", check="仕様を照合", after=["a"]),
                                  dict(id="c", name="画面", check="空入力を確認", after=["b"], state="draft")])
        self.assertEqual(first["revision"], 1)
        self.assertEqual(self.cli("works")["works"][0]["id"], "search")
        self.assertEqual(self.board("--since", first["cursor"])["steps"], [])
        self.assertEqual(self.board("--step", "b")["steps"][0]["state"], "blocked")
        self.track(1, steps=[dict(id="b", state="done", proof="before-a")], exit=4)
        self.track(1, steps=[dict(id="a", state="done")], exit=2)
        second = self.track(1, steps=[dict(id="a", state="done", proof="requirements-1")])
        self.assertEqual(self.track(1, decisions=["上書き"], exit=4)["error"]["code"], "work_conflict")
        self.assertEqual([s["id"] for s in self.board("--since", first["cursor"])["steps"]], ["a", "b"])
        self.assertEqual(self.board("--since", second["cursor"])["steps"], [])
        self.assertTrue(self.board("--since", "lost")["reset"])
        self.track(2, steps=[dict(id="b", state="done", proof="decision-1"), dict(id="c", state="skipped")])
        self.track(3, finish="model-claim", exit=4)
        self.assertEqual(self.board()["status"], "unverified")
        self.assertEqual((self.board()["done"], self.board()["total"]), (2, 2))
        updated = self.track(3, steps=[dict(id="a", check="制約を更新")])
        self.assertEqual(set(updated["invalidated"]), {"a", "b"})
        self.assertEqual(self.board()["done"], 0)
        self.track(4, remove=["a"], exit=2)
        self.track(4, steps=[dict(id="a", after=["b"])], exit=2)
        self.track(4, remove=["c"], steps=[dict(id="d", name="確認", check="再現", state="decision")])
        view = self.cli("resume", "search", "--work", "--json")
        self.assertEqual(view["constraints"], ["個人情報を返さない"])
        self.assertEqual(view["decisions"], ["部分一致"])
        self.assertEqual(view["counts"]["decision"], 1)
        self.assertEqual(list(self.repo.iterdir()), [])
        self.assertFalse(set((self.root / "log").read_text().splitlines()) - {"capabilities", "list"})

    def test_bad_work_and_sensitive_or_executable_content_never_become_progress(self):
        self.cli("enable", "--bin", self.sol)
        step = dict(id="a", name="仕様", check="根拠を確認")
        for bad in [dict(name="bad\x1b[0m"), dict(check="A\u202eB"), dict(name="X\nY"),
                    dict(id="../other"), dict(command=["touch", "unexpected"]),
                    dict(kind="study", state="done", proof="claim")]:
            self.track(0, goal="調査", steps=[step | bad], exit=2)
        self.track(0, goal="調査", steps=[step, step], exit=2)
        self.track(0, goal="sk-" + "Z" * 30, steps=[step], exit=2)
        self.assertEqual(self.cli("works")["works"], [])
        self.track(0, goal="調査", steps=[step])
        path, = (self.config / "sol-bridge").glob("work-*.json")
        self.assertEqual(path.stat().st_mode & 0o077, 0)
        before = path.read_bytes()
        self.board("--summary")
        self.assertEqual(before, path.read_bytes())
        path.write_bytes(before.replace(b'"pending"', b'"done"'))
        self.assertEqual(self.board(exit=1)["status"], "unknown")
        path.write_bytes(b"{")
        self.assertEqual(self.board(exit=1)["status"], "unknown")
        path.unlink()
        path.symlink_to(self.config / "AGENTS.md")
        self.assertEqual(self.board(exit=1)["status"], "unknown")
        self.assertEqual((self.config / "AGENTS.md").read_text(), "preserve")
        self.assertEqual(list(self.repo.iterdir()), [])

    def test_lost_or_invalid_delta_cannot_inject_display_text(self):
        import hashlib
        self.cli("enable", "--bin", self.sol)
        start = self.track(0, goal="調査", steps=[dict(id="a", name="仕様", check="確認")])
        self.track(1, steps=[dict(id="a", state="running")])
        file, = (self.config / "sol-bridge").glob("work-*.json")
        original = json.loads(file.read_bytes())
        def replace(row):
            del row["checksum"]
            row["checksum"] = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()
            file.write_text(json.dumps(row))
        replace(original | {"finish": "bad\x1b[1m"})
        self.assertEqual(self.cli("resume", "search", "--work", "--json", exit=1)["status"], "unknown")
        original["mark"]["delta"]["\x1b[2J"] = "f" * 24
        replace(original)
        changed = self.board("--since", start["cursor"])
        self.assertTrue(changed["reset"])
        self.assertNotIn("removed", changed)
        self.assertEqual(changed["steps"][0]["state"], "running")

    def test_long_work_changes_recovery_and_important_exceptions(self):
        self.cli("enable", "--bin", self.sol)
        steps = [dict(id=f"s{i}", name=f"工程{i}", check="正常な対照を確認",
                      state="done", proof=f"result-{i}") for i in range(100)]
        before = self.track(0, goal="長期", steps=steps)
        updated = self.track(1, steps=[dict(id="s81", state="approval"), dict(id="s99", state="failed")])
        delta = self.board("--since", before["cursor"])
        self.assertEqual([r["id"] for r in delta["steps"]], ["s81", "s99"])
        self.assertEqual(delta["counts"], {"done": 98, "approval": 1, "failed": 1})
        idle = self.board("--since", updated["cursor"])
        self.assertEqual(idle["steps"], [])
        self.assertEqual(idle["counts"], delta["counts"])
        self.assertLess(len(json.dumps(idle)), 500)
        self.assertEqual(len(self.board("--since", "another-session")["steps"]), 100)
        recovered = self.cli("resume", "search", "--work", "--json")
        self.assertEqual({r["id"] for r in recovered["steps"]}, {"s81", "s99"})
        self.assertNotIn("result-41", str(recovered))
        self.assertNotIn("result-41", str(self.board("--step", "s81")))
        self.assertEqual(len(self.board("--summary")["steps"]), 100)
        self.track(2, remove=["s99"], steps=[dict(id="s81", state="interrupted")])
        split = self.board("--since", updated["cursor"])
        self.assertEqual(split["removed"], ["s99"])
        self.assertEqual(split["total"], 99)
        self.assertTrue(self.board("--since", before["cursor"])["reset"])
        self.cli("disable")
        self.assertEqual(self.board(exit=1)["error"]["code"], "not_enabled")
        self.cli("enable", "--bin", self.sol)
        self.assertEqual(self.board()["counts"]["interrupted"], 1)

    def test_concurrent_work_edits_and_root_isolation(self):
        from concurrent.futures import ThreadPoolExecutor
        self.cli("enable", "--bin", self.sol)
        self.track(0, goal="調査", steps=[dict(id="a", name="現状", check="根拠を明示")])
        def update(value):
            return subprocess.run([sys.executable, "-IB", BRIDGE, "track", "search", "--revision", "1"],
                                  cwd=self.repo, env=self.env, input=json.dumps({"decisions": [value]}),
                                  capture_output=True, text=True, timeout=15)
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(update, ("A", "B")))
        self.assertEqual(sorted(p.returncode for p in replies), [0, 4])
        winner = "A" if replies[0].returncode == 0 else "B"
        self.assertEqual(self.cli("resume", "search", "--work", "--json")["decisions"], [winner])
        self.assertEqual(self.board()["revision"], 2)
        self.cli("track", "another", "--revision", "0",
                 body=dict(goal="分離", steps=[dict(id="a", name="現状", check="根拠")]))
        first = self.cli("works", "--limit", "1")
        self.assertEqual(first["total"], 2)
        second = self.cli("works", "--limit", "1", "--offset", "1")
        self.assertEqual({p["works"][0]["id"] for p in (first, second)}, {"search", "another"})
        self.cli("works", "--limit", "0", exit=2)
        sibling = self.root / "other-project"
        sibling.mkdir()
        self.cli("enable", "--bin", self.sol, cwd=sibling)
        self.assertEqual(self.cli("works", cwd=sibling)["works"], [])
        self.assertEqual(self.board(cwd=sibling, exit=1)["status"], "unknown")
        self.board("--step", "missing", exit=2)
        self.board("--step", "a", "--summary", exit=2)
        self.board("--approval", "-", exit=2)
        self.board("--since", "bad\nvalue", exit=2)

    def test_read_only_views_never_probe_a_writable_temporary_directory(self):
        self.cli("enable", "--bin", self.sol)
        self.track(0, goal="確認", steps=[dict(id="a", name="調査", check="引用")])
        probe = """import runpy, sys, tempfile
def denied():
    raise FileNotFoundError("no writable temporary directory")
tempfile.gettempdir = denied
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")"""
        for command in (["works"], ["dashboard", "search", "--work"], ["resume", "search", "--work"]):
            p = subprocess.run([sys.executable, "-IB", "-c", probe, BRIDGE, *command], cwd=self.repo,
                               env=self.env, input="", text=True, capture_output=True, timeout=15)
            self.assertEqual(p.returncode, 0, p.stdout[:250])
        # A bad inherited hint can be replaced even in read-only mode. Explicit scratch stays strict.
        self.board(env=dict(self.env, TMPDIR=str(self.repo)))
        bad = self.cli("doctor", env=dict(self.env, SOL_TMPDIR=str(self.repo)), exit=1)
        self.assertEqual(bad["error"]["code"], "unsafe_tmpdir")
        self.cli("track", "example", exit=2)
        self.assertEqual(list(self.repo.iterdir()), [])

    def test_git_managed_home_has_a_private_registration_override(self):
        (self.home / ".git").mkdir()
        private = self.root / "個人用 SENSITIVE_TEST"
        state = self.root / "state"
        env = dict(self.env, SOL_STATE_DIR=str(state))
        for args in (["doctor", "--read-only"], ["doctor", "--bin", self.sol], ["list"]):
            blocked = self.cli(*args, env=env, exit=1)
            self.assertEqual(blocked["error"]["code"], "unsafe_home")
            self.assertEqual(blocked["reason"], "git_managed")
            self.assertIn("SOL_BRIDGE_DIR", blocked["next"])
        self.assertFalse((self.root / "log").exists())
        env["SOL_BRIDGE_DIR"] = str(private)
        view = self.cli("doctor", "--read-only", env=env)
        self.assertFalse(view["enabled"])
        self.assertEqual(view["runtime"]["registration_source"], "explicit")
        self.assertFalse(private.exists() or state.exists())
        result = self.cli("enable", "--bin", self.sol, env=env)
        self.assertEqual(result["runtime"]["registration_source"], "explicit")
        self.assertEqual(result["runtime"]["installation"], "global")
        self.assertEqual(private.stat().st_mode & 0o777, 0o700)
        self.assertFalse((self.config / "sol-bridge").exists())
        marker, = private.glob("*.json")
        before = marker.read_bytes()
        # A new shell needs only the selected registration path. No state, binary or PATH override.
        again = dict(self.env, SOL_BRIDGE_DIR=str(private), PATH=".:")
        self.assertEqual(self.cli("list", env=again)["data"]["total"], 0)
        self.assertTrue(self.cli("doctor", "--read-only", env=again)["enabled"])
        self.assertEqual(marker.read_bytes(), before)
        other = self.root / "other"
        for key, code in (("CODEX_HOME", "home_changed"), ("SOL_STATE_DIR", "state_changed")):
            for args in (["list"], ["doctor", "--read-only"]):
                self.assertEqual(self.cli(*args, env=dict(again, **{key: str(other)}), exit=1)["error"]["code"], code)
        self.assertFalse(other.exists())
        self.cli("disable", env=again)
        self.assertFalse(marker.exists())

    def test_read_only_diagnosis_has_no_writes_or_child_processes(self):
        self.cli("enable", "--bin", self.sol)
        guard = """import os, runpy, sys
def audit(event, args):
    if event == 'open':
        if args[2] & (os.O_CREAT | os.O_RDWR | os.O_WRONLY | os.O_TRUNC | os.O_APPEND):
            raise AssertionError(event)
    if event in ('os.mkdir', 'os.remove', 'os.rename', 'os.chmod', 'os.system', 'subprocess.Popen',
                 'os.exec', 'os.posix_spawn', 'tempfile.mkdtemp', 'socket.connect'):
        raise AssertionError(event)
sys.addaudithook(audit)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
"""
        log = (self.root / "log").read_bytes()
        env = dict(self.env, SOL_TMPDIR=str(self.repo), PATH="")
        p = subprocess.run([sys.executable, "-IB", "-c", guard, BRIDGE, "doctor", "--read-only"],
                           cwd=self.repo, env=env, text=True, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 0, p.stdout[:300] + p.stderr[:300])
        result = json.loads(p.stdout)
        self.assertTrue(result["read_only"] and result["enabled"])
        self.assertEqual(result["runtime"]["storage"], "untested")
        self.assertEqual(result["runtime"]["sol_probe"], "untested")
        self.assertEqual(result["runtime"]["temporary"], "unavailable")
        self.assertEqual(result["runtime"]["sol_binary"], "found")
        self.assertNotIn(str(self.root), p.stdout + p.stderr)
        self.sol.rename(self.root / "offline")
        missing = self.cli("doctor", "--read-only")
        self.assertEqual(missing["runtime"]["sol_binary"], "unavailable")
        self.assertIn("Sol", missing["next"])
        # The outer check is also an inspection only. Even git must not run.
        (self.repo / ".git").mkdir()
        (self.root / ".codex-harness-profile").write_text(f"profile=legacy\nproject_rel={self.repo.name}\n")
        verifier = self.root / "verify.sh"
        verifier.write_text('#!/bin/sh\ntest "$1" = --full && touch ran\n')
        verifier.chmod(0o700)
        env["SOL_BRIDGE_DIR"] = str(self.root / "new-private")
        p = subprocess.run([sys.executable, "-IB", "-c", guard, BRIDGE, "doctor", "--read-only",
                            "--harness-root", self.root], cwd=self.repo, env=env, text=True, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, 0, p.stdout[:300] + p.stderr[:300])
        runtime = json.loads(p.stdout)["runtime"]
        self.assertEqual(runtime["full_check"], "outer")
        self.assertEqual(runtime["full_check_execution"], "untested")
        self.assertEqual(runtime["git"], "untested")
        self.assertFalse((self.root / "new-private").exists() or (self.root / "ran").exists())
        self.assertNotIn(str(self.root), p.stdout + p.stderr)
        verifier.write_text('#!/usr/bin/env bash\ntest "$1" = --full && touch ran\n')
        report = self.cli("doctor", "--read-only", "--harness-root", self.root, env=env)
        self.assertEqual(report["runtime"]["full_check"], "unconfirmed")
        self.assertIn("PATH", report["next"])
        self.cli("doctor", "--read-only", "--sandbox", exit=2)
        self.assertEqual((self.root / "log").read_bytes(), log)

    def test_read_only_checks_storage_and_registration_before_starting_any_program(self):
        (self.home / ".git").mkdir()
        env = dict(self.env, SOL_BRIDGE_DIR=str(self.root / "private"))
        for state in (None, str(self.repo / "cases"), "relative"):
            selected = dict(env, SOL_STATE_DIR=state) if state else env
            refused = self.cli("doctor", "--read-only", env=selected, exit=1)
            self.assertEqual(refused["error"]["code"], "unsafe_state")
            self.assertIn("SOL_STATE_DIR", refused["next"])
        self.assertFalse((self.root / "private").exists())
        self.assertFalse((self.root / "log").exists())
        env["SOL_STATE_DIR"] = str(self.root / "cases")
        self.cli("enable", "--bin", self.sol, env=env)
        before = (self.root / "log").read_bytes()
        marker, = (self.root / "private").glob("*.json")
        original = json.loads(marker.read_bytes())
        for fields, code in [({"project_id": "b" * 64}, "wrong_project"),
                             ({"binary": "relative"}, "invalid_config"), ({"version": True}, "invalid_config"),
                             ({"anchor": "b" * 64}, "state_changed")]:
            marker.write_text(json.dumps(original | fields))
            for args in (["list"], ["doctor", "--read-only"], ["disable"]):
                result = self.cli(*args, env=env, exit=1)
                self.assertEqual(result["error"]["code"], code)
                self.assertTrue(marker.exists())
        self.assertEqual(before, (self.root / "log").read_bytes())

    def test_outer_test_snapshot_ignores_python_cache_but_binds_inputs(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from acceptance import Stop, outer_tests
        tests = self.repo / "harness-tests"
        suite = tests / "suite"
        suite.mkdir(parents=True)
        helper = suite / "helper.py"
        helper.write_text("RESULT = 42\n")
        initial = outer_tests(tests)
        cache = suite / "__pycache__"
        cache.mkdir()
        bytecode = cache / "helper.cpython-312.pyc"
        bytecode.write_bytes(b"generated")
        self.assertEqual(outer_tests(tests), initial)
        bytecode.write_bytes(b"regenerated")
        self.assertEqual(outer_tests(tests), initial)
        helper.write_text("RESULT = 100\n")
        self.assertNotEqual(outer_tests(tests), initial)
        changed = outer_tests(tests)
        (suite / "fixture.json").write_text("{}")
        self.assertNotEqual(outer_tests(tests), changed)
        changed = outer_tests(tests)
        (cache / "input.py").write_text("value = 1\n")
        self.assertNotEqual(outer_tests(tests), changed)
        (tests / "__pycache__").symlink_to(cache, target_is_directory=True)
        with self.assertRaisesRegex(Stop, "unsafe_checks"):
            outer_tests(tests)

    def test_outer_full_dispatch_requires_an_explicit_positive_branch(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from acceptance import outer_dispatch
        scaffold = (ROOT / "templates/project-codex/.codex/verify.sh").read_bytes()
        self.assertFalse(outer_dispatch(scaffold))
        self.assertTrue(outer_dispatch(scaffold.replace(b"unconfigured --full", b"run_suite")))
        for line in (b'test "$1" = --full && run_suite', b'[ "$1" = "--full" ] || exit 2\nrun_suite',
                     b'case "$1" in\n--fast) fast ;;\n--full) run_suite ;;\nesac'):
            self.assertTrue(outer_dispatch(b"#!/bin/sh\nset -eu\n" + line + b"\n"), line)
        for line in (b'# --full\nrun_suite', b'echo --full', b'test "$#" = 0 || exit 2\nrun_suite',
                     b'test "$1" != --full && run_suite', b'test "$1" = --full && exit 2',
                     b'case "$1" in\n--full) exit 2 ;;\nesac', b'case "$1" in\n--fast) fast ;;\nesac',
                     b'case "$1" in\n--full) run_suite ;;', b'test "$1" = --full\nrun_suite',
                     b'cat <<END\ntest "$1" = --full && run_suite\nEND', b'test "$1" = --full && # pending'):
            self.assertFalse(outer_dispatch(b"#!/bin/sh\n" + line + b"\n"), line)

    def test_bad_explicit_location_never_falls_back_or_executes(self):
        self.cli("enable", "--bin", self.sol)
        private = self.config / "sol-bridge"
        link = self.root / "link"
        link.symlink_to(private)
        git = self.root / "dotfiles"
        git.mkdir()
        (git / ".git").symlink_to("absent")
        shared = self.root / "shared"
        shared.mkdir()
        shared.chmod(0o777)
        before = (self.root / "log").read_bytes()
        for directory, reason in (("", "relative"), ("relative", "relative"), (self.repo / "sub", "in_project"),
                                  (git / "records", "git_managed"), (link, "symlink")):
            env = dict(self.env, SOL_BRIDGE_DIR=str(directory))
            for args in (["list"], ["doctor", "--read-only"], ["disable"]):
                result = self.cli(*args, exit=1, env=env)
                self.assertEqual(result["error"]["code"], "unsafe_home", directory)
                self.assertEqual(result["reason"], reason)
        for directory in (shared, shared / "registration"):
            bad = self.cli("enable", "--bin", self.sol, exit=1, env=dict(self.env, SOL_BRIDGE_DIR=str(directory)))
            self.assertEqual(bad["error"]["code"], "unsafe_config")
        self.assertEqual(list(shared.iterdir()), [])
        self.assertEqual(before, (self.root / "log").read_bytes())
        self.assertEqual(self.cli("list")["data"]["total"], 0)

    def test_private_legacy_registration_survives_upgrade_without_rewriting_permissions(self):
        # v1 main() sets umask 077 before setup() creates this file with open("x").
        info = self.repo.stat()
        folder = self.config / "sol-bridge"
        folder.mkdir(mode=0o700)
        path = folder / f"{info.st_dev}-{info.st_ino}.json"
        import hashlib
        identity = hashlib.sha256(json.dumps([os.fsencode(self.repo).hex(), info.st_dev, info.st_ino]).encode()).hexdigest()
        previous = os.umask(0o077)
        try:
            with path.open("x", encoding="utf-8") as stream:
                json.dump(dict(version=1, binary=str(self.sol), state=str(self.root / "state"),
                               project_id=identity, timeout=900), stream)
        finally:
            os.umask(previous)
        original = path.read_bytes()
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.cli("list")["data"]["total"], 0)
        self.assertFalse(self.cli("doctor")["runtime"]["registration_bound"])
        self.assertEqual(path.read_bytes(), original)
        # A copy made with broader permissions needs an owner check, even for reads.
        path.chmod(0o644)
        before = (self.root / "log").read_bytes()
        result = self.cli("list", exit=1)
        self.assertEqual(result["error"]["code"], "unsafe_config")
        self.assertIn("所有者", result["next"])
        self.assertEqual(self.board(exit=1)["next"], result["next"])
        self.assertEqual(self.cli("resume", "search", "--json", exit=1)["next"], result["next"])
        self.assertEqual(path.stat().st_mode & 0o777, 0o644)
        self.assertEqual((self.root / "log").read_bytes(), before)
        path.chmod(0o600)
        self.assertEqual(self.cli("list")["data"]["total"], 0)
        self.assertEqual(path.read_bytes(), original)

    def test_input_errors_are_distinct_from_unavailable_case_storage(self):
        self.cli("enable", "--bin", self.sol)
        for error, expected in [("environment", "environment"), ("storage_error", "storage_error"),
                                ("unknown", "storage_error")]:
            (self.root / "list-error").write_text(error)
            for args in (("doctor",), ("create", "--goal", "case")):
                result = self.cli(*args, exit=1)
                self.assertEqual(result["error"]["code"], expected)
                self.assertIn("権限", result["next"])
            self.assertNotIn("create", (self.root / "log").read_text().splitlines())
        (self.root / "list-error").unlink()
        self.assertEqual(self.cli("doctor")["runtime"]["cases_checked"], 0)

    def test_storage_failure_and_pinned_registration(self):
        state = self.root / "state"
        state.write_text("preserve")
        env = dict(self.env, SOL_STATE_DIR=str(state))
        for action in ("doctor", "enable"):
            failed = self.cli(action, "--bin", self.sol, env=env, exit=1)
            self.assertEqual(failed["error"]["code"], "storage_error")
        self.assertEqual(state.read_text(), "preserve")
        self.cli("list", exit=1)
        state.rename(self.root / "saved")
        enabled = self.cli("enable", "--bin", self.sol, env=env)
        self.assertEqual(enabled["runtime"]["sol_probe"], "unsupported")
        self.assertEqual(enabled["runtime"]["sandbox"], "untested")
        isolated = dict(HOME=self.env["HOME"], CODEX_HOME=self.env["CODEX_HOME"], PATH=".:")
        self.assertEqual(self.cli("list", env=isolated)["data"]["total"], 0)
        changed = dict(env, SOL_STATE_DIR=str(self.root / "replacement"))
        self.assertEqual(self.cli("list", env=changed, exit=1)["error"]["code"], "state_changed")
        self.assertFalse((self.root / "replacement").exists())
        marker, = (self.config / "sol-bridge").glob("*.json")
        marker.chmod(0o400)
        diagnosis = self.cli("doctor", env=env, exit=1)
        self.assertEqual(diagnosis["error"]["code"], "registration_read_only")
        self.assertNotIn("古い計画", diagnosis["next"])
        failed = self.cli("note", "case-a", "--kind", "constraint", "--text", "条件", "--revision", "1",
                          env=env, exit=1)
        self.assertEqual(failed["error"], diagnosis["error"])
        self.assertIn("古い計画で進まず", failed["next"])
        self.assertIn(diagnosis["next"], failed["next"])
        self.cli("list", env=env)
        marker.chmod(0o600)
        state.rename(self.root / "disconnected")
        self.assertEqual(self.cli("list", env=env, exit=1)["error"]["code"], "state_changed")
        self.cli("disable")
        self.assertFalse(state.exists())

    def test_no_relative_home_or_child_interpreter_from_project(self):
        self.cli("enable", "--bin", self.sol, env=dict(self.env, CODEX_HOME="."), exit=1)
        path = self.repo / "python3"
        path.write_text("#!/bin/sh\ntouch invoked\n")
        path.chmod(0o700)
        env = dict(self.env, PATH=str(self.repo) + ":.")
        refused = self.cli("doctor", "--bin", self.sol, env=env, exit=1)
        self.assertEqual(refused["error"]["code"], "python_unavailable")
        self.assertFalse((self.repo / "invoked").exists())

    def test_status_rechecks_once_and_never_replays_a_write(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from protocol import Client, Stop
        client = object.__new__(Client)
        calls = []

        def busy(action, case, *args, **options):
            calls.append(action)
            raise Stop("storage_error")

        client._call = busy
        for action in ("status", "create", "run", "verify", "study"):
            with self.assertRaises(Stop):
                client.call(action, "case-a")
        self.assertEqual(calls, ["status", "status", "create", "run", "verify", "study"])

    def test_status_recovers_the_same_request_only_for_transient_storage_errors(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from protocol import Client, Stop
        client = object.__new__(Client)
        args = ("status", "case-a", "--request-id", "req-1")
        result = {"status": "planned"}
        for reason in ("busy", "storage_error"):
            with patch.object(client, "_call", side_effect=[Stop(reason), result]) as query:
                self.assertIs(client.call(*args), result)
                self.assertEqual([call.args for call in query.call_args_list], [args, args])
        with patch.object(client, "_call", side_effect=Stop("environment")) as query:
            with self.assertRaisesRegex(Stop, "^environment$"):
                client.call(*args)
            query.assert_called_once_with(*args)

    def test_status_retry_cannot_extend_a_recovery_deadline(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from protocol import Client, Stop
        with patch.dict(os.environ, self.env):
            client = Client(self.sol, self.repo, self.home, timeout=900, probes=None)
        with patch("protocol.time.monotonic", return_value=10):
            reader = client.recovery_reader()
            for supplied, expected in [(None, 15), (20, 15), (12, 12)]:
                with patch("protocol.execute", side_effect=Stop("busy", 4)) as send:
                    with self.assertRaisesRegex(Stop, "^busy$"):
                        reader.call("status", "case-a", until=supplied)
                    self.assertEqual([call.kwargs["until"] for call in send.call_args_list], [expected, expected])
        self.assertEqual((self.root / "log").read_text().splitlines(), ["capabilities"])

    def test_dedicated_scratch_rejects_git_ancestors_and_explains_the_failed_retry(self):
        parent = self.root / "SENSITIVE_TEST"
        child = parent / "private"
        child.mkdir(parents=True, mode=0o700)
        marker = parent / ".git"
        env = dict(self.env, SOL_TMPDIR=str(child), TMPDIR=str(self.root))
        for kind in ("empty", "worktree", "dangling"):
            if kind == "empty":
                marker.mkdir()
            elif kind == "worktree":
                marker.write_text("gitdir: elsewhere\n")
            else:
                marker.symlink_to("nowhere")
            view = self.cli("doctor", "--read-only", env=env)
            self.assertEqual(view["runtime"]["temporary"], "unavailable")
            self.assertEqual(view["runtime"]["scratch_rejections"], {"SOL_TMPDIR": "git_managed"})
            self.assertIn(".git", view["next"])
            for action in ("doctor", "enable"):
                failed = self.cli(action, "--bin", self.sol, env=env, exit=1)
                self.assertEqual(failed["error"]["code"], "unsafe_tmpdir")
                self.assertEqual(failed["scratch_rejections"], {"SOL_TMPDIR": "git_managed"})
                self.assertIn(".git", failed["next"])
            self.assertFalse((self.root / "log").exists() or (self.config / "sol-bridge").exists())
            self.assertEqual(list(child.iterdir()), [])
            if kind == "empty":
                marker.rmdir()
            else:
                marker.unlink()
        good = self.cli("doctor", "--bin", self.sol, env=env)
        self.assertEqual(good["runtime"]["scratch_source"], "dedicated")
        self.assertEqual(good["runtime"]["temporary"], "ok")

    def test_dedicated_scratch_does_not_block_a_status_read_when_disconnected(self):
        scratch = self.root / "dedicated"
        scratch.mkdir(mode=0o700)
        env = dict(self.env, SOL_TMPDIR=str(scratch))
        self.cli("enable", "--bin", self.sol, env=env)
        scratch.rename(self.root / "offline")
        self.assertEqual(self.cli("list")["data"]["total"], 0)
        self.assertEqual(self.cli("doctor", exit=1)["error"]["code"], "unsafe_tmpdir")
        self.assertEqual(self.cli("create", "--goal", "case", exit=1)["error"]["code"], "unsafe_tmpdir")
        self.assertFalse(scratch.exists())

    def test_automatic_scratch_is_private_scoped_and_never_uses_an_unsafe_parent(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from protocol import Stop, temporary
        state = self.home / "missing" / "state"
        candidates = {"/tmp": self.repo, "/var/tmp": self.root / "missing", "state": state}
        with patch("protocol.scratch_candidates", return_value=candidates):
            with patch("protocol.tempfile.TemporaryDirectory", side_effect=AssertionError):
                parent, view = temporary(self.repo, state, None)
            self.assertEqual((parent, view["scratch_source"]), (self.home, "state"))
            with self.assertRaisesRegex(Stop, "^interrupted$"), ExitStack() as stack:
                first, _ = temporary(self.repo, state, None, probes=stack)
                second, _ = temporary(self.repo, state, None, probes=stack)
                self.assertNotEqual(first, second)
                self.assertEqual(first.parent, self.home)
                self.assertEqual(first.stat().st_mode & 0o777, 0o700)
                (first / "trial").write_text("isolated")
                raise Stop("interrupted", 130)
            self.assertFalse(first.exists() or second.exists() or state.parent.exists())
            for mode, reason in [(0o500, "not_writable"), (0o1777, "permissions")]:
                self.home.chmod(mode)
                try:
                    parent, view = temporary(self.repo, state, None)
                    self.assertIsNone(parent)
                    self.assertEqual(view["scratch_rejections"]["state"], reason)
                    with self.assertRaisesRegex(Stop, "^unsafe_tmpdir$") as caught, ExitStack() as stack:
                        temporary(self.repo, state, None, probes=stack)
                    self.assertEqual(caught.exception.output["scratch_rejections"], view["scratch_rejections"])
                    self.assertNotIn(str(self.root), str(caught.exception.output))
                finally:
                    self.home.chmod(0o700)
            self.assertFalse(state.parent.exists())

    def test_sol_scratch_probe_failure_is_distinct_from_bridge_selection(self):
        caps = json.loads(self.response.read_bytes())
        caps["data"]["features"].append("runtime_probe")
        caps["data"]["runtime"] = dict(temporary="unavailable", storage="ok", locks="ok", home="ok",
                                       git="ok", codex="ok", sandbox="untested", state_id=None)
        self.response.write_text(json.dumps(caps))
        env = dict(self.env, TMPDIR=str(self.root))
        failure = self.cli("doctor", "--bin", self.sol, env=env, exit=1)
        self.assertEqual(failure["error"]["code"], "unsafe_tmpdir")
        self.assertEqual(failure["reason"], "sol_probe")
        self.assertEqual(failure["scratch_source"], "inherited")
        self.assertEqual(failure["scratch_rejections"], {})
        self.assertIn("Sol", failure["next"])
        self.assertFalse((self.config / "sol-bridge").exists())

    def test_protocol_errors_no_activation(self):
        valid = json.dumps(CAPS)
        for raw in [valid[:-2], valid + "\n{}", "{}", "SENSITIVE_TEST", valid.replace(
                '"schema_version": 1', '"schema_version": 2'), valid.replace('"ready"', '"unknown"'),
                valid.replace('"schema_version": 1', '"schema_version": 2,"schema_version": 1'),
                valid.replace('"schema_version": 1', '"schema_version": true'),
                valid.replace('"idempotency"', '"missing"'), valid.replace('"holdout"', '"other"'),
                valid.replace('"gpt-6.2-sol"', '"unknown"'), valid.replace('"review"', '"not_review"')]:
            self.response.write_text(raw)
            self.cli("enable", "--bin", self.sol, exit=1)
        self.response.write_text(valid)
        (self.root / "code").write_text("1")
        self.cli("enable", "--bin", self.sol, exit=1)
        self.cli("list", exit=1)

    def test_subprocess_and_reentry(self):
        self.cli("enable", "--bin", self.sol)
        log = self.root / "log"
        before = log.read_bytes()
        for mark in [dict(SOL_ROLE="worker"), dict(SOL_DEPTH="1"), dict(SOL_PARENT_RUN_ID="op-a")]:
            self.cli("list", env=dict(self.env, **mark), exit=1)
        (self.root / ".sol-worker").touch()
        self.cli("list", exit=1)
        self.assertEqual(log.read_bytes(), before)
        self.assertEqual(list(self.repo.iterdir()), [])

    def test_mismatched_project_identity_cannot_publish_a_registration(self):
        (self.root / "other").touch()
        for command in ("doctor", "enable"):
            refusal = self.cli(command, "--bin", self.sol, exit=1)
            self.assertEqual(refusal["error"]["code"], "wrong_project")
        self.assertFalse((self.config / "sol-bridge").exists())

    def test_missing_list_cannot_bind_a_project(self):
        (self.root / "missing-data").touch()
        self.cli("enable", "--bin", self.sol, exit=1)
        self.cli("list", exit=1)

    def test_guard_cannot_be_replaced_by_checkout_and_rejects_protected_data(self):
        self.cli("enable", "--bin", self.sol)
        self.cli("scope", "case-a", "--revision", "1", "--read", "private.pem", exit=2)
        self.cli("create", "--goal", "sk-" + "Z" * 30, exit=2)
        self.cli("doctor", exit=1, env=dict(self.env, CODEX_HARNESS_BIN=str(self.repo / "program")))
        self.assertNotIn("scope", (self.root / "log").read_text())

    def test_no_project_executable_or_argument_forwarding(self):
        local = self.repo / "sol"
        shutil.copy2(self.sol, local)
        self.cli("enable", "--bin", local, exit=1)
        self.cli("enable", "--bin", self.sol)
        self.cli("list", "--repo", self.root, exit=2)
        self.cli("list", "--approval=approved.json", exit=2)
        self.cli("run", "case-1", "--revision", "1", "--revision", "2", exit=2)
        self.cli("run", "case-1", "--approval", "from-repo.json", exit=2)
        self.assertFalse((self.repo / "log").exists())

    def test_invalid_limits_and_an_unregistered_binary(self):
        for flag, value in [("--jobs","3"), ("--jobs","0"), ("--budget","0"), ("--run-limit","-1")]:
            self.cli("enable", "--bin", self.sol, flag, value, exit=2)
        self.assertFalse(self.cli("doctor", "--bin", self.sol)["enabled"])
        self.cli("enable", "--bin", self.sol, "--budget", "4")
        self.assertEqual(self.cli("doctor")["limits"]["budget"], 4)
        another = self.root / "alternate"
        shutil.copy2(self.sol, another)
        self.assertFalse(self.cli("doctor", "--bin", another)["enabled"])
        self.cli("enable", "--bin", another, exit=1)
        self.assertTrue(self.cli("doctor")["enabled"])

    def test_reflect_empty_history_is_not_a_success(self):
        self.cli("enable", "--bin", self.sol)
        self.cli("reflect", "--days", "0", exit=2)
        report = self.cli("reflect", "--days", "7")
        self.assertEqual(report["sol"]["cases_active"], 0)
        self.assertIsNone(report["sol"]["first_attempt_pass"]["ratio"])
        self.assertEqual(report["sol"]["first_attempt_pass"]["denominator"], 0)
        self.assertIsNone(report["hooks"]["total_events"])
        self.assertIsNone(report["unavailable"]["case_completion_rate"])
        self.assertFalse((self.config / "telemetry").exists())
        installed = self.config / "skills/harness-reflect"
        installed.parent.mkdir()
        installed.symlink_to(ROOT / "codex/skills/harness-reflect")
        raw = subprocess.check_output(["bash", installed / "scripts/summarize.sh", "7", "--sol"],
                                      cwd=self.repo, env=self.env, timeout=15)
        self.assertIsNone(json.loads(raw)["hooks"]["total_events"])

    def test_recovery_reader_has_a_shared_deadline_and_cannot_launch_effects(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from protocol import Client, Stop
        with patch.dict(os.environ, self.env):
            client = Client(self.sol, self.repo, self.home, timeout=900, probes=None)
        with patch("protocol.time.monotonic", return_value=10):
            reader = client.recovery_reader()
        for args in [("run", "c"), ("verify", "c"), ("apply", "c"), ("plan", "c", "--task=-")]:
            with self.assertRaisesRegex(Stop, "invalid_recovery"):
                reader.call(*args)
        with patch("protocol.time.monotonic", return_value=16), self.assertRaisesRegex(Stop, "timeout"):
            reader.call("status", "c")
        self.assertEqual((self.root / "log").read_text().splitlines(), ["capabilities"])
        # The original client has no recovery deadline.
        with patch.dict(os.environ, self.env):
            self.assertEqual(client.call("list")["data"]["total"], 0)

    def test_recovery_separates_public_regressions_and_uncertain_attempts(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from dashboard import phase_counts, run_diagnosis
        state = dict(case_id="c", input_state="current", status="failed", plan_valid=True, input_sha256="i",
                     plan_id="p", run_id="r", stage="model", attempt=1, candidate_sha256=None)
        run = dict(action="run", status="failed", input_sha256="i", plan_id="p", run_id="r", request_id="req",
                   reason="timeout", metrics_complete=True, model_calls=1, settings=dict(attempts=1))
        client = type("Sample", (), dict(caps=dict(max_attempts=2)))()
        budget = dict(remaining=3, stages=dict(run=dict(remaining=2)))
        task = dict(checks=[dict(id="one", red="bad"), dict(id="private", red="bad", holdout=["other.py"]),
                            dict(id="normal"), dict(id="two", replay={})])
        rows = [dict(id=c["id"], status="not_run", holdout="holdout" in c, phase="after",
                     kind="red" if "red" in c else "replay" if "replay" in c else "control")
                for c in task["checks"]]

        rows += [dict(r, phase="before", status="passed") for r in rows[:3]]
        rows.append(dict(rows[3], phase="replay"))

        def observe(**overrides):
            return run_diagnosis(client, state, [dict(run, **overrides)], budget, task, rows)

        self.assertEqual(phase_counts(rows), {"before": {"passed": 3}, "replay": {"not_run": 1},
                                             "after": {"not_run": 4}, "holdout": {"passed": 1, "not_run": 1}})
        self.assertEqual(observe()["pending"], ["one", "two"])
        self.assertNotIn("private", str(observe()))
        self.assertIsNone(observe(plan_id="other"))
        self.assertIsNone(observe(run_id="other"))
        self.assertIsNone(observe(input_sha256="other"))
        self.assertEqual(observe(reason="cli")["decision"], "inspect_run")
        self.assertEqual(observe(metrics_complete=False)["decision"], "inspect_run")
        self.assertNotIn("focus", observe(model_calls=2))
        self.assertNotIn("focus", observe(candidate="old"))
        self.assertNotIn("focus", observe(attempt_count=2))
        state["attempt"] = 2
        self.assertNotIn("focus", observe())
        state["attempt"] = 1
        budget["remaining"] = 0
        self.assertNotIn("focus", observe())
        budget["remaining"] = 3
        budget["stages"]["run"]["remaining"] = 0
        self.assertNotIn("focus", observe())
        budget["stages"]["run"]["remaining"] = 2
        rows[-1]["holdout"] = True
        self.assertNotIn("focus", observe())
        del rows[-1]
        self.assertNotIn("focus", observe())

    def test_work_reads_through_the_linked_review_across_pages(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from progress import case_view, check_record
        from protocol import Client, Stop

        history = [dict(id=f"op-{i}", request_id=f"q-{i}", status="succeeded", action="study")
                   for i in range(201)]
        target = dict(plan_id="plan", run_id="run", input_sha256="input")
        history[99].update(target, action="review", status="failed")
        history[100].update(target, action="review")
        state = dict(target, case_id="c", project_id="p", revision=3, input_state="current", status="checked",
                     plan_valid=True, source="src", candidate_sha256="candidate", open_count=0,
                     verification={"status": "passed"}, operation=history[0])
        first = dict(state, data=dict(total=201, operations=history[:100]))
        second = dict(state, data=dict(total=201, operations=history[100:200]))
        client = object.__new__(Client)
        rows = [dict(kind="review", request="q-100")]
        with patch.object(client, "call", side_effect=[state, first, second]) as read:
            view = case_view(client, None, "c", rows, False)
            read.assert_called_with("history", "c", "--offset", 100, "--limit", 100)
        self.assertIsNone(check_record(view, view["ops"]["q-100"]))
        with patch.object(client, "call", side_effect=[state, first, dict(second, revision=4)]):
            with self.assertRaisesRegex(Stop, "revision_conflict"):
                case_view(client, None, "c", rows, False)

    def test_observation_boundaries_and_duplicates(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from protocol import Client, Stop
        from reflection import stage, instant
        entry = dict(id="op-a", status="succeeded", reason=None, elapsed_ms=15, model_calls=2,
                     prompt_bytes=140, tokens_shown=[100, None], check_calls=1, metrics_complete=True)
        client = object.__new__(Client)
        client.call = lambda *args: {"revision": 1, "data": {"total": 2, "operations": [entry, dict(entry)]}}
        with self.assertRaises(Stop):
            client.history("c", 1)
        duplicates = []
        self.assertEqual(client.history("c", 1, duplicates=duplicates), [entry])
        self.assertEqual(len(duplicates), 1)
        client.call = lambda *args: {"revision": 1, "data": {"total": 2, "operations":
                                     [entry, dict(entry, status="failed")]}}
        with self.assertRaises(Stop):
            client.history("c", 1, duplicates=[])
        self.assertEqual(instant("2026-01-01T01:00:00+01:00"), instant("2026-01-01T00:00:00Z"))
        for stamp in ("2026-01-01T01:00:00", "2026-14-01T00:00:00Z", "not-a-date"):
            with self.assertRaises(Stop):
                instant(stamp)
        summary = stage([entry, dict(entry, id="op-b", status="interrupted", metrics_complete=False,
                                     model_calls=0, tokens_shown=[], reason="timeout", elapsed_ms=0)])
        self.assertEqual(summary["tokens_shown_known"], 100)
        self.assertEqual(summary["model_calls_observed"], 2)
        self.assertIsNone(summary["model_calls"])
        self.assertIsNone(summary["tokens_shown"])
        self.assertEqual(summary["elapsed_ms"]["p50"], 15)
        self.assertEqual(summary["timeouts"], 1)

    def test_fixed_deadline_reports_action_without_disclosing_partial_output(self):
        self.cli("enable", "--bin", self.sol, "--timeout", "1")
        self.sol.write_text(STUB.replace('reply = json.loads', '''if action == "plan":
    import signal
    print("SENSITIVE_TEST", flush=True)
    signal.pause()
reply = json.loads'''))
        result = self.cli("plan", "case-a", exit=124)
        self.assertEqual(result["error"]["code"], "timeout")
        d = result["diagnostic"]
        self.assertEqual((d["action"], d["layer"], d["limit_seconds"]), ("plan", "bridge", 1))
        self.assertEqual(d["stage"], "read")
        self.assertEqual(d["last_progress"], "unknown")
        self.assertGreaterEqual(d["elapsed_ms"], 1000)

    def test_bare_deadline_exit_does_not_identify_the_killer(self):
        self.cli("enable", "--bin", self.sol)
        for raw in ["", "SENSITIVE_TEST", '{"outcome":"failed"}']:
            self.response.write_text(raw)
            (self.root / "code").write_text("124")
            result = self.cli("doctor", exit=124)
            d = result["diagnostic"]
            self.assertEqual((d["action"], d["layer"], d["limit_seconds"]),
                             ("capabilities", "unknown", "unknown"))
            self.assertEqual(result["protocol_error"], "invalid_response")

    def test_sol_stall_does_not_copy_diagnostic_text_or_guess_missing_counts(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from monitor import backend_stop
        doc = dict(operation=None, stage="SENSITIVE_TEST", error=dict(code="stalled", message="SENSITIVE_TEST"))
        data = backend_stop("run", doc, 1, 1000, None, "q")
        self.assertNotIn("SENSITIVE_TEST", str(data))
        self.assertEqual(data["diagnostic"]["repeat"]["count"], "unknown")
        self.assertEqual(data["recovery"]["state"], "awaiting_approval")

    def test_monitor_flags_only_apply_to_approved_execution(self):
        self.cli("enable", "--bin", self.sol)
        for args in [("plan", "case-a", "--wait", "60"), ("status", "case-a", "--max-wait", "90"),
                     ("list", "--wait", "1"), ("draft", "case-a", "--recover", "context")]:
            self.cli(*args, exit=2)
        for args in [("--wait", "0"), ("--wait", "-1"), ("--wait", "1.2"), ("--max-wait", "1"),
                     ("--wait", "20", "--max-wait", "10"), ("--recover", "reuse")]:
            self.cli("study", "case-a", "--revision", "1", "--request-id", "req", "--question", "x",
                     *args, exit=2)

    def test_another_stopped_action_cannot_hide_the_original_recovery_target(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from monitor import prepare_recovery
        from protocol import Stop, digest
        original = dict(action="study", revision=1, request_id="q1", settings={"model_timeout": 10},
                        question_sha256=digest("plan"))
        old = dict(original, id="study-1", status="failed", reason="timeout", reference="old-study",
                   approval_digest=digest(original))
        other = dict(old, id="compare-2", action="compare", request_id="q2", reference="old-compare",
                     status="interrupted", reason="interrupted", approval_digest="a"*64)
        target = dict(original, revision=3, request_id="q3", settings={"model_timeout": 15})
        preview = dict(replayed=False, approval=dict(target=target, digest=digest(target)))
        with self.assertRaises(Stop) as unchanged:
            prepare_recovery(preview, [other, old], "study", {"recover": "context"})
        self.assertEqual(str(unchanged.exception), "recovery_unchanged")
        target["question_sha256"] = digest("narrower plan")
        preview["approval"]["digest"] = digest(target)
        prepare_recovery(preview, [other, old], "study", {"recover": "split"})
        self.assertEqual(preview["recovery"]["after"], old["id"])

    def test_public_progress_extends_one_running_process_and_never_exceeds_maximum(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from monitor import Monitor
        from protocol import Stop, digest
        target = dict(case_id="c", request_id="q", revision=1, action="run", settings={"attempts": 2})
        watch = Monitor(None, target, 10, 24)
        op = dict(target, origin="parent", status="running", approval_digest=digest(target),
                  check_calls=1, model_calls=0)
        doc = dict(status="running", input_state="current", revision=2, operation=op, stage="before",
                   verification=dict(passed=0, failed=0), attempt=0)
        with patch.object(watch, "notify") as notify:
            watch.start(100)
            watch.observe(dict(doc, stage="model", attempt=1), 101)
            self.assertEqual(watch.deadline, 110)  # Starting the model alone is not a result.
            watch.observe(dict(doc, revision=3, verification=dict(passed=2, failed=0)), 103)
            self.assertEqual(watch.activity, "unknown")  # Concurrent case changes invalidate the observation.
            watch.observe(doc, 105)
            self.assertEqual(watch.deadline, 110)
            # A new check result is progress. Identical reads, elapsed time and calls alone are not.
            doc["verification"]["passed"] = 1
            watch.observe(doc, 108)
            self.assertEqual(watch.deadline, 118)
            op.update(check_calls=3, elapsed_ms=14000)
            for tick in range(110, 116):
                watch.observe(doc, tick)
            self.assertEqual(watch.deadline, 118)
            doc.update(stage="model", attempt=1)
            watch.observe(doc, 116)
            self.assertEqual(watch.deadline, 124)
            self.assertTrue(notify.called)
            with self.assertRaises(Stop) as caught:
                watch.observe(dict(doc, stage="checks"), 124)
            self.assertEqual(caught.exception.status, 124)
            self.assertEqual(caught.exception.output["diagnostic"]["limit_seconds"], 24)
            self.assertIn("next", caught.exception.output)

    def test_a_checkpoint_in_the_second_half_of_the_window_is_observed_before_expiry(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from monitor import Monitor
        from protocol import digest
        target = dict(case_id="c", request_id="q", revision=1, action="verify", settings={"check_timeout": 30})
        op = dict(target, origin="parent", status="running", approval_digest=digest(target),
                  check_calls=2, model_calls=0)
        rows = dict(passed=0, failed=0)
        times = []

        class Probe:
            def call(self, *args, until):
                times.append((args, until))
                return dict(status="running", revision=2, operation=op, input_state="current", verification=rows)

        watch = Monitor(Probe(), target, 10, 30)
        with patch.object(watch, "notify"), patch("monitor.time.monotonic", side_effect=[105, 108]):
            watch.start(100)
            wake = watch.wake(105)
            self.assertTrue(105 < wake < 110)
            self.assertEqual(watch.deadline, 110)
            rows["passed"] = 1
            watch.wake(wake)
            self.assertEqual(watch.deadline, 118)
        self.assertEqual(len(times), 2)
        for args, until in times:
            self.assertEqual(args, ("status", "c", "--request-id", "q"))
            self.assertLess(until, 110)

    def test_parent_findings_cannot_defer_rechecking_the_running_request(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from monitor import Monitor
        from protocol import digest
        target = dict(case_id="c", request_id="q", revision=1, action="study", settings={})
        op = dict(target, origin="parent", status="running", approval_digest=digest(target),
                  check_calls=0, model_calls=1)
        doc = dict(status="running", input_state="current", revision=2, operation=op)
        watch = Monitor(None, target, 120, 300)
        with patch.object(watch, "notify"), patch("monitor.probe", side_effect=[doc, dict(doc, revision=3)]) as probe, \
                patch("monitor.time.monotonic", side_effect=[130, 160]):
            watch.start(100)
            watch.wake(130)
            for seq, now in enumerate([140, 150, 159], 1):
                watch.event(dict(seq=seq, kind="read", work=1, result=seq), now)
            self.assertEqual(watch.deadline, 279)
            watch.wake(160)
            self.assertEqual(probe.call_count, 2)
            self.assertEqual(watch.activity, "unknown")

    def test_unknown_silence_and_duplicate_evidence_cannot_authorize_an_extension(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from monitor import Monitor
        from protocol import Stop, digest
        target = dict(case_id="c", request_id="q", revision=1, action="study", settings={})
        watch = Monitor(None, target, 10, 30)
        op = dict(target, origin="parent", status="running", approval_digest=digest(target),
                  check_calls=0, model_calls=1)
        doc = dict(status="running", input_state="current", revision=2, operation=op, stage="done",
                   verification=dict(passed=20, failed=0), attempt=1)
        with patch.object(watch, "notify"):
            watch.start(100)
            for tick in (102, 103, 104):
                watch.observe(None, tick)
            self.assertEqual(watch.deadline, 110)
            watch.observe(doc, 105)  # The previous run's verification is unrelated to this study.
            self.assertEqual(watch.deadline, 110)
            first = dict(seq=1, kind="read", work=3, result=4)
            watch.event(first, 106)
            for tick in (107, 108, 109):
                watch.event(first, tick)
            self.assertEqual(watch.deadline, 116)
            watch.observe(dict(doc, operation=dict(op, request_id="elsewhere")), 111)
            self.assertEqual(watch.deadline, 116)
            with self.assertRaises(Stop) as caught:
                watch.observe(None, 116)
            self.assertEqual(caught.exception.output["error"]["code"], "timeout")

    def test_observation_input_cannot_launch_work_or_repeatedly_extend_a_silent_operation(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from monitor import Monitor
        from protocol import Stop, digest
        target = dict(case_id="c", request_id="q", revision=1, action="study", settings={})
        watch = Monitor(None, target, 10, 60)
        op = dict(target, origin="parent", status="running", approval_digest=digest(target),
                  check_calls=0, model_calls=1)
        doc = dict(status="running", input_state="current", revision=2, operation=op)
        with patch.object(watch, "notify"):
            watch.start(100)
            watch.observe(doc, 102)
            watch.observe(doc, 104)
            event = dict(seq=1, kind="search", work=1, result=1)
            for bad in [{"continue": 1}, {"continue": True}, {"actor": "human"}, {"command": "SENSITIVE_TEST"},
                        dict(event, kind="SENSITIVE_TEST"), dict(event, result=True), dict(event, seq=513),
                        dict(event, work=-1), dict(event, extra=1)]:
                with self.assertRaises(Stop) as caught:
                    watch.event(bad, 105)
                self.assertNotIn("SENSITIVE_TEST", str(caught.exception.output))
            self.assertEqual(watch.deadline, 110)
            watch.event({"continue": 2}, 106)
            self.assertEqual(watch.deadline, 116)
            watch.observe(doc, 110)
            with self.assertRaises(Stop):
                watch.event({"continue": 3}, 111)
            self.assertEqual(watch.deadline, 116)

    def test_unreadable_case_and_invalid_end_time_are_not_counted_as_zero_or_success(self):
        sys.path.insert(0, str(BRIDGE.parent))
        from protocol import Stop
        from reflection import reflect
        client = type("Sample", (), dict(root=self.repo, env=self.env, timeout=10))()
        client.program = lambda: self.env["CODEX_HARNESS_BIN"]
        client.call = lambda name, *args: (dict(data=dict(cases=[dict(case_id="c", revision=1)], total=1))
                                           if name == "list" else dict(revision=1, input_invalidations=0))

        def unreadable(*args, **kwargs):
            raise Stop("revision_conflict")

        client.history = unreadable
        missing = reflect(client, self.config, 30)["sol"]
        self.assertEqual(missing["coverage"]["state"], "unavailable")
        self.assertIsNone(missing["operations"])
        self.assertIsNone(missing["runs"])
        self.assertIsNone(missing["coverage"]["lifetime_input_invalidations"])
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        client.history = lambda *args, **kwargs: [
            dict(started_at=(now - timedelta(hours=1)).isoformat(), ended_at=end, run_id=None,
                 status="succeeded", metrics_complete=True) for end in (
                     None, "wrong-end", (now + timedelta(days=1)).isoformat(), (now - timedelta(hours=2)).isoformat())]
        partial = reflect(client, self.config, 30)["sol"]
        self.assertEqual(partial["coverage"]["invalid_times"], 4)
        self.assertIsNone(partial["operations"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
