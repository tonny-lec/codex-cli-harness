"""Check one Sol v1 registration without running tools. Only binding(create=True) writes."""
import hashlib
import os
from pathlib import Path
import stat

from protocol import PLUGIN, Stop, count, decode, digest, is_hash, outside_project, regular, require, sha, strings


def policy_home():
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
    require(home.is_absolute(), "invalid_home")
    return (home / "harness-plugin" if PLUGIN else home).resolve()


def source():
    return "explicit" if "SOL_BRIDGE_DIR" in os.environ else "default"


def check_directory(directory, code, *, private=False):
    info = directory.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & (0o077 if private else 0o022), code)


def state_location(root):
    state = (Path(os.environ["SOL_STATE_DIR"]) if "SOL_STATE_DIR" in os.environ else
             Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "sol-dev-harness")
    require(state.is_absolute(), "unsafe_state")
    state = state.resolve()
    require(outside_project(state, root), "unsafe_state")
    if state.exists():
        check_directory(state, "storage_error")
    return state


def location(root):
    home = policy_home()
    require(Path.home().is_absolute() and not Path.home().resolve().is_relative_to(root), "invalid_home")
    directory = Path(os.environ["SOL_BRIDGE_DIR"]) if source() == "explicit" else home / "sol-bridge"
    if not directory.is_absolute():
        raise Stop("unsafe_home", reason="relative")
    if home.is_relative_to(root):
        raise Stop("unsafe_home", reason="in_project", next="CODEX_HOME はプロジェクトの外に置いてください")
    if directory.is_symlink():
        raise Stop("unsafe_home", reason="symlink")
    resolved = directory.resolve()
    if directory.is_relative_to(root) or resolved.is_relative_to(root):
        raise Stop("unsafe_home", reason="in_project")
    directory = resolved
    if not outside_project(directory, root):
        raise Stop("unsafe_home", reason="git_managed")
    if directory.exists():
        check_directory(directory, "unsafe_config", private=True)
    elif source() == "explicit":
        # The nearest existing parent must be safe for creation, including during doctor.
        parent = directory.parent
        while not parent.exists():
            parent = parent.parent
        check_directory(parent, "unsafe_config")
    st = root.stat()
    path = directory / f"{st.st_dev}-{st.st_ino}.json"
    require(not path.is_symlink() and (not path.exists() or path.is_file()), "unsafe_config")
    return path


def read_config(path):
    check_directory(path.parent, "unsafe_config", private=True)
    info = path.lstat()
    require(info.st_uid == os.getuid() and info.st_nlink == 1 and not info.st_mode & 0o077, "unsafe_config")
    raw = regular(path, 8192, "unsafe_config")
    config = decode(raw)
    require(isinstance(config, dict) and {"version", "project_id", "timeout", "binary", "state"} <= config.keys()
            and count(config["version"]) and config["version"] == 1 and is_hash(config["project_id"])
            and count(config["timeout"]) and 1 <= config["timeout"] <= 3600, "invalid_config")
    for key in ("binary", "state", "guard", "root", "home", "codex_home", "scratch", "harness_root"):
        if key in config:
            value = config[key]
            require(isinstance(value, str) and "\0" not in value and Path(value).is_absolute(), "invalid_config")
    require(strings(config.get("bins", [])) and all(is_hash(config[k]) for k in ("anchor", "state_id", "workspace_sha256") if k in config),
            "invalid_config")
    return config, sha(raw)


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


def project_identity(root):
    # A device/inode pair alone cannot detect a rename. Match Sol v1's canonical project digest.
    st = root.stat()
    return digest([os.fsencode(root).hex(), st.st_dev, st.st_ino])


def registration(root, path, *, workspace=None, disabling=False):
    """Check local identity before trusting even the program named by a registration."""
    require(path.is_file() and not path.is_symlink(), "not_enabled")
    config, signature = read_config(path)
    if disabling and "workspace_sha256" in config:
        # The old profile may have been removed or changed. Never follow its new selection.
        require(config.get("harness_root") == str(root) and "root" in config, "wrong_project")
        root = Path(config["root"])
    else:
        require(config.get("workspace_sha256") == (workspace.binding if workspace else None)
                and (not workspace or config.get("harness_root") == str(workspace.base)), "layout_changed")
    require(config.get("root", str(root)) == str(root), "wrong_project")
    require(config["project_id"] == project_identity(root), "wrong_project")
    require("codex_home" not in config or config["codex_home"] == str(policy_home()), "home_changed")
    require("home" not in config or config["home"] == str(Path.home().resolve()), "home_changed")
    state = Path(config["state"])
    if "SOL_STATE_DIR" in os.environ:
        request = Path(os.environ["SOL_STATE_DIR"])
        require(request.is_absolute() and request.resolve() == state, "state_changed")
    require(state.is_absolute() and state.resolve() == state and outside_project(state, root), "unsafe_state")
    if "anchor" in config or source() == "explicit":
        require(state.is_dir(), "state_changed")
    if state.exists():
        check_directory(state, "state_changed")
    if "anchor" in config:
        require(binding(state, config["project_id"]) == config["anchor"], "state_changed")
    if "state_id" in config or (source() == "explicit" and "anchor" not in config):
        # Match Sol v1's private project folder without opening a database or launching Sol.
        project = state / hashlib.sha256(os.fsencode(root)).hexdigest()[:24]
        try:
            check_directory(project, "storage_error", private=True)
            meta = project.lstat()
        except OSError as exc:
            raise Stop("storage_error") from exc
        if "state_id" in config:
            require(config["state_id"] == digest([meta.st_dev, meta.st_ino]), "storage_error")
    return config, signature
