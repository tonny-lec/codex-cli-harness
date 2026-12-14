"""Check a registration without running model, project or task commands."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import tempfile

from acceptance import FULL_HINT, inspect_verification
from budget import lease, limits
from protocol import Client, PLUGIN, Stop, dedicated_scratch, is_hash, require, search_path, sol_executable, temporary
from registration import (binding, check_directory, policy_home, project_identity, read_config,
                          registration, source, state_location)


def writable(directory, code):
    """Use an isolated sibling when the user hasn't enabled this installation yet."""
    try:
        parent = directory
        while not parent.exists():
            parent = parent.parent
        with tempfile.TemporaryDirectory(prefix=".bridge-probe-", dir=parent) as folder:
            test = Path(folder) / "trial"
            with test.open("xb") as stream:
                fcntl.lockf(stream, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, 2**62)
            test.replace(test.with_name("checked"))
    except OSError as exc:
        raise Stop(code) from exc


def configured(root, path, *, read_only=False):
    config, signature = registration(root, path)
    state = Path(config["state"])
    if not read_only:
        require(path.stat().st_mode & 0o200 and os.access(path, os.R_OK | os.W_OK), "registration_read_only")
        if "anchor" in config:
            require(os.access(state / (".sol-bridge-" + config["project_id"]), os.R_OK | os.W_OK),
                    "storage_error")
    bounds = limits(config.get("limits", {}))
    client = Client(config["binary"], root, state, config["project_id"], config["timeout"],
                    read_only=read_only, config=config)
    client.registration = signature
    client.limits = bounds
    return client


def select_harness(config, opts, enabled):
    if "harness-root" in opts:
        outer = Path(opts["harness-root"])
        require(outer.is_absolute(), "invalid_harness_root", 2)
        require(not enabled or config.get("harness_root") == str(outer), "already_configured")
        config["harness_root"] = str(outer)


def full_check(root, config, client=None):
    try:
        return inspect_verification(root, config, client=client)[3]
    except (OSError, Stop):
        if "harness_root" in config:
            raise
        return "unavailable"


def report(runtime, **details):
    runtime["full_check_execution"] = "untested"
    if runtime.get("sol_binary") == "unavailable":
        details["next"] = "登録した Sol の場所、実行権限と接続を確認してください"
    elif runtime["full_check"] == "unconfirmed":
        details["next"] = FULL_HINT
    elif runtime.get("temporary") == "unavailable":
        details["next"] = "作業前に SOL_TMPDIR の指定と接続を確認してください。書き込みは試していません"
    elif details.get("read_only") and not details["enabled"]:
        details["next"] = "以前の登録があれば SOL_BRIDGE_DIR を照合してください。新規の場合は通常の doctor で確認します"
    return dict(runtime=runtime, **details)


def local_report(root, path, opts):
    """No Client here: even constructing one invokes the guard and Sol."""
    enabled = path.exists()
    if enabled:
        config = registration(root, path)[0]
        limits(config.get("limits", {}))
    else:
        state_location(root)
        config = {}
    select_harness(config, opts, enabled)
    runtime = dict(installation="plugin" if PLUGIN else "global", registration_source=source(),
                   registration="matched" if enabled else "missing", registration_bound="anchor" in config,
                   full_check=full_check(root, config), git="untested", codex="untested",
                   storage="untested", locks="untested", sol_probe="untested", sandbox="untested", guard="untested")
    if enabled:
        runtime["sol_binary"] = "found" if sol_executable(Path(config["binary"]), root) else "unavailable"
    scratch = dedicated_scratch(config)
    runtime["temporary"] = "unavailable" if scratch is not None and not temporary(root, scratch, True) else "untested"
    return report(runtime, read_only=True, enabled=enabled)


