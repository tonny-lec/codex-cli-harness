"""Checked, bounded subprocess boundary for the public sol case v1 protocol."""
from contextlib import ExitStack
from copy import copy
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import shutil
import stat
import subprocess
import tempfile
import time

PACKAGE = Path(__file__).resolve().parents[4]
PLUGIN = (PACKAGE / ".codex-plugin/plugin.json").is_file()

COMMANDS = set("capabilities list create status show history scope refresh study compare note confirm "
               "decide reject withdraw draft plan run verify review checks artifacts".split())
EFFECTS = {"study", "compare", "run", "verify", "review"}
MODEL = "gpt-6.2-sol"
STATUS = set("ready error awaiting_approval needs_scope input_changed research decided planned running "
             "checked failed incomplete interrupted recheck_failed recheck_incomplete recheck_interrupted "
             "superseded artifact_invalid".split())
CHECKS = set("passed failed not_run unavailable skipped no_target running interrupted incomplete "
             "input_changed needs_scope artifact_invalid superseded".split())
COUNTS = ("passed", "failed", "not_run", "unavailable", "skipped", "no_target")
ERRORS = {
    1: set("case_not_found plan_not_found run_not_found item_not_found request_not_found revision_conflict "
           "request_conflict approval_mismatch changed failed limit stalled empty-or-skipped model-blocked "
           "invalid_response scope_violation cli sandbox environment recursive_call artifact_invalid "
           "storage_error error internal_error".split()),
    2: {"invalid_arguments", "invalid_input", "invalid_scope"},
    3: {"approval_required", "confirmation_required"},
    4: set("busy partial_result no_target input_changed superseded incomplete recheck_required".split()),
    124: {"timeout"}, 130: {"interrupted"},
}
MAX_JSON = 16 * 1024 * 1024


class Stop(Exception):
    def __init__(self, code, exit_code=1, **details):
        super().__init__(code)
        self.status = exit_code
        self.output = {"outcome": "incomplete" if exit_code in (3, 4, 124, 130) else "failed",
                       "error": {"code": code}, **details}


def require(ok, code="invalid_response", status=1):
    if not ok:
        raise Stop(code, status)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(obj):
    return sha(json.dumps(obj, sort_keys=True, allow_nan=False).encode())


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate_key")
    return obj


def decode(raw):
    def invalid(_):
        raise Stop("invalid_json")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)
    except (ValueError, RecursionError) as exc:
        raise Stop("invalid_json") from exc


def regular(path, limit, code="unsafe_path"):
    # Inspect before open so special files such as FIFOs cannot block the parent.
    require(path.is_absolute() and path.resolve(strict=True) == path, code)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size <= limit, code)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        require(os.path.samestat(before, os.fstat(stream.fileno())), code)
        data = stream.read(limit + 1)
        require(len(data) == before.st_size, code)
        return data


def count(value):
    return type(value) is int and 0 <= value < 2**63


