#!/usr/bin/env python3
"""Exercise the released CLI and Codex's real plugin commands with isolated Git fixtures."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading

from sol_protocol import CAPS, STUB

ROOT = Path(__file__).resolve().parents[1]
ID = "harness@codex-cli-harness"
MARKET = "codex-cli-harness"
REPO = "tonny-lec/codex-cli-harness"
URL = f"https://github.com/{REPO}.git"
PRIOR = '# 手元の設定\nmodel = "example"\nmodel_reasoning_effort = "low"\napproval_policy = "on-request"\n[sandbox_workspace_write]\nnetwork_access = false\n'


def run(*args, env, cwd, expect=0, data=None):
    result = subprocess.run(args, cwd=cwd, env=env, input=data or "", capture_output=True,
                            text=True, timeout=60)
    if result.returncode != expect:
        raise AssertionError((args[0], args[1:3], result.returncode, result.stdout[-500:], result.stderr[-500:]))
    return result.stdout


def inspect_codex(env, cwd):
    """Ask the local app server for discovery only. No account or model calls."""
    proc = subprocess.Popen(["codex", "app-server", "--listen", "stdio://"], cwd=cwd,
                            env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True)
    timer = threading.Timer(30, proc.kill)
    timer.start()
    try:
        def rpc(method, params, number=None):
            message = {"method": method, "params": params}
            if number is not None:
                message["id"] = number
            proc.stdin.write(json.dumps(message) + "\n")
            proc.stdin.flush()
            if number is None:
                return
            for line in proc.stdout:
                res = json.loads(line)
                if res.get("id") == number:
                    return res["result"]
            raise RuntimeError(f"No response to {method}")

        rpc("initialize", {"clientInfo": {"name": "distribution-test", "version": "1"},
                           "capabilities": {"experimentalApi": True}}, 1)
        rpc("initialized", {})
        for i, name in enumerate(["hooks", "skills"], 2):
            info = rpc(name + "/list", {"cwds": [str(cwd)]}, i)["data"][0]
            assert not info["errors"], info["errors"]
            entries = [e for e in info[name] if e.get("pluginId") == ID]
            if name == "hooks":
                events = {s[0].lower()+s[1:] for s in json.loads((ROOT/"codex/hooks.json").read_text())["hooks"]}
                assert len(entries) == 7 and {e["eventName"] for e in entries} == events, entries
                assert all(e["trustStatus"] == "untrusted" for e in entries)
            else:
                names = {e["name"] for e in entries}
                expected = ("adversarial-review blast-radius commit-and-pr engineering-theories grill-spec "
                            "harness-reflect plan-change project-init refactor-safe root-cause-debug sol "
                            "tdd-verify why").split()
                assert len(entries) == len(expected) and names == {"harness:" + key for key in expected}, names
                assert all(e["description"].strip() for e in entries)
                print("skill description bytes", sum(len(e["description"].encode()) for e in entries))
            print("discovered", len(entries), name)
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=8)
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def full_install(root, binary):
    # A separate home and an absolute, non-default installation folder with spaces.
    for custom in (False, True):
        home = root / ("full custom" if custom else "full default")
        config = home / ".codex"
        folder = home / ("日本語 bin" if custom else ".local/bin")
        folder.mkdir(parents=True)
        tool = folder / "codex-harness"
        shutil.copy2(binary, tool)
        env = dict(HOME=str(home), CODEX_HOME=str(config), BIN_DIR=str(folder), PATH=os.environ["PATH"])
        def install(**options):
            run("bash", ROOT / "scripts/install.sh", "--skip-build", env=env, cwd=root, **options)
        install()
        install()
        hooks = json.loads((config / "hooks.json").read_bytes())["hooks"]
        assert len(hooks) == 7
        assert json.loads(run(tool, "doctor", "--json", env=env, cwd=root))["ok"]
        command = hooks["PreToolUse"][0]["hooks"][0]["command"]
        run("/bin/sh", "-c", command, env=env, cwd=root, expect=2,
            data=(ROOT / "tests/fixtures/pre_tool_git_add_all.json").read_text())
        run(tool, "setup", "--yes", env=env, cwd=root, expect=1)
        location = config / "state"
        saved = config / "saved-state"
        location.rename(saved)
        location.symlink_to(saved)
        install(expect=1)
        assert location.is_symlink()
        location.unlink()
        saved.rename(location)
        tool.rename(folder / "missing")
        install(expect=1)
        assert hooks == json.loads((config / "hooks.json").read_bytes())["hooks"]
    print("full installation with quoted home and custom executable OK")


def test(root, binary):
    home = root/"home"
    config = home/".codex"
    config.mkdir(parents=True)
    (config/"config.toml").write_text(PRIOR)
    for file in ["AGENTS.md", "agents/custom.toml", "rules/custom.rules", "skills/personal/notes.txt", "auth.test"]:
        p = config/file
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("private user file")
    (config/"hooks.json").write_text('{"hooks": {}}\n')
    before = {p: p.read_bytes() for p in config.rglob("*") if p.is_file()}
    env = {"HOME": str(home), "CODEX_HOME": str(config), "PATH": os.environ["PATH"],
           "GIT_TERMINAL_PROMPT": "0",
           "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "url."+(root/"fixture.git").as_uri()+".insteadOf",
           "GIT_CONFIG_VALUE_0": URL, "GIT_ALLOW_PROTOCOL": "file"}
    def call(*args, **kw):
        return run(*args, env=env, cwd=root, **kw)
    def git(*args):
        return call("git", "-C", root/"fixture.git", *args).strip()

    os_name = {"Darwin":"darwin", "Linux":"linux"}[platform.system()]
    arch = {"aarch64":"arm64", "arm64":"arm64", "x86_64":"x86_64"}[platform.machine()]
    source = root/"fixture.git"
    spec = f"{os_name}-{arch}={binary}"
    package = ROOT/"scripts/package.py"
    local = root/"catalog"
    call(sys.executable, package, "local", local, binary)
    call("codex", "plugin", "marketplace", "add", local)
    local_id = "harness@harness-local"
    receipt = json.loads(call("codex", "plugin", "add", local_id, "--json"))
    assert receipt["pluginId"] == local_id
    assert (Path(receipt["installedPath"])/"codex/skills/sol/scripts/bridge.py").is_file()
    call("codex", "plugin", "remove", local_id)
    call("codex", "plugin", "marketplace", "remove", "harness-local")
    assert "harness-local" not in (config/"config.toml").read_text()
    print("isolated local plugin installation and removal OK")
    call(sys.executable, package, "archive", root/"release", spec)
    archive, = (root/"release").glob("*.tar.gz")
    with tarfile.open(archive, "r:gz") as tar:
        assert tar.getnames() == ["codex-harness", "LICENSE", "THIRD_PARTY_NOTICES.txt"]
        assert all(entry.isreg() for entry in tar)
        assert tar.extractfile("codex-harness").read() == binary.read_bytes()
        assert tar.getmember("codex-harness").mode == 0o755
        for name in ["LICENSE", "THIRD_PARTY_NOTICES.txt"]:
            assert tar.extractfile(name).read() == (ROOT/name).read_bytes()
    tracked = set(call("git", "-C", ROOT, "ls-files", "-z", "--", "codex/skills/sol").split("\0"))
    staged = local/"harness"
    payload = {str(p.relative_to(staged)) for p in (staged/"codex/skills/sol").rglob("*") if p.is_file()}
    if payload <= tracked:
        call(sys.executable, package, "plugin", source/"harness", spec)
    else:
        # Before committing new bridge files, release packaging must still reject an incomplete index.
        rejected = subprocess.run([sys.executable, package, "plugin", root/"incomplete", spec],
                                  cwd=root, env=env, capture_output=True, timeout=60)
        assert rejected.returncode == 1 and b"Missing Sol bridge component" in rejected.stderr
        print("release correctly rejected untracked components, testing the local payload")
        shutil.copytree(staged, source/"harness")
    git("init", "-b", "dist/v0.2.0")
    git("config", "user.name", "Demo")
    git("config", "user.email", "test@example.com")
    paths = sorted(str(p.relative_to(source)) for p in source.rglob("*") if p.is_file() and ".git" not in p.parts)
    git("add", "--", *paths)
    git("commit", "-m", "Test plugin payload")
    sha = git("rev-parse", "HEAD")
    (source/"harness/newer.txt").write_text("Not part of the pinned commit")
    git("add", "--", "harness/newer.txt")
    git("commit", "-m", "Advance the simulated distribution branch")
    git("switch", "--orphan", "feat/test-catalog")
    manifest = source/".agents/plugins/marketplace.json"
    manifest.parent.mkdir(parents=True)
    def point_at(revision):
        manifest.write_text(call(sys.executable, ROOT/"scripts/package.py", "catalog", revision))
        git("add", "--", ".agents/plugins/marketplace.json")
        git("commit", "-m", "Test catalog")
    point_at("0"*40)
    call(binary, "setup", "--yes", expect=1)
    first, = (config/"harness-setup").glob("before-*.toml")
    assert first.read_text() == PRIOR
    assert (config/"config.toml").read_text().strip() == PRIOR.strip()
    assert ID not in call("codex", "plugin", "list", "--json")
    print("unavailable payload restored previous registration")
    point_at(sha)
    fresh = root/"新規"
    fresh.mkdir()
    fresh_env = dict(env, HOME=str(fresh), CODEX_HOME=str(fresh/".codex"))
    run(binary, "setup", "--yes", env=fresh_env, cwd=fresh)
    run(binary, "status", env=fresh_env, cwd=fresh)
    run(binary, "uninstall", "--yes", env=fresh_env, cwd=fresh)
    assert MARKET not in (fresh/".codex/config.toml").read_text()
    print("first run without an existing Codex home OK")
    duplicate = home/".agents/plugins/marketplace.json"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_bytes(manifest.read_bytes())
    checkpoint = (config/"config.toml").read_bytes()
    call(binary, "setup", "--yes", expect=1)
    assert (config/"config.toml").read_bytes() == checkpoint
    duplicate.rename(duplicate.with_name("saved.json"))
    print("unrelated home marketplace left intact")
    backups = set((config/"harness-setup").glob("before-*.toml"))
    call(binary, "setup", data="はい\n")
    assert "登録済み" in call(binary, "--codex-home", "home/.codex", "status")
    backup, = set((config/"harness-setup").glob("before-*.toml")) - backups
    assert backup.read_text().strip() == PRIOR.strip() and backup.stat().st_mode & 0o777 == 0o600
    assert "登録済み" in call(binary, "setup", "--yes")
    assert "/hooks" in call(binary, "status")
    with (config/"config.toml").open("a") as file:
        file.write('\n[projects."test"]\ntrust_level = "untrusted"\n')
    call(binary, "uninstall", "--yes")
    after = (config/"config.toml").read_text()
    assert "untrusted" in after and MARKET not in after and PRIOR.strip() in after
    assert (config/"harness-setup").stat().st_mode & 0o777 == 0o700
    print("Japanese setup, backup, repeated setup, removal and user edits OK")
    call("codex", "plugin", "marketplace", "add", REPO)
    call(binary, "setup", "--yes")
    call(binary, "uninstall", "--yes")
    assert MARKET in (config/"config.toml").read_text() and ID not in (config/"config.toml").read_text()
    call("codex", "plugin", "marketplace", "remove", MARKET)
    print("pre-existing marketplace preserved")
    call("codex", "plugin", "marketplace", "add", REPO)
    receipt = json.loads(call("codex", "plugin", "add", ID, "--json"))
    assert receipt["pluginId"] == ID
    install = Path(receipt["installedPath"])
    inspect_codex(env, root)
    assert all(p.read_bytes() == b for p,b in before.items() if p.name != "config.toml")
    assert not (install/"AGENTS.md").exists()
    assert not (install/"rules").exists()
    assert not (install/"agents").exists()
    assert not (install/"config.toml").exists()
    assert not (install/".git").exists()
    assert not (install/"newer.txt").exists()
    assert (install/"THIRD_PARTY_NOTICES.txt").read_bytes() == (ROOT/"THIRD_PARTY_NOTICES.txt").read_bytes()
    assert (install/"bin"/f"{os_name}-{arch}"/"codex-harness").read_bytes() == binary.read_bytes()
    call("codex", "plugin", "marketplace", "upgrade", MARKET)
    call("codex", "plugin", "add", ID)
    assert "登録済み" in call(binary, "status")
    assert (install/"bin/harness").is_file()
    hooks = json.loads((install/"hooks/hooks.json").read_text())["hooks"]
    def hook(event, fixture, code=0, cwd=root):
        definition = hooks[event][0]["hooks"][0]
        out = run("/bin/sh", "-c", definition["command"], env=dict(env,PLUGIN_ROOT=str(install)),
                  cwd=cwd, expect=code, data=(ROOT/"tests/fixtures"/fixture).read_text())
        return out
    runner = install/"bin/harness"
    bridge = install/"codex/skills/sol/scripts/bridge.py"
    assert "Sol" in call(sys.executable, "-I", "-B", bridge, "--help")
    project = root/"project"
    call("git", "init", "-b", "feat/demo", project)
    def sol(*args, expect=0, data=""):
        return json.loads(run(sys.executable, "-I", "-B", bridge, *args, env=env, cwd=project, expect=expect,
                              data=data))
    assert sol("doctor", "--bin", root/"no-sol", expect=1)["error"]["code"] == "sol_unavailable"
    (project/"go.mod").write_text("module example.com/demo\n")
    assert "go test ./..." in run(runner, "suggest", env=env, cwd=project)
    assert json.loads(run(runner, "project-layout", env=env, cwd=project)) == {
        "project_rel": ".", "verify": ".codex/verify.sh"}
    assert not (config/"harness-plugin").exists()
    hook("PreToolUse", "pre_tool_safe_command.json")
    assert json.loads(call(runner, "doctor", "--json"))["ok"]
    hook("PreToolUse", "pre_tool_git_add_all.json", 2)
    summary = json.loads(call(runner, "telemetry", "summary", "--json"))
    assert summary["by_decision"] == {"allow": 1, "block": 1}
    stub = root/"sol"
    stub.write_text(STUB)
    stub.chmod(0o755)
    (root/"code").write_text("0")
    for name in ["base", "response"]:
        (root/name).write_text(json.dumps(CAPS))
    assert not sol("doctor", "--bin", stub)["enabled"]
    assert sol("enable", "--bin", stub)["enabled"]
    assert sol("list")["data"]["total"] == 0
    assert (bridge.parent.parent/"references/progress.md").is_file()
    assert sol("works")["works"] == []
    plan = dict(goal="fixture", steps=[dict(id="a", name="確認", check="テスト")])
    assert sol("track", "demo", "--revision", "0", data=json.dumps(plan))["revision"] == 1
    assert sol("dashboard", "demo", "--work", "--json")["counts"] == {"ready": 1}
    assert not (project/"sol-bridge").exists()
    start = run(runner, "hook", "session-start", env=env, cwd=project,
                data=json.dumps(dict(session_id="initial", cwd=str(project), source="startup")))
    assert not start, "Registration must leave ordinary parent conversations alone"
    policy_file = install/"codex/skills/sol/agents/openai.yaml"
    assert "allow_implicit_invocation: false" in policy_file.read_text()
    combined = json.loads(run("bash", install/"codex/skills/harness-reflect/scripts/summarize.sh", "1", "--sol",
                              env=env, cwd=project))
    assert combined["hooks"]["pre_tool_blocks"] == 1 and combined["hooks"]["by_role"]["sol_parent"] == 1
    assert combined["sol"]["cases_active"] == 0
    assert not sol("disable")["enabled"]
    assert sol("works", expect=1)["error"]["code"] == "not_enabled"
    isolated = root/"fresh config"
    private = root/"private registration"
    private.mkdir(mode=0o700)
    env.update(CODEX_HOME=str(isolated), SOL_BRIDGE_DIR=str(private))
    assert not sol("doctor", "--read-only")["enabled"]
    assert not isolated.exists()
    external = sol("enable", "--bin", stub)
    assert external["runtime"]["installation"] == "plugin"
    assert external["runtime"]["registration_source"] == "explicit"
    assert sol("doctor", "--read-only")["enabled"]
    # Even before the first hook has left state or telemetry, do not reset a lost policy.
    external_policy = isolated/"harness-plugin/harness-policy.toml"
    saved = external_policy.rename(isolated/"saved-policy")
    assert sol("list", expect=1)["error"]["code"] == "guard_unavailable"
    call(runner, "telemetry", "summary", "--json", expect=2)
    assert not external_policy.exists()
    saved.rename(external_policy)
    start = run(runner, "hook", "session-start", env=env, cwd=project,
                data=json.dumps(dict(session_id="external", cwd=str(project), source="startup")))
    assert not start.strip()
    assert sol("list")["data"]["total"] == 0
    assert not sol("disable")["enabled"]
    del env["SOL_BRIDGE_DIR"]
    env["CODEX_HOME"] = str(config)
    assert not (config/"harness-policy.toml").exists()
    assert not (config/"telemetry").exists()
    policy = config/"harness-plugin/harness-policy.toml"
    assert policy.stat().st_mode & 0o777 == 0o600
    with policy.open("a") as f:
        f.write("\n# User edit\n")
    report = call("bash", install/"codex/skills/harness-reflect/scripts/summarize.sh", "1")
    assert "GIT_ADD_ALL: 1" in report
    assert policy.read_text().endswith("# User edit\n")
    policy.rename(policy.with_name("saved.toml"))
    call(runner, "telemetry", "summary", "--json", expect=2)
    assert not policy.exists()
    policy.mkdir()
    call(runner, "telemetry", "summary", "--json", expect=2)
    assert not list(policy.iterdir())
    policy.rmdir()
    policy.with_name("saved.toml").rename(policy)
    call("bash", install/"codex/skills/project-init/scripts/scaffold.sh", project)
    verify = project/".codex/verify.sh"
    call(verify, "--fast", expect=78)
    call(verify, "--full", expect=78)
    hook("Stop", "stop.json", cwd=project)
    verify.write_text('#!/bin/sh\ntest "$(cat result.txt)" = pass\n')
    for expected, value in [(1, "fail"), (0, "pass")]:
        (project/"result.txt").write_text(value)
        for mode in ["--fast", "--full"]:
            run(verify, mode, cwd=project, env=env, expect=expected)
        hook("Stop", "stop.json", cwd=project)
    summary = json.loads(call(runner, "telemetry", "summary", "--json"))
    assert summary["verification_outcomes"] == {"not_run": 1, "failed": 1, "passed": 1}, summary
    print("pinned bundle, suggestions and Stop outcomes for unset, fail and pass OK")
    call("codex", "plugin", "remove", ID)
    call("codex", "plugin", "marketplace", "remove", MARKET)
    assert not install.exists()
    assert policy.read_text().endswith("# User edit\n")
    print("native install, packaged hook decisions, telemetry, project template and removal OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="harness plugin 日本語 ") as tmp:
        full_install(Path(tmp).resolve(), args.binary.resolve(strict=True))
        test(Path(tmp).resolve(), args.binary.resolve(strict=True))