def diagnose(client, path, *, prepare=False, sandbox=False):
    mode = full_check(client.root, client.config, client)
    if path.parent.exists():
        check_directory(path.parent, "unsafe_config", private=True)
    writable(path.parent, "registration_read_only")
    if client.state.exists():
        check_directory(client.state, "storage_error")
    writable(client.state, "storage_error")
    runtime = dict(sol_probe="unsupported", sandbox="untested", temporary="ok", full_check=mode,
                   installation="plugin" if PLUGIN else "global", registration_source=source(),
                   storage="untested", locks="untested", registration="ok", guard="ok", home="ok")
    if "scratch" in client.config or "SOL_TMPDIR" in os.environ:
        runtime["scratch_source"] = "dedicated"
    else:
        first = next((os.environ[k] for k in ("TMPDIR", "TEMP", "TMP") if os.getenv(k)), None)
        runtime["scratch_source"] = "system" if not first else "fallback"
        if first and os.path.realpath(first) == client.env["TMPDIR"] and os.path.isabs(first):
            runtime["scratch_source"] = "inherited"
    for name in ("git", "codex"):
        runtime[name] = "ok" if shutil.which(name, path=client.env["PATH"]) else "unavailable"
    if "runtime_probe" in client.caps["features"]:
        args = ["--probe"]
        if prepare:
            args.append("--prepare-state")
        if sandbox:
            args.append("--sandbox")
        data = client.call("capabilities", None, *args)["data"]["runtime"]
        for name in ("temporary", "storage", "locks", "git", "codex", "sandbox", "home"):
            require(data[name] in ("ok", "unavailable", "untested", "timeout"), "invalid_response")
            runtime[name] = data[name]
        require(data["storage"] == "ok", "storage_error")
        require(data["locks"] == "ok", "locking_unavailable")
        require(data["temporary"] == "ok", "unsafe_tmpdir")
        require(not prepare or is_hash(data["state_id"]), "storage_error")
        runtime["sol_probe"] = "ok"
        client.state_id = data["state_id"]
    elif sandbox:
        raise Stop("probe_unsupported")
    return runtime


def publish(path, config):
    data = json.dumps(config, separators=(",", ":")).encode()
    require(len(data) <= 8192, "config_too_large")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    check_directory(path.parent, "unsafe_config", private=True)
    with tempfile.NamedTemporaryFile(dir=path.parent) as temp:
        temp.write(data)
        temp.flush()
        try:
            os.link(temp.name, path)
        except FileExistsError as exc:
            raise Stop("already_configured") from exc


def setup(action, opts, root, path):
    enabled = path.exists()
    require(not path.is_symlink(), "unsafe_config")
    if action == "disable":
        if enabled:
            require(path.is_file(), "unsafe_config")
            if source() == "explicit":
                registration(root, path)
            with lease(path, action):
                path.unlink()
        return {"enabled": False}
    if enabled and "bin" in opts:
        candidate = Path(opts["bin"])
        require(candidate.is_absolute(), "sol_unavailable")
        same = str(candidate.resolve()) == read_config(path)[0]["binary"]
        require(same or action == "doctor", "already_configured")
        enabled = same
    if enabled:
        client = configured(root, path)
        if action == "enable":
            for name, value in opts.items():
                if name not in ("bin", "harness-root"):
                    bound = client.timeout if name == "timeout" else client.limits[name.removesuffix("-limit")]
                    require(int(value) == bound, "already_configured")
    else:
        bins = search_path(root)
        binary = opts.get("bin") or (bins and shutil.which("sol", path=bins))
        require(binary and Path(binary).is_absolute(), "sol_unavailable")
        state = state_location(root)
        timeout = int(opts.get("timeout", "900"))
        require(1 <= timeout <= 3600, "invalid_config", 2)
        client = Client(Path(binary).resolve(), root, state, timeout=timeout)
        client.limits = limits({k.removesuffix("-limit"): int(v) for k, v in opts.items()
                                if k not in ("bin", "timeout", "sandbox", "harness-root")})
    select_harness(client.config, opts, enabled)
    prepare = action == "enable" and not enabled
    runtime = diagnose(client, path, prepare=prepare, sandbox=opts.get("sandbox", False))
    doc = client.readable_cases(100)
    runtime.update(cases_checked=len(doc["data"]["cases"]), cases_total=doc["data"]["total"])
    identity = doc["project_id"]
    require(identity == project_identity(root), "wrong_project")
    if prepare:
        client.state.mkdir(parents=True, exist_ok=True, mode=0o700)
        check_directory(client.state, "storage_error")
        config = dict(version=1, binary=str(client.binary), state=str(client.state), project_id=identity,
                      timeout=client.timeout, limits=client.limits, root=str(root), home=str(Path.home().resolve()),
                      bins=client.env["PATH"].split(os.pathsep), guard=client.program(),
                      anchor=binding(client.state, identity, create=True))
        if source() == "explicit":
            config["codex_home"] = str(policy_home())
        if "harness_root" in client.config:
            config["harness_root"] = client.config["harness_root"]
        if "SOL_TMPDIR" in os.environ:
            config["scratch"] = client.env["SOL_TMPDIR"]
        if runtime["sol_probe"] == "ok":
            config["state_id"] = client.state_id
        publish(path, config)
        enabled = True
    runtime["registration_bound"] = prepare or "anchor" in client.config
    return report(runtime, enabled=enabled, project_id=identity, schema_version=1,
                  capabilities=client.caps, timeout=client.timeout, limits=client.limits)