def ident(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", value)


def is_hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def strings(value):
    return isinstance(value, list) and all(isinstance(x, str) for x in value)


def worker(root=None):
    root = root or Path.cwd()
    return (os.getenv("SOL_ROLE") == "worker" or os.getenv("SOL_DEPTH", "0") != "0" or
            "SOL_PARENT_RUN_ID" in os.environ or
            any((p / ".sol-worker").is_file() for p in (root, *root.parents)))


@dataclass(frozen=True)
class Workspace:
    """Resolve only the explicitly named checkout. Passive diagnosis cannot launch Git or the CLI."""
    base: Path
    root: Path
    project_rel: str
    verify: str
    binding: str

    @classmethod
    def read(cls, base, *, required=False):
        code = "invalid_harness_root" if required else "invalid_layout"
        status = 4 if required else 1
        definition = base / ".codex-harness-profile"
        try:
            definition.lstat()
        except FileNotFoundError:
            require(not required, code, status)
            return None
        require(base.is_absolute() and base.resolve() == base
                and definition.is_file() and not definition.is_symlink(), code, status)
        marker = regular(definition, 4096, code)
        fields = {}
        for line in marker.decode().split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, sep, value = line.partition("=")
            key = key.strip()
            require(sep and key in ("profile", "project_rel") and key not in fields, code, status)
            fields[key] = value.strip()
        profile = fields.get("profile", "standard")
        require(profile in ("standard", "legacy") and fields.get("project_rel"), code, status)
        relative = Path(fields["project_rel"])
        require(not relative.is_absolute(), code, status)
        root = base
        for part in relative.parts:
            if part == "..":
                require(base.is_relative_to(root) and root.parent != root, code, status)
                root = root.parent
            else:
                root /= part
        require((relative == Path(".") or not base.is_relative_to(root))
                and root.resolve() == root and (root / ".git").exists(), code, status)
        verify = "verify.sh" if profile == "legacy" else ".codex/verify.sh"
        meta = base.stat()
        return cls(base, root, fields["project_rel"], verify,
                   digest([str(base), meta.st_dev, meta.st_ino, sha(marker)]))

    def confirm(self, client):
        # The preliminary selection above also keeps executable lookup out of the checkout.
        # Check against Stop's native resolver before any Sol call.
        rc, raw = execute([client.program(), "project-layout"], self.base, client.env, 5, limit=32768)
        require(not rc and decode(raw) == {"project_rel": self.project_rel, "verify": self.verify}
                and Workspace.read(self.base) == self, "invalid_layout")


def outside_project(path, root):
    if path.is_relative_to(root):
        return False
    for parent in (path, *path.parents):
        try:
            (parent / ".git").lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        return False
    return True


def search_path(root, saved=None):
    paths = []
    for raw in saved if saved is not None else os.get_exec_path():
        if not os.path.isabs(raw):
            continue
        try:
            path = Path(raw).resolve(strict=True)
            if (not path.is_dir() or path.is_relative_to(root) or os.pathsep in str(path)
                    or (saved is not None and str(path) != raw)
                    or path.stat().st_mode & 0o002):
                continue
            # No empty component (which means cwd), relative path, or link back into the checkout.
            if any((path / name).resolve().is_relative_to(root) for name in ("python3", "git", "codex", "sol")):
                continue
            paths.append(str(path))
        except (OSError, RuntimeError):
            continue
    return os.pathsep.join(dict.fromkeys(paths))


def scratch_hint(rejections):
    why = ("指定先か上位に .git があると、配下に専用ディレクトリを作っても使えません。既存の .git は削除しないでください。"
           if "git_managed" in rejections.values() else "")
    return (why + "登録済みの SOL_TMPDIR は元の接続を確認してください。新規ならプロジェクト・Git 管理外の"
            "書き込み可能な本人専用領域を SOL_TMPDIR に絶対パスで指定し、doctor --read-only で確認してください")


def storage_parent(path):
    """Probe the nearest existing directory without creating a missing store."""
    while True:
        try:
            path.lstat()
            return path
        except FileNotFoundError:
            if path == path.parent:
                raise
            path = path.parent


def scratch_candidate(root, raw, *, storage, probes):
    if not raw or not os.path.isabs(raw):
        return None, "relative"
    path = storage_parent(Path(raw)) if storage else Path(raw)
    resolved = path.resolve(strict=True)
    if storage and path != resolved:
        return None, "symlink"
    path = resolved
    info = path.stat()
    if not stat.S_ISDIR(info.st_mode):
        return None, "not_directory"
    if path.is_relative_to(root):
        return None, "in_project"
    if not outside_project(path, root):
        return None, "git_managed"
    if storage:
        if info.st_uid != os.getuid() or info.st_mode & 0o022:
            return None, "permissions"
    elif info.st_uid not in (0, os.getuid()) or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX):
        return None, "permissions"
    if not info.st_mode & 0o222 or not os.access(path, os.W_OK | os.X_OK):
        return None, "not_writable"
    if probes is None:
        return path, None
    try:
        if storage:
            # Only the disposable child may be handed to workers and project checks.
            directory = tempfile.TemporaryDirectory(prefix=".sol-tmp-", dir=path)
            return Path(probes.enter_context(directory)), None
        with tempfile.TemporaryDirectory(prefix="sol-probe-", dir=path):
            return path, None
    except OSError:
        return None, "not_writable"


def scratch_candidates(state, explicit):
    # A configured scratch directory is a binding, never a hint.
    if explicit is not None:
        return {"SOL_TMPDIR": explicit}
    inherited = {k: os.environ[k] for k in ("TMPDIR", "TEMP", "TMP") if os.getenv(k)}
    return {**inherited, "/tmp": "/tmp", "/var/tmp": "/var/tmp", "state": state}


