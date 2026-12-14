"""Check a registration without running model, project or task commands."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

from budget import lease, limits
from protocol import Client, Stop, count, decode, digest, is_hash, regular, require, search_path, sha


def check_directory(directory, code, *, private=False):
    info = directory.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & (0o077 if private else 0o022), code)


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


def read_config(path):
    check_directory(path.parent, "unsafe_config", private=True)
    info = path.lstat()
    require(info.st_uid == os.getuid() and info.st_nlink == 1 and not info.st_mode & 0o077, "unsafe_config")
    raw = regular(path, 8192, "unsafe_config")
    config = decode(raw)
    require(config["version"] == 1 and is_hash(config["project_id"]) and count(config["timeout"])
            and 1 <= config["timeout"] <= 3600, "invalid_config")
    return config, sha(raw)


def configured(root, path, *, read_only=False):
    require(path.is_file() and not path.is_symlink(), "not_enabled")
    config, registration = read_config(path)
    require(config.get("root", str(root)) == str(root), "wrong_project")
    state = Path(config["state"])
    if "SOL_STATE_DIR" in os.environ:
        request = Path(os.environ["SOL_STATE_DIR"])
        require(request.is_absolute() and request.resolve() == state, "state_changed")
    if "anchor" in config:
        require(state.is_dir() and state.resolve() == state, "state_changed")
        check_directory(state, "state_changed")
        anchor = binding(state, config["project_id"])
        require(anchor == config["anchor"], "state_changed")
    if not read_only:
        require(path.stat().st_mode & 0o200 and os.access(path, os.R_OK | os.W_OK), "registration_read_only")
        if "anchor" in config:
            require(os.access(state / (".sol-bridge-" + config["project_id"]), os.R_OK | os.W_OK),
                    "storage_error")
    client = Client(config["binary"], root, state, config["project_id"], config["timeout"],
                    read_only=read_only, config=config)
    client.registration = registration
    client.limits = limits(config.get("limits", {}))
    return client


def binding(state, identity, *, create=False):
    """One stable inode for the same project and store, also across Codex installations."""
    path = state / (".sol-bridge-" + identity)
    try:
        if create:
            flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
            fd = os.open(path, flags, 0o600)
            os.close(fd)
        meta = path.lstat()
    except OSError as exc:
        raise Stop("storage_error" if create else "state_changed") from exc
    require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and meta.st_uid == os.getuid()
            and not meta.st_mode & 0o077 and meta.st_size == 0, "unsafe_state")
    return digest([meta.st_dev, meta.st_ino])


def diagnose(client, path, *, prepare=False, sandbox=False):
    from acceptance import verification
    full_check = "project"
    if "harness_root" in client.config:
        verification(client)
        full_check = "outer"
    else:
        try:
            verification(client)
        except (OSError, Stop):
            full_check = "unavailable"
    if path.parent.exists():
        check_directory(path.parent, "unsafe_config", private=True)
    writable(path.parent, "registration_read_only")
    if client.state.exists():
        check_directory(client.state, "storage_error")
    writable(client.state, "storage_error")
    runtime = dict(sol_probe="unsupported", sandbox="untested", temporary="ok", full_check=full_check,
                   installation="plugin" if path.parent.parent.name == "harness-plugin" else "global",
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
        state = (Path(os.environ["SOL_STATE_DIR"]) if "SOL_STATE_DIR" in os.environ else
                 Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "sol-dev-harness")
        timeout = int(opts.get("timeout", "900"))
        require(state.is_absolute() and 1 <= timeout <= 3600, "invalid_config", 2)
        client = Client(Path(binary).resolve(), root, state.resolve(), timeout=timeout)
        client.limits = limits({k.removesuffix("-limit"): int(v) for k, v in opts.items()
                                if k not in ("bin", "timeout", "sandbox", "harness-root")})
    if "harness-root" in opts:
        outer = Path(opts["harness-root"])
        require(outer.is_absolute(), "invalid_harness_root", 2)
        require(not enabled or client.config.get("harness_root") == str(outer), "already_configured")
        client.config["harness_root"] = str(outer)
    prepare = action == "enable" and not enabled
    runtime = diagnose(client, path, prepare=prepare, sandbox=opts.get("sandbox", False))
    doc = client.call("list", None, "--limit", "100")
    rows = doc["data"]["cases"]
    require(all("error" not in row for row in rows), "storage_error")
    runtime.update(cases_checked=len(rows), cases_total=doc["data"]["total"])
    identity = doc["project_id"]
    if prepare:
        client.state.mkdir(parents=True, exist_ok=True, mode=0o700)
        check_directory(client.state, "storage_error")
        config = dict(version=1, binary=str(client.binary), state=str(client.state), project_id=identity,
                      timeout=client.timeout, limits=client.limits, root=str(root), home=str(Path.home().resolve()),
                      bins=client.env["PATH"].split(os.pathsep), guard=client.program(),
                      anchor=binding(client.state, identity, create=True))
        if "harness_root" in client.config:
            config["harness_root"] = client.config["harness_root"]
        if "SOL_TMPDIR" in os.environ:
            config["scratch"] = client.env["SOL_TMPDIR"]
        if runtime["sol_probe"] == "ok":
            config["state_id"] = client.state_id
        publish(path, config)
        enabled = True
    runtime["registration_bound"] = prepare or "anchor" in client.config
    return {"enabled": enabled, "project_id": identity, "schema_version": 1, "runtime": runtime,
            "capabilities": client.caps, "timeout": client.timeout, "limits": client.limits}
