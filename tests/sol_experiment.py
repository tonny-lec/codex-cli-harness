#!/usr/bin/env python3
"""Local A–E process comparison with a deterministic editing fixture. No real model or account."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sol_integration import BRIDGE, ROOT, SOURCE, TASK, Workflow, fingerprint

# The same editor supplies a correct change or an incorrect conversion for all five paths.
EDITOR = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
base = Path(__file__).parent
if sys.argv[1] == "sandbox":
    assert sys.argv[2:5] == ["-P", ":workspace", "--"]
    os.execvp(sys.argv[5], sys.argv[5:])
assert sys.argv[1] == "exec"
prompt = sys.stdin.buffer.read()
assert b"independent.py" not in prompt
with (base / "calls").open("a") as out:
    print(len(prompt), file=out)
value = "float(n)" if (base / "wrong").exists() else "n"
if Path("default.py").exists():
    Path("default.py").write_text("def use_default(n):\n    return n is None\n")
    source = "from default import use_default\ndef amount(n):\n    return 8 if use_default(n) else "
else:
    source = "def amount(n):\n    return 8 if n is None else "
Path("amount.py").write_text(source + value + "\n")
print("model: gpt-6.2-sol\nprovider: openai\nreasoning effort: medium\nsandbox: workspace-write", file=sys.stderr)
print(json.dumps(dict(state="candidate", summary="fixture")))
'''


def run(directory, env, *args, data=b"", codes=(0,)):
    result = subprocess.run(list(map(str, args)), cwd=directory, env=env, input=data, timeout=45,
                            capture_output=True)
    if result.returncode not in codes:
        raise AssertionError((str(args[0]), result.returncode, result.stderr[-200:], result.stdout[-250:]))
    return result


def trial(options, mode, wrong, multi):
    fixture = Workflow()
    fixture.setUp()
    try:
        repo, env, tools = fixture.repo, fixture.env, fixture.tools
        for key in ("GIT_DIR", "CLOUD_PASSWORD"):
            del env[key]
        editor = fixture.tool("codex", EDITOR)
        assert shutil.which("codex", path=env["PATH"]) == str(editor)
        if wrong:
            (tools / "wrong").touch()
        task = json.loads(json.dumps(TASK))
        if multi:
            (repo / "amount.py").write_text("from default import fallback\ndef amount(n):\n    return fallback(n)\n")
            (repo / "default.py").write_text("def fallback(n):\n    return n or 8\n")
            for names in ("include", "edit", "required"):
                task[names].append("default.py")
        public = dict(task, checks=[c for c in task["checks"] if "holdout" not in c])
        task_path = tools / "task.json"
        task_path.write_text(json.dumps(task, ensure_ascii=False))
        before = fingerprint(repo)
        binary = options.binary if mode == "E" else options.baseline
        env["CODEX_HARNESS_BIN"] = str(binary)
        parent = [sys.executable, "-IB", BRIDGE] if mode == "E" else [options.sol, "case"]
        if mode == "E":
            run(repo, env, *parent, "enable", "--bin", options.sol)

        def hook(event, **fields):
            if mode != "A":
                data = dict(session_id="experiment", cwd=str(repo), **fields)
                run(repo, env, binary, "hook", event, data=json.dumps(data).encode())

        def case(*args, data=b"", codes=(0,)):
            tail = [] if mode == "E" else ["--repo", repo, "--json"]
            p = run(repo, env, *parent, *args, *tail, data=data, codes=codes)
            return json.loads(p.stdout)

        start = time.perf_counter_ns()
        hook("session-start", source="startup")
        hook("user-prompt-submit", prompt=task["goal"])
        hook("pre-tool-use", tool_name="Bash", tool_input={"command": "python3 -B check.py zero"})
        if mode in "AB":
            assert run(repo, env, sys.executable, "-B", "check.py", "zero", codes=(1,)).stderr.strip() == b"ZERO_BAD"
            run(repo, env, sys.executable, "-B", "check.py", "normal")
            run(repo, env, editor, "exec", "-", data=json.dumps(public, ensure_ascii=False).encode())
            run(repo, env, sys.executable, "-B", "check.py", "zero")
            run(repo, env, sys.executable, "-B", "check.py", "normal")
            accepted = run(repo, env, sys.executable, "-B", "independent.py", codes=(0, 1)).returncode == 0
        elif mode == "C":
            output = tools / "out"
            result = run(repo, env, options.sol, "run", task_path, "--repo", repo, "--out", output,
                         "--attempts", 1, "--check-timeout", 30, "--model-timeout", 180, codes=(0, 1))
            accepted = result.returncode == 0
            patch = output / "change.patch"
            assert patch.is_file() == accepted
        else:
            state = case("create", "--goal", task["goal"], *[s for f in task["include"] for s in ("--read", f)])
            cid = state["case_id"]
            state = case("decide", cid, "--revision", state["revision"], "--text", task["goal"])
            for constraint in task["constraints"]:
                state = case("note", cid, "--revision", state["revision"], "--kind", "constraint",
                             "--text", constraint)
            state = case("plan", cid, "--revision", state["revision"], "--task", "-", data=task_path.read_bytes())
            command = ["run", cid, "--revision", state["revision"], "--request-id", "test", "--plan",
                       state["plan_id"], "--attempts", 1, "--model-timeout", 180, "--check-timeout", 30]
            preview = case(*command, codes=(3,))
            consent = Workflow.consent(preview)
            state = case(*command, "--approval", "-", data=json.dumps(consent).encode(), codes=(0, 1))
            assert state["operation"]["model_calls"] == 1
            accepted = state["operation"]["status"] == "succeeded"
            if accepted:
                artifact = case("artifacts", cid, "--run", state["run_id"])["data"]["patch"]
                patch = Path(artifact["path"])
                assert artifact["verified"] and hashlib.sha256(patch.read_bytes()).hexdigest() == artifact["sha256"]
            else:
                assert state["operation"]["holdout_failures"] == 1
        hook("post-tool-use", tool_name="Bash", tool_input={"command": "python3 -B check.py zero"})
        hook("stop", stop_hook_active=False)
        hook("session-end", reason="other")
        elapsed = (time.perf_counter_ns() - start) / 1_000_000
        # Independent oracle outside the timed section. Candidate only, no review or real project apply.
        if mode in "CDE":
            assert before == fingerprint(repo)
            if accepted:
                run(repo, env, "git", "apply", "--check", patch)
                run(repo, env, "git", "apply", patch)
        if accepted:
            run(repo, env, sys.executable, "-B", "-c", "from amount import amount\n"
                "assert amount(None) == 8\nfor n in range(-9, 10):\n    assert type(amount(n)) is int and amount(n) == n")
        assert accepted != wrong
        calls = (tools / "calls").read_text().splitlines()
        assert len(calls) == 1
        events = [json.loads(line) for f in (fixture.policy.parent / "telemetry").glob("events-*.jsonl")
                  for line in f.read_text().splitlines()]
        assert len(events) == (0 if mode == "A" else 6)
        return dict(mode=mode, files=1 + int(multi), wrong=wrong, accepted=accepted, elapsed_ms=round(elapsed, 2),
                    prompt_bytes=int(calls[0]), hook_ms=sum(e["duration_ms"] for e in events))
    finally:
        fixture.doCleanups()


def distribution(samples):
    return dict(n=len(samples), p50=round(median(samples), 2), p90=sorted(samples)[(9 * len(samples) - 1) // 10])


def pair(options, jobs):
    fixture = Workflow()
    fixture.setUp()
    try:
        fixture.env["CODEX_HARNESS_BIN"] = str(options.binary)
        (fixture.repo / "alt.py").write_text(SOURCE)
        (fixture.tools / "workload").touch()
        before = fingerprint(fixture.repo)
        fixture.call("enable", "--bin", options.sol, "--jobs", jobs)
        requests = [fixture.study("first", "amount.py", jobs == 2), fixture.study("second", "alt.py", jobs == 2)]

        def study(entry):
            cmd, approval = entry
            return fixture.call(*cmd, "--approval", "-", body=approval)

        start = time.perf_counter_ns()
        with ThreadPoolExecutor(max_workers=jobs) as executor:
            results = list(executor.map(study, requests))
        elapsed = (time.perf_counter_ns() - start) / 1_000_000
        assert all(r["operation"]["status"] == "succeeded" and r["operation"]["model_calls"] == 1 for r in results)
        assert [i["path"] for r in results for i in r["data"]["items"] if i["kind"] == "finding"] == [
            "amount.py", "alt.py"]
        assert before == fingerprint(fixture.repo)
        spans = [list(map(int, line.split())) for line in (fixture.tools / "spans").read_text().splitlines()]
        assert len(spans) == 2
        overlap = max(0, min(e for _, e in spans) - max(s for s, _ in spans))
        return dict(jobs=jobs, elapsed_ms=round(elapsed, 2), overlap_ms=round(overlap / 1_000_000, 2),
                    calls=2, prompt_bytes=sum(r["operation"]["prompt_bytes"] for r in results))
    finally:
        fixture.doCleanups()


def parallel(options):
    rows = [pair(options, jobs) for i in range(options.rounds) for jobs in ((1, 2) if i % 2 == 0 else (2, 1))]
    return dict(fixture="two independent studies with fixed CPU work", trials=rows, summary={
        jobs: {key: distribution([r[key] for r in rows if r["jobs"] == jobs])
               for key in ("elapsed_ms", "overlap_ms", "prompt_bytes")} for jobs in (1, 2)})


def comparison(options):
    rows = []
    names = "ABCDE"
    for block in range(options.rounds):
        order = names[block % 5:] + names[:block % 5]
        for multi, wrong in [(False, False), (False, True), (True, False), (True, True)]:
            for mode in (order if multi == wrong else reversed(order)):
                rows.append(trial(options, mode, wrong, multi))
    summary = {}
    for mode in names:
        sample = [r for r in rows if r["mode"] == mode]
        summary[mode] = {k: distribution([r[k] for r in sample]) for k in ("elapsed_ms", "prompt_bytes", "hook_ms")}
        summary[mode].update(correct_accepted=sum(r["accepted"] and not r["wrong"] for r in sample),
                             wrong_rejected=sum(not r["accepted"] and r["wrong"] for r in sample))
    return {"fixture": "fixed editor, candidate stage only", "summary": summary, "trials": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sol", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, help="pre-change release binary for A–E")
    parser.add_argument("--parallel", action="store_true", help="instead compare two independent studies")
    parser.add_argument("--binary", type=Path, default=ROOT / "target/release/codex-harness")
    parser.add_argument("--rounds", type=int, default=5, choices=range(1, 11))
    args = parser.parse_args()
    if not args.parallel and args.baseline is None:
        parser.error("provide --baseline to compare A–E")
    for key in ("sol", "binary") if args.parallel else ("sol", "baseline", "binary"):
        setattr(args, key, getattr(args, key).resolve(strict=True))
    print(json.dumps(parallel(args) if args.parallel else comparison(args)))