def temporary(root, state, explicit, *, probes=None):
    """Inspect fixed candidates. Only a live command's ExitStack permits writes."""
    rejected, seen = {}, {}
    for name, raw in scratch_candidates(state, explicit).items():
        if name != "state" and raw in seen:
            rejected[name] = rejected[seen[raw]]
            continue
        seen[raw] = name
        try:
            path, reason = scratch_candidate(root, raw, storage=name == "state", probes=probes)
        except FileNotFoundError:
            reason = "missing"
        except (OSError, RuntimeError):
            reason = "inaccessible"
        if reason:
            rejected[name] = reason
            continue
        if name == "state":
            source = "state"
        elif explicit is not None:
            source = "dedicated"
        elif rejected:
            source = "fallback"
        else:
            source = "system" if name.startswith("/") else "inherited"
        return path, dict(scratch_source=source, scratch_rejections=rejected)
    if probes is None:
        return None, dict(scratch_source="unavailable", scratch_rejections=rejected)
    raise Stop("unsafe_tmpdir", reason=rejected.get("SOL_TMPDIR", "no_candidate"),
               scratch_rejections=rejected, next=scratch_hint(rejected))


def dedicated_scratch(saved):
    explicit = saved.get("scratch", os.getenv("SOL_TMPDIR"))
    if "scratch" in saved and "SOL_TMPDIR" in os.environ:
        current = Path(os.environ["SOL_TMPDIR"])
        require(current.is_absolute() and str(current.resolve()) == explicit, "scratch_changed")
    return explicit


def sol_executable(binary, root):
    return (binary.is_absolute() and binary.is_file() and os.access(binary, os.X_OK)
            and binary.resolve() == binary and not binary.is_relative_to(root))


