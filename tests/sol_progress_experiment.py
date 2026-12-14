#!/usr/bin/env python3
"""Compare the real bridge on isolated fixtures. No model, credentials or network."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sol_integration as fixture

# Count the bridge and its direct children only. Never print subprocess arguments.
PROBE = """import atexit,json,runpy,sys
children=[]
def count(event,args):
    if event == "subprocess.Popen":
        children.append(args[1][2] if args[1][1] == "case" else "local")
sys.addaudithook(count)
atexit.register(lambda:print(json.dumps(children), file=sys.stderr))
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name="__main__")
"""


def vocabulary(path):
    if not path:
        return None
    assert path.stat().st_size < 5000000
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
    return {base64.b64decode(word): int(rank) for word, rank in (line.split() for line in data.splitlines())}


def estimate(text, ranks):
    """BPE with optional public o200k ranks and simplified Unicode splitting. Not provider usage."""
    if not ranks:
        return None
    pieces = re.findall(r"(?:[^\w\r\n]|_)?[^\W\d_]+|\d{1,3}| ?(?:[^\s\w]|_)+[\r\n/]*|"
                        r"\s*[\r\n]+|\s+(?!\S)|\s+", text)
    assert "".join(pieces) == text
    tokens = 0
    for piece in pieces:
        parts = [bytes([b]) for b in piece.encode()]
        while len(parts) > 1:
            pairs = ((ranks.get(a + b, sys.maxsize), i) for i, (a, b) in enumerate(zip(parts, parts[1:])))
            rank, i = min(pairs)
            if rank == sys.maxsize:
                break
            parts[i:i + 2] = [parts[i] + parts[i + 1]]
        tokens += len(parts)
    return tokens


def size(data, ranks):
    return dict(bytes=len(data), characters=len(data.decode()), estimated_tokens=estimate(data.decode(), ranks))


def measure(f, args, commands):
    samples = {name: [] for name in commands}
    for i in range(args.rounds):
        for name in (list(commands) if i % 2 == 0 else reversed(commands)):
            bridge, *cmd = commands[name]
            env = f.env if bridge != args.baseline else dict(f.env, CODEX_HARNESS_BIN=str(args.baseline_binary))
            started = time.monotonic_ns()
            p = subprocess.run([sys.executable, "-IB", "-c", PROBE, bridge, *cmd], cwd=f.repo, env=env,
                               input=b"", capture_output=True, timeout=45)
            elapsed = (time.monotonic_ns() - started) / 1e6
            assert p.returncode == 0, (name, p.stdout[:200], p.stderr[:300])
            children = json.loads(p.stderr)
            assert set(children) <= {"local", "capabilities", "status", "history", "show", "plan",
                                     "artifacts", "checks"}, children
            assert b"FALSE_LEAD" not in p.stdout and b"BUILDER_CLAIM" not in p.stdout
            samples[name].append(dict(**size(p.stdout, args.ranks), ms=round(elapsed, 2),
                                      processes=1 + len(children), history_pages=children.count("history"),
                                      parent_input_bytes=0 if name == "E_external" else len(p.stdout),
                                      command_bytes=len(" ".join(cmd).encode()),
                                      estimated_argument_tokens=estimate(" ".join(cmd), args.ranks)))
    return {k: {metric: median(row[metric] for row in rows) if rows[0][metric] is not None else None
                for metric in rows[0]} for k, rows in samples.items()}


def instructions(f, args, bridge, binary):
    root = bridge.parent.parent
    context = json.loads(subprocess.check_output([binary, "hook", "session-start"], cwd=f.repo, env=f.env,
                         input=json.dumps(dict(session_id="fixture", cwd=str(f.repo), source="startup")).encode(),
                         timeout=10))["hookSpecificOutput"]["additionalContext"]
    return dict(hook=size(context.encode(), args.ranks), skill=size((root / "SKILL.md").read_bytes(), args.ranks),
                references={p.name: size(p.read_bytes(), args.ranks) for p in (root / "references").glob("*.md")})


def track(f, args, name, rev, **patch):
    data = json.dumps(patch, ensure_ascii=False, separators=(",", ":")).encode()
    reply = subprocess.check_output([sys.executable, "-IB", fixture.BRIDGE, "track", name, "--revision", str(rev)],
                                    input=data, cwd=f.repo, env=f.env, timeout=30)
    return json.loads(reply)["cursor"], dict(stdin=size(data, args.ranks), reply=size(reply, args.ranks))


def views(args, case, name, since, previous=None):
    board = [fixture.BRIDGE, "dashboard", name, "--work"]
    commands = {"A_case": [args.baseline, "dashboard", case],
                "A_resume": [args.baseline, "resume", case],
                "A_resume_json": [args.baseline, "resume", case, "--json"],
                "case_compact": [fixture.BRIDGE, "dashboard", case, "--compact"],
                "B_full": [*board, "--summary"], "C_compact": board,
                "D_idle": [*board, "--since", since],
                "E_external": [*board, "--summary"], "resume": [fixture.BRIDGE, "resume", name, "--work"]}
    if previous:
        commands["D_changed"] = [*board, "--since", previous]
    return commands


def live_fixture(f, args):
    f.start()
    report = {"before": instructions(f, args, args.baseline, args.baseline_binary),
              "after": instructions(f, args, fixture.BRIDGE, fixture.HARNESS)}
    (f.tools / "open-question").touch()
    f.effect("study", "--question", "調べる")
    f.plan()
    case = f.cid
    for stage in ("planned", "failed"):
        if stage == "failed":
            (f.tools / "wrong").touch()
            f.effect("run", "--plan", f.pid, key="bad", expect=1)
            (f.tools / "wrong").unlink()
        report[stage] = measure(f, args, {"A_case": [args.baseline, "dashboard", case],
                                        "A_resume": [args.baseline, "resume", case],
                                        "case_compact": [fixture.BRIDGE, "dashboard", case, "--compact"]})
    at = f.rev
    run = f.effect("run", "--plan", f.pid)["run_id"]
    previous, report["create"] = track(f, args, "zero", 0, goal="0 の修正", steps=[
        dict(id="build", name="実装", kind="run", case=case, request="run", at=at, check="候補の検査が合格"),
        dict(id="review", name="独立レビュー", kind="review", case=case, request="review", at=f.rev,
             after=["build"], check="全差分を確認"),
        dict(id="accept", name="統合検証", kind="apply", after=["review"], check="全体検証が合格")])
    f.effect("review", "--run", run)
    cursor, report["update"] = track(f, args, "zero", 1,
                                     steps=[dict(id="accept", case=case, run=run, state="approval")])
    before = (f.tools / "calls").read_bytes()
    report["reviewed"] = measure(f, args, views(args, case, "zero", cursor, previous))
    observed = f.call("dashboard", "zero", "--work", "--json")
    assert observed["counts"] == {"done": 2, "approval": 1} and observed["open"] == 1
    assert (f.tools / "calls").read_bytes() == before and len(before.splitlines()) == 4
    report["fixture_execs"] = len(before.splitlines())
    report["synthetic"] = {}
    for n in (3, 10, 30, 100):
        name = f"plan{n}"
        steps = [dict(id=f"s{i:03d}", name=f"機能{i:03d}の検証", check="境界値と正常な対照が合格",
                      state="done", proof=f"ref-{i}") for i in range(n)]
        for row, state in zip(steps[-2:], ("running", "pending")):
            row.pop("proof")
            row["state"] = state
        files = f.home / ".codex/sol-bridge"
        old = set(files.glob("work-*.json"))
        previous, init = track(f, args, name, 0, goal="機能の段階移行", constraints=["既存の動作を維持"],
                               decisions=["段階適用"], steps=steps)
        cursor, update = track(f, args, name, 1, steps=[
            dict(id=steps[-2]["id"], state="done", proof="matched"), dict(id=steps[-1]["id"], state="running")])
        file, = set(files.glob("work-*.json")) - old
        counts = measure(f, args, {k: v for k, v in views(args, case, name, cursor, previous).items()
                                  if k not in ("A_case", "A_resume", "A_resume_json", "case_compact")})
        delta = f.call("dashboard", name, "--work", "--since", previous, "--json")
        assert delta["done"] == n - 1 and delta["total"] == n and len(delta["steps"]) == 2
        assert counts["B_full"]["bytes"] == counts["E_external"]["bytes"]
        report["synthetic"][n] = dict(views=counts, storage_bytes=file.stat().st_size, create=init, update=update)
        failed, _ = track(f, args, name, 2, steps=[dict(id=row["id"], state="failed") for row in steps[-2:]])
        idle = f.call("dashboard", name, "--work", "--since", failed, "--json")
        assert idle["counts"]["failed"] == 2 and idle["steps"] == []
        track(f, args, name, 3, steps=[dict(id=steps[0]["id"], check="新しい不変条件を確認")])
        changed = f.call("dashboard", name, "--work", "--since", failed, "--json")
        assert changed["counts"]["stale"] == 1 and changed["counts"]["failed"] == 2
        assert changed["status"] != "completed"
        report["synthetic"][n]["exceptions"] = measure(f, args, {
            "failure_and_replan": [fixture.BRIDGE, "dashboard", name, "--work", "--since", failed]})
    # Two disjoint pending cases, without actually launching either study.
    cases = [f.call("create", "--goal", path, "--read", path) for path in ("amount.py", "check.py")]
    track(f, args, "pair", 0, goal="独立調査", steps=[
        dict(id=f"s{i}", name=f"調査{i}", kind="study", check="引用を照合",
             case=c["case_id"], request=f"q{i}", at=c["revision"]) for i, c in enumerate(cases)] + [
        dict(id="join", name="結果を統合", check="矛盾を確認", after=["s0", "s1"])])
    report["pair"] = measure(f, args, {"compact": [fixture.BRIDGE, "dashboard", "pair", "--work"],
                                       "resume": [fixture.BRIDGE, "resume", "pair", "--work"]})
    assert f.call("dashboard", "pair", "--work", "--json")["counts"] == {"approval": 2, "blocked": 1}
    assert report["pair"]["compact"]["history_pages"] == 0
    assert (f.tools / "calls").read_bytes() == before and fixture.fingerprint(f.repo) == f.original
    return report


def long_history(f, args):
    # Explicitly sized isolated test case. Only fixture checks on the baseline, one job at a time.
    f.start("--budget", "100", "--verify-limit", "100")
    f.plan()
    results = {}
    for n in range(1, 101):
        at = f.rev
        f.effect("verify", "--plan", f.pid, key=f"test-{n}")
        if n in (1, 10, 30, 100):
            name = f"baseline-{n}"
            track(f, args, name, 0, goal="変更前の検査", steps=[
                dict(id="test", name="対照", check="変更前を確認", kind="verify",
                     case=f.cid, request=f"test-{n}", at=at)])
            assert f.call("history", f.cid, "--limit", "1")["data"]["total"] == n
            results[n] = measure(f, args, {"A_resume": [args.baseline, "resume", f.cid],
                                           "resume": [fixture.BRIDGE, "resume", name, "--work"],
                                           "compact": [fixture.BRIDGE, "dashboard", name, "--work"]})
            assert f.call("dashboard", name, "--work", "--json")["done"] == 1
            assert results[n]["resume"]["history_pages"] == 0
    assert not (f.tools / "calls").exists()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="Phase 6 bridge.py in an extracted tree")
    parser.add_argument("--baseline-binary", type=Path, required=True)
    parser.add_argument("--sol", type=Path, required=True)
    parser.add_argument("--vocab", type=Path, help="optional offline o200k_base.tiktoken data")
    parser.add_argument("--rounds", type=int, default=3, choices=range(1, 11))
    parser.add_argument("--long-history", action="store_true")
    options = parser.parse_args()
    for field in ("sol", "baseline", "baseline_binary"):
        setattr(options, field, getattr(options, field).resolve(strict=True))
    fixture.SOL = options.sol
    options.ranks = vocabulary(options.vocab)
    start = time.monotonic()
    workflow = fixture.Workflow()
    workflow.setUp()
    try:
        data = long_history(workflow, options) if options.long_history else live_fixture(workflow, options)
        print(json.dumps(dict(data=data, rounds=options.rounds, elapsed_seconds=round(time.monotonic() - start, 2),
                              additional_model_calls=0, measured_parent_input=None, measured_parent_output=None,
                              measured_parent_cached=None, measured_sol_tokens=None, measured_total_tokens=None,
                              human_interactions=None, fixture="public Sol, local fixed responses, isolated home")))
    finally:
        workflow.doCleanups()
