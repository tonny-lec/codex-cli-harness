#!/usr/bin/env python3
"""Opt-in CLI discovery test. Uses a fixed loopback reply, no model, credentials or persisted trust."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Log no URLs, headers or request bodies.
        self.server.http_events += 1

    def do_POST(self):
        self.connection.settimeout(5)
        size = int(self.headers["Content-Length"])
        if self.path != "/v1/responses" or not 0 < size <= 2**20:
            self.send_error(400)
            return
        request = json.loads(self.rfile.read(size))
        inputs = json.dumps(request["input"])
        self.server.observed.append((size, {s for s in self.server.markers if s in inputs}))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        item = dict(type="message", id="msg_fixture", role="assistant", status="completed",
                    content=[dict(type="output_text", text="FIXED_REPLY", annotations=[])])
        if self.server.command is not None:
            assert any(t.get("name") == "exec_command" for t in request["tools"])
            item = dict(type="function_call", id="fc_fixture", name="exec_command", call_id="call_fixture",
                        arguments=json.dumps(dict(cmd=self.server.command, login=False)), status="completed")
            self.server.command = None
        for entry in request["input"]:
            if entry.get("type") == "function_call_output" and entry.get("call_id") == "call_fixture":
                output = json.dumps(entry["output"], ensure_ascii=False)
                self.server.outputs.append((len(output.encode()), self.server.expected in output))
        events = [
            dict(type="response.created", response=dict(id="resp_fixture", status="in_progress", output=[])),
            dict(type="response.output_item.done", output_index=0, item=item),
            dict(type="response.completed", response=dict(id="resp_fixture", status="completed", output=[item])),
        ]
        for seq, event in enumerate(events):
            raw = json.dumps(dict(event, sequence_number=seq))
            self.wfile.write(f"event: {event['type']}\ndata: {raw}\n\n".encode())


def measure_tools(server, run, bridge):
    """Use the CLI's real read-only tool path. Only this local fixture supplies commands."""
    steps = [dict(id=f"s{i:03d}", name=f"機能{i:03d}の検証", check="境界値と正常な対照が合格",
                  state="done", proof=f"ref-{i}") for i in range(100)]
    steps[-1].pop("proof")
    steps[-1]["state"] = "running"
    saved = json.loads(run(sys.executable, "-IB", bridge, "track", "hundred", "--revision", "0",
                           data=json.dumps(dict(goal="機能の段階移行", steps=steps))))
    sizes = {}
    for mode, flags, marker in (("full", ["--summary"], "s000"), ("compact", [], "99/100工程完了"),
                                ("idle", ["--since", saved["cursor"]], "変化なし")):
        start = len(server.observed)
        before = len(server.outputs)
        server.command = shlex.join([sys.executable, "-IB", str(bridge), "dashboard", "hundred", "--work", *flags])
        server.expected = marker
        reply = run("codex", "exec", "--skip-git-repo-check", "--ephemeral", "--json", "-s", "read-only", "-",
                    data="USER_INPUT_SENTINEL")
        assert "FIXED_REPLY" in reply and len(server.observed) == start + 2
        assert len(server.outputs) == before + 1 and server.outputs[-1][1], (mode, server.outputs[-1:])
        sizes[mode] = server.outputs[-1][0]
        print(mode, "request bytes", server.observed[start][0], server.observed[start + 1][0],
              "serialized tool output bytes", sizes[mode])
    assert max(sizes["compact"], sizes["idle"]) < sizes["full"] / 2, sizes