def environment(root, state, *, probes, config=None):
    # Preserve restrictions, without forwarding Git context, startup files or credentials.
    saved = config or {}
    keys = ("HOME", "CODEX_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "LANG", "LC_ALL",
            "LC_CTYPE", "USER", "LOGNAME", "SHELL", "CODEX_HARNESS_NO_TELEMETRY")
    env = {k: os.environ[k] for k in keys if k in os.environ}
    home = Path.home()
    require(home.is_absolute() and not home.resolve().is_relative_to(root), "invalid_home")
    require(saved.get("home", str(home.resolve())) == str(home.resolve()), "home_changed")
    bins = search_path(root, saved.get("bins"))
    require(bins and shutil.which("python3", path=bins), "python_unavailable")
    tmp, scratch = temporary(root, state, dedicated_scratch(saved), probes=probes)
    if probes is None and scratch["scratch_source"] == "state":
        tmp = None  # Passive tools must never write caches in the store or its parent.
    env.update(PATH=bins, SOL_STATE_DIR=str(state), SOL_TMPDIR=str(tmp) if tmp else "",
               PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", GIT_TERMINAL_PROMPT="0")
    if tmp:
        env["TMPDIR"] = str(tmp)
    if "state_id" in saved:
        require(is_hash(saved["state_id"]), "invalid_config")
        env["SOL_EXPECTED_STATE_ID"] = saved["state_id"]
    return env, scratch


def timing(action, elapsed_ms, seconds, *, layer="bridge", stage="unknown", progress="unknown"):
    return dict(action=action, stage=stage, layer=layer, elapsed_ms=elapsed_ms,
                limit_seconds=seconds, last_progress=progress)


def execute(argv, cwd, env, timeout, body=b"", limit=MAX_JSON, *, combined=False,
            action="unknown", stage="unknown", monitor=None, until=None):
    """Bound output, writes and wall time. Cancel the owned group on all premature exits."""
    started = time.monotonic()
    deadline = started + timeout
    if until is not None:
        deadline = min(deadline, until)
        require(deadline > started, "timeout", 124)
    if monitor:
        monitor.start(started)
    # poll also accepts a regular file or /dev/null as the parent's control stream.
    with (selectors.PollSelector() if monitor else selectors.DefaultSelector()) as io:
        process = subprocess.Popen(argv, cwd=cwd, env=env, start_new_session=True,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT if combined else subprocess.DEVNULL)
        try:
            for file in (process.stdin, process.stdout):
                os.set_blocking(file.fileno(), False)
            if body:
                io.register(process.stdin, selectors.EVENT_WRITE)
            else:
                process.stdin.close()
            io.register(process.stdout, selectors.EVENT_READ)
            if monitor:
                io.register(monitor.stream, selectors.EVENT_READ)
            output = bytearray()
            while True:
                now = time.monotonic()
                if monitor:
                    deadline = monitor.wake(now)
                    now = time.monotonic()
                    if now >= deadline:
                        continue
                if now >= deadline:
                    raise subprocess.TimeoutExpired(argv, timeout)
                if not io.get_map():
                    try:
                        return process.wait(timeout=deadline - now), bytes(output)
                    except subprocess.TimeoutExpired:
                        if not monitor:
                            raise
                        continue
                events = io.select(deadline - now)
                if time.monotonic() >= deadline:
                    continue
                for key, _ in events:
                    if key.fileobj == process.stdin:
                        body = body[os.write(key.fd, body[:65536]):]
                        if not body:
                            io.unregister(process.stdin)
                            process.stdin.close()
                    elif key.fileobj == process.stdout:
                        chunk = os.read(key.fd, 65536)
                        if not chunk:
                            io.unregister(process.stdout)
                            if monitor and monitor.stream in io.get_map():
                                io.unregister(monitor.stream)
                        output.extend(chunk)
                        require(len(output) <= limit, "output_limit")
                    elif monitor.stream in io.get_map() and not monitor.read():
                        io.unregister(monitor.stream)
        except subprocess.TimeoutExpired as exc:
            elapsed = round((time.monotonic() - started) * 1000)
            raise Stop("timeout", 124, diagnostic=timing(action, elapsed, timeout, stage=stage),
                       next="処理の状態と上限を確認し、復旧案の明示承認を待ってください") from exc
        finally:
            if process.returncode is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    process.wait(timeout=2)
                process.wait(timeout=2)
            process.stdin.close()
            process.stdout.close()


def operation(op):
    require(isinstance(op, dict) and ident(op["id"]) and op["action"] in EFFECTS
            and op["origin"] in ("parent", "terminal") and count(op["revision"]) and op["revision"] > 0
            and (op["request_id"] is None or ident(op["request_id"]))
            and (op["run_id"] is None or ident(op["run_id"]))
            and (op["plan_id"] is None or is_hash(op["plan_id"]))
            and op["status"] in ("running", "succeeded", "failed", "partial", "interrupted")
            and (op["reason"] is None or ident(op["reason"]))
            and type(op["metrics_complete"]) is bool and isinstance(op["settings"], dict)
            and isinstance(op["started_at"], str) and (op["ended_at"] is None or isinstance(op["ended_at"], str))
            and (op["approval_digest"] is None or is_hash(op["approval_digest"]))
            and (op["reference"] is None or ident(op["reference"]))
            and all(op.get(k) is None or is_hash(op[k]) for k in ("input_sha256", "candidate"))
            and all(op.get(k) is None or count(op[k]) for k in ("attempt_count", "failed_checks",
                    "holdout_failures", "findings", "unchecked_count", "omitted"))
            and (op.get("first_attempt_passed") is None or type(op["first_attempt_passed"]) is bool)
            and isinstance(op["tokens_shown"], list) and all(v is None or count(v) for v in op["tokens_shown"])
            and all(count(op[key]) for key in ("elapsed_ms", "model_calls", "check_calls", "prompt_bytes")))
    return op


def validate_data(action, data):
    if action == "list":
        require(count(data["total"]) and isinstance(data["cases"], list)
                and len(data["cases"]) <= min(100, data["total"]))
        for row in data["cases"]:
            require(ident(row["case_id"]))
    if action == "history":
        require(count(data["total"]) and isinstance(data["operations"], list)
                and len(data["operations"]) <= min(100, data["total"]))
        for row in data["operations"]:
            operation(row)
    if action == "show" and "item" not in data:
        require(strings(data["files"]) and strings(data["scope"]) and isinstance(data["expired"], list)
                and all(count(v) for v in data["expired"]) and isinstance(data["review"], dict))
    if action in ("show", "study", "compare"):
        items = [data["item"]] if action == "show" and "item" in data else data["items"]
        require(isinstance(items, list))
        for item in items:
            require(count(item["id"]) and count(item["rev"]) and isinstance(item["text"], str)
                    and isinstance(item["kind"], str) and is_hash(item["source"])
                    and item["origin"] in ("human", "parent", "sol"))
    if action == "draft":
        task = data["task"]
        require(data["executable"] is False and all(task[k] == [] for k in ("checks", "edit", "required")))
    if action == "plan" and data:
        require(strings(data["files"]) and strings(data["manual"]) and isinstance(data["task"], dict))
    if action in ("checks", "verify"):
        require(strings(data["manual"]) and isinstance(data["rows"], list))
        for row in data["rows"]:
            require(isinstance(row["id"], str) and row["phase"] in ("before", "replay", "after", "scope")
                    and row["kind"] in ("control", "red", "post", "replay", "scope")
                    and type(row["holdout"]) is bool and row["status"] in COUNTS)
    if action == "artifacts":
        patch = data["patch"]
        require(type(patch["verified"]) is bool and strings(data.get("changed", []))
                and (not patch["verified"] or (data.get("changed") and ident(data["run_id"])))
                and ((isinstance(patch["path"], str) and is_hash(patch["sha256"])) if patch["verified"]
                     else patch["path"] is None and patch["sha256"] is None))
    if action == "review":
        require(isinstance(data["findings"], list) and strings(data["unchecked"])
                and data["coverage"] == "diff_provided" and data["diff_included"] is True
                and data["omitted"] == 0 and data["origin"] == "sol", "review_incomplete", 4)


def validate(doc, action, status, project=None, case=None):
    require(isinstance(doc, dict) and type(doc["schema_version"]) is int and doc["schema_version"] == 1
            and doc["command"] in ((action, None) if status else (action,)) and doc["status"] in STATUS
            and isinstance(doc["data"], dict) and type(doc["replayed"]) is bool
            and type(doc["approval"]["required"]) is bool and strings(doc["next_actions"])
            and set(doc["next_actions"]) <= COMMANDS)
    if status:
        require(doc["error"]["code"] in ERRORS.get(status, set()) and
                doc["outcome"] == ("failed" if status in (1, 2) else "incomplete"))
    else:
        require(doc["outcome"] == "succeeded" and doc["error"] is None
                and doc["status"] not in ("error", "awaiting_approval"))
        validate_data(action, doc["data"])
    if action != "capabilities" and (not status or doc["project_id"] is not None):
        require(is_hash(doc["project_id"]) and (not project or doc["project_id"] == project), "wrong_project")
    if case and (not status or doc["case_id"] is not None):
        require(doc["case_id"] == case, "wrong_case")
    if doc["operation"] is not None:
        operation(doc["operation"])
    if action in ("capabilities", "list"):
        require(status or (doc["status"] == "ready" and doc["case_id"] is None and doc["operation"] is None))
        return
    if status and "verification" not in doc:
        return
    v = doc["verification"]
    require(ident(doc["case_id"]) and count(doc["revision"]) and doc["revision"] > 0
            and doc["status"] != "ready" and isinstance(doc["goal"], str)
            and doc["input_state"] in ("current", "input_changed", "needs_scope")
            and type(doc["plan_valid"]) is bool and is_hash(doc["source"])
            and all(doc[k] is None or is_hash(doc[k]) for k in ("input_sha256", "candidate_sha256", "plan_id"))
            and (doc["run_id"] is None or ident(doc["run_id"]))
            and doc["stage"] in (None, "before", "model", "scope", "checks", "patch", "done")
            and count(doc["attempt"]) and (doc["max_attempts"] is None or count(doc["max_attempts"]))
            and all(count(doc[k]) for k in ("scope_count", "open_count", "input_invalidations"))
            and v["status"] in CHECKS and v["scope"] in ("candidate", "baseline")
            and v["source"] in ("creation", "baseline", "recheck") and v["project"] == "not_run"
            and all(count(v[k]) for k in (*COUNTS, "manual_count")))
    if v["status"] == "passed":
        require(v["passed"] and not any(v[k] for k in COUNTS[1:]))


class Client:
    _recovery_until = None

    def recovery_reader(self):
        """Share one deadline across lookups, history pages and policy checks."""
        reader = copy(self)
        reader._recovery_until = time.monotonic() + min(5, self.timeout)
        return reader

    def __init__(self, binary, root, state, project=None, timeout=900, *, probes, config=None, workspace=None):
        self.root, self.state, self.project, self.timeout = root, state, project, timeout
        self.config = config or {}
        require(state.is_absolute() and state.resolve() == state and outside_project(state, root), "unsafe_state")
        self.env, self.scratch = environment(root, state, probes=probes, config=self.config)
        self.binary = Path(binary)
        require(sol_executable(self.binary, root), "sol_unavailable")
        if workspace:
            workspace.confirm(self)
        # A missing or incompatible policy guard must stop before starting Sol.
        self.guard(probe=True)
        caps = self.call("capabilities")["data"]
        if "state_id" in self.config:
            require("runtime_probe" in caps["features"], "incompatible_sol")
        require(caps["model"] == MODEL and any(type(v) is int and v == 1 for v in caps["schema_versions"])
                and strings(caps["commands"]) and COMMANDS <= set(caps["commands"])
                and strings(caps["features"]) and
                {"revision", "idempotency", "holdout", "local_history", "replay"} <= set(caps["features"])
                and strings(caps["approval_actions"]) and set(caps["approval_actions"]) == EFFECTS
                and count(caps["max_attempts"]) and caps["max_attempts"] >= 1
                and count(caps["diff_limit"]) and caps["diff_limit"] > 0, "incompatible_sol")
        self.caps = caps

    def program(self):
        if PLUGIN:
            program = PACKAGE / "bin/harness"
        else:
            requested = os.getenv("CODEX_HARNESS_BIN")
            bound = self.config.get("guard")
            if requested and bound:
                require(Path(requested).is_absolute() and str(Path(requested).resolve()) == bound, "guard_changed")
            program = Path(bound or requested or Path.home() / ".local/bin/codex-harness")
        require(program.is_absolute() and program.is_file() and os.access(program, os.X_OK)
                and not program.resolve().is_relative_to(self.root),
                "harness_unavailable")
        return str(program.resolve())

    def guard(self, paths=(), fields=None, task=None, *, until=None, probe=False):
        """Check the parent policy before sharing files or running a check. No simulated events."""
        names, checks = list(paths), []
        if task:
            names.extend(task["include"] + task["edit"])
            for check in task["checks"]:
                names.extend(check.get("holdout", []))
                checks.append(check["argv"])
        text = fields if isinstance(fields, str) and not task else json.dumps([fields, task], ensure_ascii=False)
        payload = json.dumps(dict(paths=names, text=text, checks=checks), ensure_ascii=False).encode()
        # Only the plugin launcher needs this to distinguish initial setup from a lost policy.
        program = self.program()
        env = self.env
        if PLUGIN and "SOL_BRIDGE_DIR" in os.environ:
            env = dict(env, SOL_BRIDGE_DIR=os.environ["SOL_BRIDGE_DIR"])
        rc, reply = execute([program, "sol-guard"], self.root, env, 5, payload, 1024,
                            action="sol-guard", until=until)
        if probe and rc:
            raise Stop("guard_unavailable", next="sol-guard に対応する導入先とポリシーを確認してください")
        require(rc == 0 and decode(reply).get("allowed") is True, "policy_blocked", 2)

    def scan(self, files):
        """Apply the same local secret patterns to the selected inputs before transmission."""
        self.guard(files)
        batch = []
        size = total = 0
        for name in files:
            path = self.root / name
            require(not Path(name).is_absolute() and ".." not in path.parts
                    and path.is_relative_to(self.root), "unsafe_path")
            raw = regular(path, 4 * 1024 * 1024)
            total += len(raw)
            require(total <= 32 * 1024 * 1024, "input_size")
            if batch and size + len(raw) > 4 * 1024 * 1024:
                self.guard(fields="\n".join(batch))
                batch, size = [], 0
            batch.append(raw.decode("utf-8"))
            size += len(raw)
        if batch:
            self.guard(fields="\n".join(batch))

    def readable_cases(self, limit):
        doc = self.call("list", None, "--limit", str(limit))
        for row in doc["data"]["cases"]:
            if "error" in row:
                raise Stop("environment" if row["error"] == "environment" else "storage_error")
        return doc

    def call(self, action, case=None, *args, **options):
        try:
            return self._call(action, case, *args, **options)
        except Stop as exc:
            # A contended SQLite reader may succeed once the writer finishes. Never repeat effects.
            if action != "status" or str(exc) not in ("busy", "storage_error"):
                raise
            return self._call(action, case, *args, **options)

    def _call(self, action, case=None, *args, body=b"", preview=False, monitor=None, until=None, request_id=None):
        if self._recovery_until is not None:
            require(action in ("status", "show", "history", "checks", "plan") and not body
                    and all(not str(arg).startswith("--task") for arg in args), "invalid_recovery")
            until = self._recovery_until if until is None else min(until, self._recovery_until)
        if action == "create":
            self.readable_cases(1)
        command = [str(self.binary), "case", action, *([case] if case else []), *map(str, args),
                   "--repo", str(self.root), "--json"]
        seconds = self.timeout if action in EFFECTS and not preview else min(self.timeout, 30)
        started = time.monotonic()
        phase = "preview" if preview else "unknown"
        if action == "plan":
            phase = "save" if body else "read"
        with ExitStack() as probes:
            env = self.env
            if action == "artifacts" and not env["SOL_TMPDIR"]:
                # Sol needs scratch to replay the patch, even on a read-only dashboard.
                require(self.scratch["scratch_source"] == "state", "unsafe_tmpdir")
                tmp, _ = temporary(self.root, self.state, None, probes=probes)
                env = dict(env, SOL_TMPDIR=str(tmp), TMPDIR=str(tmp))
            rc, raw = execute(command, self.root, env, seconds, body, action=action, stage=phase,
                              monitor=monitor, until=until)
        elapsed = round((time.monotonic() - started) * 1000)
        try:
            doc = decode(raw)
            validate(doc, action, rc, self.project, case)
        except (Stop, KeyError, TypeError, ValueError, AttributeError) as exc:
            if rc != 124:
                raise
            raise Stop("timeout", 124, protocol_error="invalid_response",
                       diagnostic=timing(action, elapsed, "unknown", layer="unknown", stage=phase,
                                         progress=monitor.last if monitor else "unknown"),
                       next="Sol の応答を確認できません。状態と呼び出し元の期限を照合してください") from exc
        if rc and not (preview and rc == 3 and doc["error"]["code"] == "approval_required"):
            # No untrusted diagnostic text, logs, or arguments in error output.
            keep = ("project_id", "case_id", "revision", "plan_id", "run_id", "status", "operation",
                    "verification", "input_state", "replayed")
            details = {k: doc[k] for k in keep if k in doc}
            self.guard(fields=details, until=until)
            if rc == 124 or doc["error"]["code"] == "stalled":
                from monitor import backend_stop
                details.update(backend_stop(action, doc, rc, elapsed, monitor, request_id))
            raise Stop(doc["error"]["code"], rc, **details)
        paths = []
        if not rc and action in ("show", "study", "compare", "plan", "draft", "artifacts", "review", "list"):
            data = doc["data"]
            paths = list(data.get("files", []))
            items = [data["item"]] if "item" in data else data.get("items", [])
            paths.extend(r["path"] for r in items if r.get("path"))
            if action == "artifacts":
                paths.extend(data.get("changed", []))
        # References and other metadata can predate the current policy or come from another client.
        self.guard(paths, doc, until=until)
        return doc

    def history_pages(self, case, revision):
        """Newest first. Every page must still describe the same case revision."""
        offset = 0
        total = None
        while True:
            page = self.call("history", case, "--offset", offset, "--limit", 100)
            require(page["revision"] == revision, "revision_conflict", 1)
            data = page["data"]
            if total is None:
                total = data["total"]
            require(count(data["total"]) and data["total"] <= 10000 and isinstance(data["operations"], list)
                    and data["total"] == total and len(data["operations"]) == min(100, total - offset),
                    "incomplete_history")
            yield page
            offset += len(data["operations"])
            if offset == total:
                return

    def history(self, case, revision, *, duplicates=None):
        rows = {}
        for page in self.history_pages(case, revision):
            for entry in page["data"]["operations"]:
                if entry["id"] in rows:
                    require(duplicates is not None and rows[entry["id"]] == entry, "duplicate_operation")
                    duplicates.append(entry["id"])
                rows[entry["id"]] = entry
        return list(rows.values())
