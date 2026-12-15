"""Check a registration without running model, project or task commands."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import tempfile

from acceptance import FULL_HINT, inspect_verification
from budget import lease, limits
from protocol import (Client, PLUGIN, Stop, dedicated_scratch, is_hash, require, scratch_hint, search_path,
                      sol_executable, storage_parent, temporary)
from registration import (binding, check_directory, policy_home, project_identity, read_config,
                          registration, source, state_location)


def writable(directory, code):
    """Use an isolated sibling when the user hasn't enabled this installation yet."""
    try:
        parent = storage_parent(directory)
        with tempfile.TemporaryDirectory(prefix=".bridge-probe-", dir=parent) as folder:
            test = Path(folder) / "trial"
            with test.open("xb") as stream:
                fcntl.lockf(stream, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, 2**62)
            test.replace(test.with_name("checked"))
    except OSError as exc:
        raise Stop(code) from exc


def configured(root, path, stack, *, read_only=False, workspace=None):
    config, signature = registration(root, path, workspace=workspace)
    state = Path(config["state"])
    if not read_only:
        require(path.stat().st_mode & 0o200 and os.access(path, os.R_OK | os.W_OK), "registration_read_only")
        if "anchor" in config:
            require(os.access(state / (".sol-bridge-" + config["project_id"]), os.R_OK | os.W_OK),
                    "storage_error")
    bounds = limits(config.get("limits", {}))
    client = Client(config["binary"], root, state, config["project_id"], config["timeout"],
                    probes=None if read_only else stack, config=config, workspace=workspace)
    client.registration = signature
    client.limits = bounds
    return client


def select_harness(config, opts, enabled, workspace):
    if workspace:
        config["workspace_sha256"] = workspace.binding
        config["harness_root"] = str(workspace.base)
    if "harness-root" in opts:
        outer = Path(opts["harness-root"])
        require(outer.is_absolute(), "invalid_harness_root", 2)
        require(not enabled or config.get("harness_root") == str(outer), "already_configured")
        config["harness_root"] = str(outer)


def full_check(root, config, client=None):
    try:
        return inspect_verification(root, config, client=client)[3]
    except (OSError, Stop) as exc:
        if ("workspace_sha256" in config and isinstance(exc, Stop)
                and exc.output["error"]["code"] == "full_check_required"):
            return "unavailable"
        if "harness_root" in config:
            raise
        return "unavailable"


def report(runtime, **details):
    runtime["full_check_execution"] = "untested"
    hints = []
    if runtime.get("sol_binary") == "unavailable":
        hints.append("登録した Sol の場所、実行権限と接続を確認してください")
    if runtime.get("temporary") == "unavailable":
        hints.append(scratch_hint(runtime["scratch_rejections"]))
    if runtime["full_check"] == "unconfirmed":
        hints.append(FULL_HINT)
    if hints:
        details["next"] = "。".join(hints)
    elif details.get("read_only") and not details["enabled"]:
        details["next"] = "以前の登録があれば SOL_BRIDGE_DIR を照合してください。新規の場合は通常の doctor で確認します"
    return dict(runtime=runtime, **details)


def local_report(root, path, opts, workspace=None):
    """No Client here: even constructing one invokes the guard and Sol."""
    enabled = path.exists()
    if enabled:
        config = registration(root, path, workspace=workspace)[0]
        limits(config.get("limits", {}))
        state = Path(config["state"])
    else:
        state = state_location(root)
        config = {}
    select_harness(config, opts, enabled, workspace)
    runtime = dict(installation="plugin" if PLUGIN else "global", registration_source=source(),
                   registration="matched" if enabled else "missing", registration_bound="anchor" in config,
                   full_check=full_check(root, config), git="untested", codex="untested",
                   storage="untested", locks="untested", sol_probe="untested", sandbox="untested", guard="untested")
    if enabled:
        runtime["sol_binary"] = "found" if sol_executable(Path(config["binary"]), root) else "unavailable"
    tmp, scratch = temporary(root, state, dedicated_scratch(config))
    runtime.update(scratch, temporary="untested" if tmp else "unavailable")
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
    runtime.update(client.scratch)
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
        if data["temporary"] != "ok":
            raise Stop("unsafe_tmpdir", reason="sol_probe", **client.scratch,
                       next="ハーネスの試し書き後に Sol の一時領域検査で停止しました。両者の権限と接続を確認してください")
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


def setup(action, opts, root, path, stack, workspace=None):
    enabled = path.exists()
    require(not path.is_symlink(), "unsafe_config")
    if action == "disable":
        if enabled:
            require(path.is_file(), "unsafe_config")
            if source() == "explicit":
                registration(root, path, disabling=True)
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
        client = configured(root, path, stack, workspace=workspace)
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
        client = Client(Path(binary).resolve(), root, state, timeout=timeout, probes=stack, workspace=workspace)
        client.limits = limits({k.removesuffix("-limit"): int(v) for k, v in opts.items()
                                if k not in ("bin", "timeout", "sandbox", "harness-root")})
    select_harness(client.config, opts, enabled, workspace)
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
        for key in ("harness_root", "workspace_sha256"):
            if key in client.config:
                config[key] = client.config[key]
        if "SOL_TMPDIR" in os.environ:
            config["scratch"] = client.env["SOL_TMPDIR"]
        if runtime["sol_probe"] == "ok":
            config["state_id"] = client.state_id
        publish(path, config)
        enabled = True
    runtime["registration_bound"] = prepare or "anchor" in client.config
    return report(runtime, enabled=enabled, project_id=identity, schema_version=1,
                  capabilities=client.caps, timeout=client.timeout, limits=client.limits)
