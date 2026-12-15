"""Confirm an exact reviewed candidate. Never run commands from Sol's output."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

from protocol import Stop, Workspace, count, digest, execute, ident, is_hash, regular, require, search_path, sha, strings

VERIFY = ".codex/verify.sh"
EMPTY_CHECKS = {
    "474c93733f0ce27ad93744e63bbe59489b90ebc87198918d039ac3a2dae3536e",  # old no-op contract
    "c8bdc517ec88344915130df0ada715e89a76d52b9f6fd014e31a5a648d1b52a8",  # exit 78 template
}
BOUND = ("project_id", "case_id", "revision", "plan_id", "run_id", "source", "input_sha256",
         "candidate_sha256", "verification", "open_count")


def current(doc, case, opts, expected=None):
    v = doc["verification"]
    require(doc["case_id"] == case and doc["revision"] == int(opts["revision"])
            and doc["plan_id"] == opts["plan"] and doc["run_id"] == opts["run"]
            and doc["input_state"] == "current" and doc["plan_valid"] and doc["status"] == "checked"
            and is_hash(doc["input_sha256"]) and is_hash(doc["candidate_sha256"])
            and v["scope"] == "candidate" and v["status"] == "passed" and v["source"] in ("creation", "recheck")
            and (expected is None or all(doc[k] == expected[k] for k in BOUND)), "candidate_not_current", 4)


def latest(history, action, doc):
    op = next((o for o in history if o["action"] == action and o["run_id"] == doc["run_id"]), None)
    require(op and op["status"] == "succeeded" and op["metrics_complete"] and op["reason"] is None
            and op["origin"] == "parent" and is_hash(op["approval_digest"]) and ident(op["reference"])
            and op["plan_id"] == doc["plan_id"] and op["input_sha256"] == doc["input_sha256"]
            and op["candidate"] == doc["candidate_sha256"], action + "_not_confirmed", 4)
    return op


def evidence(client, doc, plan, checks):
    history = client.history(doc["case_id"], doc["revision"])
    run = latest(history, "run", doc)
    review = latest(history, "review", doc)
    report = doc["data"]["review"]
    require(run["model_calls"] >= 1 and run["revision"] < review["revision"] and review["model_calls"] == 1
            and report["operation_id"] == review["id"] and report["status"] == "succeeded"
            and report["origin"] == "sol" and report["run_id"] == doc["run_id"]
            and report["candidate"] == doc["candidate_sha256"] and report["diff_included"] is True
            and report["coverage"] == review["coverage"] == "diff_provided"
            and report["omitted"] == review["omitted"] == 0 and isinstance(report["findings"], list)
            and strings(report["unchecked"]) and len(report["findings"]) == review["findings"]
            and len(report["unchecked"]) == review["unchecked_count"], "review_incomplete", 4)
    v = doc["verification"]
    recheck = any(o["action"] == "verify" and o["run_id"] == doc["run_id"] for o in history)
    require(recheck == (v["source"] == "recheck"), "recheck_mismatch", 4)
    verified = latest(history, "verify", doc) if recheck else run
    rows, manual = checks["rows"], checks["manual"]
    require(strings(manual) and manual == plan["manual"] and len(manual) == v["manual_count"]
            and isinstance(rows, list) and len(rows) == v["passed"] <= verified["check_calls"], "missing_checks", 4)
    expected = {}
    for check in plan["task"]["checks"]:
        phases = ["after"]
        if "replay" in check:
            phases.append("replay")
        elif "post" not in check:
            phases.append("before")
        for phase in phases:
            expected[phase, check["id"]] = check
    require(len(expected) == len(rows), "missing_checks", 4)
    for row in rows:
        phase = row["phase"]
        check = expected.pop((phase, row["id"]), None)
        require(check and row["status"] == "passed" and row["matched"] is True and not row.get("reason")
                and row["holdout"] is ("holdout" in check) and count(row["exit"]), "invalid_check", 4)
        negative = phase == "replay" or (phase == "before" and "red" in check)
        require(0 < row["exit"] < 126 if negative else row["exit"] == 0, "unexpected_exit", 4)
    return {"run_operation": run["id"], "review_operation": review["id"], "check_operation": verified["id"],
            "manual": len(manual), "findings": len(report["findings"]), "unchecked": len(report["unchecked"]),
            "evidence_sha256": digest([report, rows, manual])}


def git(client, cwd, *args, patch=b""):
    env = dict(client.env, GIT_OPTIONAL_LOCKS="0", GIT_CEILING_DIRECTORIES=str(cwd.parent))
    rc, out = execute(["git", *args], cwd, env, 30, patch, action="apply", stage="git")
    require(rc == 0, "git_check_failed", 4)
    return out


# Only accept explicit, leading --full dispatch. Never source a verifier or probe it with --help.
# The scaffold prefix includes usage(), unconfigured() and the argument count check.
SCAFFOLD_PREFIX = "aee23b7a28c422674ee47df0960fc3e78a6c8bff5f44a7591a609ad2baf728b9"
FULL_HINT = "外側の検証スクリプトの --full 分岐と起動用シェルの PATH を確認し、doctor と適用の下見をやり直してください"


def outer_dispatch(raw):
    """Recognize a small shell contract, not arbitrary shell code or the quality of the checks."""
    if b"\r" in raw or b"\0" in raw:
        return False
    head, _, body = raw.partition(b"\n")
    if head not in (b"#!/bin/sh", b"#!/bin/bash", b"#!/usr/bin/env sh", b"#!/usr/bin/env bash"):
        return False
    prefix, _, _ = raw.partition(b'case "$1" in')
    if sha(prefix) == SCAFFOLD_PREFIX:
        body = raw[len(prefix):]
    lines = [line.strip() for line in body[:8192].split(b"\n")
             if line.strip() and not line.lstrip().startswith(b"#")]
    errexit = lines and lines[0] in (b"set -e", b"set -eu", b"set -euo pipefail")
    if errexit:
        lines.pop(0)
    if not lines:
        return False
    first = lines.pop(0)
    if first in (b'case "$1" in', b'case "${1:-}" in', b'case "${1:---fast}" in'):
        if lines and lines[0].startswith(b"--fast)") and lines[0].endswith(b";;"):
            lines.pop(0)
        if b"esac" not in lines or not lines[0].startswith(b"--full)"):
            return False
        command = lines.pop(0)[7:].strip()
    else:
        test = rb'"\$1" = (?:--full|"--full"|\'--full\')'
        guard = rb'(?:test ' + test + rb'|\[ ' + test + rb' \])'
        match = re.fullmatch(guard + rb'(?: && (.+)| \|\| exit [1-9][0-9]?)?', first)
        if not match or (not errexit and not match[1] and b" || exit " not in first):
            return False
        command = match[1]
    command = command or (lines[0] if lines else b"")
    return bool(command and not command.startswith((b"#", b";"))
                and command.split()[0].rstrip(b";") not in
                (b"exit", b"return", b"false", b"true", b":", b"usage", b"unconfigured", b"esac"))


def outer_available(raw, root, config, client):
    if not outer_dispatch(raw):
        return False
    interpreter, *args = raw.partition(b"\n")[0][2:].decode("ascii").split()
    if not os.access(interpreter, os.X_OK):
        return False
    if not args:
        return True
    # /usr/bin/env resolves the shell using the saved, filtered PATH at application time.
    bins = client.env["PATH"] if client is not None else search_path(root, config.get("bins"))
    shell = shutil.which(args[0], path=bins)
    return bool(shell and not Path(shell).resolve().is_relative_to(root))


def metadata(info):
    return [info.st_mode, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def outer_tests(folder):
    """Bind the legacy test tree without reading or exporting its contents."""
    try:
        info = folder.lstat()
    except FileNotFoundError:
        return None
    require(stat.S_ISDIR(info.st_mode), "unsafe_checks", 4)
    # Directory size and timestamps also change when an import fills __pycache__.
    entries = {".": [info.st_mode, info.st_dev, info.st_ino]}
    seen = 1

    def fail(error):
        raise error

    for parent, dirs, files in os.walk(folder, onerror=fail):
        seen += len(dirs) + len(files)
        require(seen <= 50000, "snapshot_limit", 4)
        for name in dirs + files:
            path = Path(parent) / name
            info = path.lstat()
            require(name != ".git" and (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)),
                    "unsafe_checks", 4)
            key = str(path.relative_to(folder))
            if stat.S_ISDIR(info.st_mode):
                if name != "__pycache__":
                    entries[key] = [info.st_mode, info.st_dev, info.st_ino]
            elif path.parent.name != "__pycache__" or path.suffix != ".pyc":
                entries[key] = metadata(info)
    return digest(entries)


def inspect_verification(root, config, *, client=None):
    """No ancestor search. With no client, inspect files only and leave the Git root unverified."""
    base, name, layout = root, VERIFY, None
    if "harness_root" in config:
        base = Path(config["harness_root"])
        layout = Workspace.read(base, required=True)
        require(layout.root == root and (not base.is_relative_to(root) or "workspace_sha256" in config),
                "invalid_harness_root", 4)
        if "workspace_sha256" in config:
            require(layout.binding == config["workspace_sha256"], "layout_changed", 4)
        if client is not None:
            top = git(client, root, "rev-parse", "--show-toplevel")
            require(top.removesuffix(b"\n") == os.fsencode(root), "invalid_harness_root", 4)
        name = layout.verify
    script = base / name
    require(script.is_file() and os.access(script, os.X_OK) and script.resolve() == script,
            "full_check_required", 4)
    raw = regular(script, 1048576)
    body = sha(raw)
    require(body not in EMPTY_CHECKS, "full_check_required", 4)
    binding = dict(command=[name, "--full"], script_sha256=body)
    if layout:
        binding["harness_sha256"] = layout.binding
        if "workspace_sha256" in config:
            binding["project_rel"] = layout.project_rel
            if name == "verify.sh":
                binding["tests_sha256"] = outer_tests(base / "harness-tests")
        mode = "outer" if outer_available(raw, root, config, client) else "unconfirmed"
    else:
        mode = "project"
    return base, script, binding, mode


def verification(client):
    base, script, binding, mode = inspect_verification(client.root, client.config, client=client)
    if mode == "unconfirmed":
        raise Stop("full_check_unconfirmed", 4, applied=False, next=FULL_HINT)
    return base, script, binding


def edit_path(root, name):
    require(name and not any(not part or part.startswith(".") for part in name.split("/"))
            and "\\" not in name and Path(name).name.lower() not in ("agents.md", "agents.override.md"),
            "unsafe_edit", 4)
    source = root / name
    require(source.resolve() == source and not any((d / ".git").exists()
            for d in source.parents if d != root and d.is_relative_to(root)), "unsafe_edit", 4)
    return source


def project_paths(client, *, passive):
    """Use the same Git enumeration for all links in the verification chain."""
    root = client.root
    state = {}
    if (root / ".git").exists():
        # A dashboard must never invoke a checkout's clean filters or fsmonitor.
        flags = ("-c", "core.fsmonitor=false") if passive else ()
        state["index"] = sha(git(client, root, *flags, "ls-files", "-sz"))
        if not passive:
            state["head"] = sha(git(client, root, "status", "--porcelain=v2", "--branch", "-uno", "-z"))
        names = git(client, root, *flags, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        paths = {os.fsdecode(n) for n in names.split(b"\0") if n}
    else:
        paths = set()
        def fail(error):
            raise error
        for folder, dirs, files in os.walk(root, onerror=fail):
            for entry in files + [d for d in dirs if (Path(folder) / d).is_symlink()]:
                paths.add(str((Path(folder) / entry).relative_to(root)))
            require(len(paths) <= 50000, "snapshot_limit", 4)
    if "harness_root" in client.config:
        state["harness"] = verification(client)[2]
    else:
        paths.add(VERIFY)
    return state, paths


def file_state(root, paths, content=()):
    """Use metadata only for unrelated files, which may be protected."""
    require(len(paths) <= 50000, "snapshot_limit", 4)
    files = {}
    for name in sorted(paths):
        path = root / name
        try:
            info = path.lstat()
        except FileNotFoundError:
            files[name] = None
            continue
        files[name] = metadata(info)
        if name == VERIFY or name in content:
            files[name].append(sha(regular(path, 4194304)))
    return files


def snapshot(client, extra):
    state, paths = project_paths(client, passive=False)
    return digest([state, file_state(client.root, paths.union(extra), extra)])


def ignored_stamp(client, names):
    require(strings(names) and names and names == sorted(set(names)), "invalid_receipt")
    client.guard(names, fields=names)
    for name in names:
        edit_path(client.root, name)
    return digest(file_state(client.root, names))


def passive_snapshot(client, expected=()):
    # Keep the shared tree comparable across applications with different edit
    # sets. Check explicit edits absent from Git's listing separately.
    state, paths = project_paths(client, passive=True)
    return digest([state, file_state(client.root, paths)]), sorted(set(expected) - paths)


def patch_bytes(client, doc, *, reviewed):
    info = doc["data"]["patch"]
    require(info["verified"] is True and is_hash(info["sha256"]), "patch_unverified", 4)
    path = Path(info["path"])
    require(path.is_absolute() and path.is_relative_to(client.state) and ".." not in path.parts
            and path.resolve(strict=True) == path and path.stat().st_nlink == 1, "unsafe_artifact")
    # Screen the whole patch before review, including the portion a partial review may omit.
    limit = min(1024 * 1024, client.caps["diff_limit"]) if reviewed else 4 * 1024 * 1024
    patch = regular(path, limit)
    require(patch and sha(patch) == info["sha256"]
            and (not reviewed or len(patch) == doc["data"]["review"]["diff_bytes"]), "patch_changed", 4)
    return patch


def screen_review(client, preview):
    target = preview["approval"]["target"]
    case, run = target["case_id"], target["run_id"]
    doc = client.call("artifacts", case, "--run", run)
    current(doc, case, dict(revision=target["revision"], plan=target["plan_id"], run=run), preview)
    require(doc["data"]["run_id"] == run and doc["data"]["plan_id"] == target["plan_id"], "wrong_artifact", 4)
    client.guard(fields=patch_bytes(client, doc, reviewed=False).decode("utf-8"))


def simulate(client, task, changed, patch):
    """Use Git itself to interpret the patch in isolation, then compare the actual file set."""
    require(strings(changed) and changed and len(set(changed)) == len(changed)
            and strings(task["edit"]) and strings(task["required"])
            and set(task["required"]) <= set(changed) <= set(task["edit"]), "outside_scope", 4)
    root = client.root
    with tempfile.TemporaryDirectory(dir=client.env["TMPDIR"]) as tmp:
        trial = Path(tmp)
        before, modes = {}, {}
        for name in changed:
            source = edit_path(root, name)
            if source.exists():
                require(source.stat().st_nlink == 1 and name in task["include"], "unsafe_edit", 4)
                modes[name] = stat.S_IMODE(source.stat().st_mode)
                require(modes[name] <= 0o777, "special_permissions", 4)
                data = regular(source, 4194304)
                dest = trial / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                dest.chmod(source.stat().st_mode & 0o777)
                before[name] = data
        rows = git(client, trial, "apply", "--numstat", "-z", "-", patch=patch).split(b"\0")
        names = [row.split(b"\t", 2)[2].decode("utf-8") for row in rows if row]
        require(sorted(names) == sorted(changed), "patch_scope_mismatch", 4)
        git(client, trial, "apply", "--check", "--whitespace=error-all", "-", patch=patch)
        git(client, trial, "apply", "--whitespace=error-all", "-", patch=patch)
        files = {str(p.relative_to(trial)) for p in trial.rglob("*") if not p.is_dir() or p.is_symlink()}
        require(files == set(changed), "patch_scope_mismatch", 4)
        expected = {}
        for name in changed:
            data = regular(trial / name, 4194304)
            executable = bool((trial / name).stat().st_mode & 0o111)
            require(data != before.get(name) and b"\0" not in data
                    and executable == os.access(root / name, os.X_OK), "patch_mode_or_content", 4)
            data.decode("utf-8")
            expected[name] = (sha(data), modes.get(name, 0o600))
    git(client, root, "apply", "--check", "--whitespace=error-all", "-", patch=patch)
    return expected


def receipt(path, case, run):
    return path.parent / ("project-" + digest([case, run]) + ".json")


def record(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
        json.dump(data, out)
    os.replace(out.name, path)


def apply(client, path, case, opts, consent):
    require(ident(opts.get("run")) and is_hash(opts.get("plan")), "target_required", 2)
    output = receipt(path, case, opts["run"])
    if output.exists() or output.is_symlink():
        raise Stop("application_recorded", 4, next="resume で適用記録と原本を照合してください")
    doc = client.call("artifacts", case, "--run", opts["run"])
    current(doc, case, opts)
    data = doc["data"]
    require(data["run_id"] == opts["run"] and data["plan_id"] == opts["plan"], "wrong_artifact", 4)
    plan = client.call("plan", case, "--revision", doc["revision"])
    checks = client.call("checks", case, "--run", opts["run"])
    for response in (plan, checks):
        current(response, case, opts, doc)
    base, script, binding = verification(client)
    client.guard([binding["command"][0], *data["changed"], *plan["data"]["files"]], task=plan["data"]["task"])
    inspected = evidence(client, doc, plan["data"], checks["data"])
    patch = patch_bytes(client, doc, reviewed=True)
    client.guard(fields=patch.decode("utf-8"))
    expected = simulate(client, plan["data"]["task"], data["changed"], patch)
    target = {k: doc[k] for k in BOUND}
    target.update(action="apply", patch_sha256=sha(patch), changed=data["changed"], **inspected,
                  project_sha256=snapshot(client, expected), task_sha256=digest(plan["data"]["task"]),
                  **binding, timeout=client.timeout)
    approval = {"required": True, "target": target, "digest": digest(target)}
    if "approval" not in opts:
        raise Stop("approval_required", 3, approval=approval, applied=False)
    # A separate reference is required for explicit disposition of any outstanding manual items.
    human = consent(client, approval, resolution=any(target[k] for k in ("manual", "unchecked", "findings", "open_count")))
    latest_doc = client.call("artifacts", case, "--run", opts["run"])
    current(latest_doc, case, opts, doc)
    require(latest_doc["data"] == data and patch_bytes(client, latest_doc, reviewed=True) == patch
            and verification(client) == (base, script, binding)
            and snapshot(client, expected) == target["project_sha256"], "changed", 4)
    report = {k: doc[k] for k in BOUND}
    report.update(applied=False, project={"status": "not_run"}, approval_digest=human["digest"],
                  reference=human["reference"], resolution=human.get("resolution"), patch_sha256=sha(patch),
                  started_at=datetime.now(timezone.utc).isoformat())
    # Link applications without storing patch content or an inventory of project files.
    start, _ = passive_snapshot(client)
    progress = report["progress"] = dict(before=start, **inspected)
    with output.open("x") as f:
        json.dump(report, f)
    git(client, client.root, "apply", "--whitespace=error-all", "-", patch=patch)
    report["applied"] = True
    code = 1
    try:
        record(output, report)
        for name, (fingerprint, mode) in expected.items():
            dest = client.root / name
            with os.fdopen(os.open(dest, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
                meta = os.fstat(f.fileno())
                require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and dest.resolve() == dest
                        and sha(f.read(4194305)) == fingerprint, "applied_files_changed", 4)
                if stat.S_IMODE(meta.st_mode) != mode:
                    os.fchmod(f.fileno(), mode)
                require(os.path.samestat(dest.lstat(), meta) and stat.S_IMODE(dest.stat().st_mode) == mode,
                        "permissions_changed", 4)
        require(verification(client) == (base, script, binding), "applied_files_changed", 4)
        before = snapshot(client, expected)
        check_env = {k: v for k, v in client.env.items() if not k.startswith("SOL_")}
        rc, log = execute([str(script), "--full"], base, check_env, client.timeout, combined=True,
                          action="project_check", stage="full")
        if rc == 0:
            progress["after"], ignored = passive_snapshot(client, expected)
            if ignored:
                progress.update(ignored=ignored, ignored_sha256=ignored_stamp(client, ignored))
        after = snapshot(client, expected)
        unset = rc == 78 and b"CODEX_VERIFY_UNCONFIGURED" in log
        state = "not_run" if unset else "failed" if rc else "passed" if before == after else "changed"
        report["project"] = {"status": state, "exit": rc, "snapshot": after, "changed": before != after}
        code = {"passed": 0, "failed": 1}.get(state, 4)
    except (Stop, OSError, KeyboardInterrupt) as exc:
        code = exc.status if isinstance(exc, Stop) else 130 if isinstance(exc, KeyboardInterrupt) else 1
        report["project"] = {"status": {124: "timeout", 130: "interrupted"}.get(code, "unknown")}
        if isinstance(exc, Stop) and "diagnostic" in exc.output:
            report["diagnostic"] = exc.output["diagnostic"]
    report.update(ended_at=datetime.now(timezone.utc).isoformat(), outcome="succeeded" if not code else "incomplete")
    report["checksum"] = digest(report)
    try:
        record(output, report)
    except OSError as exc:
        raise Stop("receipt_failed", 1, applied=True, project=report["project"]) from exc
    # Keep new integrity metadata local, outside the parent's apply response.
    del report["progress"], report["checksum"]
    if code:
        raise Stop("project_check_" + report["project"]["status"], code, **report)
    return report
