#!/usr/bin/env python3
"""Boundary tests without an installed Sol, model, credentials or network."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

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
import json,sys
folder = Path(__file__).parent
assert sys.argv[1] == "case"
action = sys.argv[2]
with (folder/"log").open("a") as f:
    print(action, file=f)
if action == "capabilities":
    sys.stdout.buffer.write((folder/"response").read_bytes())
    sys.exit(int((folder/"code").read_text()))
reply = json.loads((folder/"base").read_bytes())
reply.update(command=action, project_id="a"*64, data={"total":0, "cases":[]})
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
        bad = self.board(env=dict(self.env, TMPDIR=str(self.repo)), exit=1)
        self.assertEqual(bad["error"]["code"], "unsafe_tmpdir")
        self.cli("track", "example", exit=2)
        self.assertEqual(list(self.repo.iterdir()), [])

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