def probe(server, base, sol, binary):
    home, repo = base / "user", base / "project"
    config = home / ".codex"
    config.mkdir(parents=True)
    repo.mkdir()
    env = dict(HOME=str(home), CODEX_HOME=str(config), PATH=os.environ["PATH"], SOL_STATE_DIR=str(base / "state"),
               GIT_TERMINAL_PROMPT="0", NO_PROXY="127.0.0.1")
    (config / "config.toml").write_text(f'''model_provider = "fixture"
model = "local-fixture"
approval_policy = "on-request"
sandbox_mode = "read-only"
[model_providers.fixture]
name = "Local fixture"
base_url = "http://127.0.0.1:{server.server_port}/v1"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
[analytics]
enabled = false
''')
    (config / "AGENTS.md").write_text("GLOBAL_SENTINEL\n")
    (repo / "AGENTS.md").write_text("PROJECT_SENTINEL\n")

    def run(*args, flags=None, data="", expect=0):
        process = subprocess.run(args, env=dict(env, **(flags or {})), cwd=repo, timeout=30,
                                 text=True, capture_output=True, input=data)
        assert process.returncode == expect, (Path(args[0]).name, process.returncode)
        return process.stdout

    def measure(label, worker=False, explicit=False):
        flags = dict(SOL_ROLE="worker", SOL_DEPTH="1", SOL_PARENT_RUN_ID="op-test") if worker else {}
        before = len(server.observed)
        prompt = "$harness:sol USER_INPUT_SENTINEL" if explicit else "USER_INPUT_SENTINEL"
        reply = run("codex", "exec", "--skip-git-repo-check", "--ephemeral", "--json", "-s", "read-only", "-",
                    flags=flags, data=prompt)
        assert "FIXED_REPLY" in reply and len(server.observed) == before + 1
        size, found = server.observed[-1]
        expected = {"GLOBAL_SENTINEL", "PROJECT_SENTINEL", "USER_INPUT_SENTINEL"}
        if explicit:
            expected.update({"harness:sol", "# Sol parent"})
        assert found == expected, (label, found)
        print(label, "request bytes", size, "markers", sorted(found))

    measure("before")
    catalog = base / "catalog"
    run(sys.executable, "-IB", ROOT / "scripts/package.py", "local", catalog, binary)
    run("codex", "plugin", "marketplace", "add", catalog)
    result = json.loads(run("codex", "plugin", "add", "harness@harness-local", "--json"))
    bridge = Path(result["installedPath"]) / "codex/skills/sol/scripts/bridge.py"
    run(sys.executable, "-IB", bridge, "enable", "--bin", sol)
    run(sys.executable, "-IB", bridge, "create", "--goal", "SAVED_CASE_SENTINEL")
    measure("untrusted")
    measure("explicit", explicit=True)
    measure("ordinary-after-explicit")
    measure("untrusted-worker", worker=True)
    # Go through the actual Sol -> Codex process boundary, without an account or a
    # remote model. Sol v1 must refuse a custom provider, even after a reply.
    (repo / "amount.py").write_text("def amount(n):\n    return n or 8\n")
    (repo / "unselected.py").write_text("UNSELECTED_SENTINEL\n")
    cli = [sys.executable, "-IB", bridge]
    case = json.loads(run(*cli, "create", "--goal", "確認", "--read", "amount.py"))
    cmd = [*cli, "study", case["case_id"], "--revision", str(case["revision"]), "--request-id", "fixture",
           "--question", "CHILD_INPUT_SENTINEL", "--model-timeout", "15"]
    preview = json.loads(run(*cmd, expect=3))
    assert preview["error"]["code"] == "approval_required" and len(server.observed) == 5
    approval = dict(actor="human", reference="fixture-only", digest=preview["approval"]["digest"])
    result = json.loads(run(*cmd, "--approval", "-", data=json.dumps(approval), expect=1))
    assert len(server.observed) == 6
    size, found = server.observed[-1]
    print("sol-child", "request bytes", size, "markers", sorted(found), "result", result["error"]["code"])
    assert found == {"GLOBAL_SENTINEL", "PROJECT_SENTINEL", "CHILD_INPUT_SENTINEL"}
    assert result["operation"]["status"] == "failed" and result["operation"]["reason"] == "cli"
    view = json.loads(run(*cli, "resume", case["case_id"], "--json"))
    assert view["operation"]["status"] == "failed" and not view["details"]["artifact_available"]
    assert not list((config / "harness-plugin/telemetry").glob("events-*.jsonl"))
    # Exercise the actual installed payload from another empty home. Sol launches only
    # the deterministic local editing program defined by the integration test.
    subprocess.run([sys.executable, "-IB", ROOT / "tests/sol_integration.py", "--sol", sol, "--bridge", bridge,
                    "Workflow.test_full_flow_replay_and_project_check",
                    "Workflow.test_product_only_checkout_and_outer_verification",
                    "Workflow.test_repeat_without_findings_stops_live_worker_before_recovery",
                    "Workflow.test_work_is_bound_to_evidence_and_final_tree",
                    "Workflow.test_parallel_disjoint_cases_only_and_recover_just_one",
                    "Workflow.test_reflect_mixed_cases_and_replay_without_writes"],
                   cwd=repo, env=env, timeout=180, check=True)
    assert len(server.observed) == 6
    measure_tools(server, run, bridge)
    run(sys.executable, "-IB", bridge, "disable")
    run("codex", "plugin", "remove", "harness@harness-local")
    run("codex", "plugin", "marketplace", "remove", "harness-local")
    assert (config / "AGENTS.md").read_text() == "GLOBAL_SENTINEL\n"
    assert (repo / "AGENTS.md").read_text() == "PROJECT_SENTINEL\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sol", type=Path, required=True)
    parser.add_argument("--binary", type=Path, default=ROOT / "target/release/codex-harness")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Fixture) as srv:
        srv.command = None
        srv.outputs = []
        srv.http_events = 0
        srv.observed = []
        srv.markers = {"GLOBAL_SENTINEL", "PROJECT_SENTINEL", "USER_INPUT_SENTINEL",
                       "CHILD_INPUT_SENTINEL", "UNSELECTED_SENTINEL",
                       "harness:sol", "# Sol parent", "Sol parent mode", "SAVED_CASE_SENTINEL"}
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            probe(srv, Path(tmp).resolve(), args.sol.resolve(strict=True), args.binary.resolve(strict=True))
        finally:
            srv.shutdown()
            thread.join(timeout=5)
