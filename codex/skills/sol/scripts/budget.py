"""Bound work per case from public history. Coordinate processes without a persistent queue."""
from contextlib import contextmanager
import errno
import fcntl
import os
import stat

from protocol import EFFECTS, Stop, count, digest, require, sha

DEFAULTS = dict(jobs=1, budget=12, study=4, compare=2, run=4, verify=4, review=3)


def limits(values):
    require(isinstance(values, dict) and values.keys() <= DEFAULTS.keys(), "invalid_limits", 2)
    result = DEFAULTS | values
    require(all(count(n) and 1 <= n <= 10000 for n in result.values())
            and result["jobs"] <= 2, "invalid_limits", 2)
    return result


def units(client, op):
    # A blocked or interrupted attempt is not free. Reserve the maximum if observation stopped.
    used = max(1, op["model_calls"], op.get("attempt_count") or 0)
    if op["action"] == "run" and (not op["metrics_complete"] or op["status"] == "running"):
        attempts = op["settings"].get("attempts", client.caps["max_attempts"])
        require(count(attempts) and 1 <= attempts <= client.caps["max_attempts"], "unknown_budget", 4)
        used = max(used, attempts)
    return used


def usage(client, history):
    consumed = dict.fromkeys(sorted(EFFECTS), 0)
    for op in history:
        consumed[op["action"]] += units(client, op)
    total = sum(consumed.values())
    cap = client.limits
    return dict(jobs=cap["jobs"], used=total, limit=cap["budget"], remaining=max(0, cap["budget"] - total),
                incomplete=sum(not o["metrics_complete"] for o in history),
                stages={name: dict(used=n, limit=cap[name], remaining=max(0, cap[name] - n))
                        for name, n in consumed.items()})


def retry_remaining(client, history, target):
    action = target["action"]
    # Public history cannot diagnose a root cause. Conservatively group unresolved attempts
    # on the same input, plan and (for reviews or rechecks) candidate.
    failed = 0
    for op in history:
        if op["action"] != action or op.get("input_sha256") != target.get("input_sha256"):
            continue
        if action not in ("study", "compare") and op["plan_id"] != target["plan_id"]:
            continue
        if action in ("review", "verify") and op["run_id"] != target["run_id"]:
            continue
        if op["status"] == "succeeded":
            break
        failed += units(client, op)
    return max(0, 2 - failed)


def admit(client, target, history):
    budget = usage(client, history)
    action = target["action"]
    requested = target["settings"].get("attempts", 1)
    budget.update(requested=requested, retry_remaining=retry_remaining(client, history, target))
    if requested > budget["remaining"]:
        raise Stop("case_budget", 4, budget=budget)
    if requested > budget["stages"][action]["remaining"]:
        raise Stop("stage_budget", 4, budget=budget)
    if requested > budget["retry_remaining"]:
        raise Stop("retry_limit", 4, budget=budget)
    return budget


def take(fd, offset, size, *, shared=False):
    try:
        mode = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
        fcntl.lockf(fd, mode | fcntl.LOCK_NB, size, offset)
        return True
    except OSError as exc:
        if exc.errno not in (errno.EACCES, errno.EAGAIN):
            raise
        return False


def reserve_pair(fd, reference):
    """Two slots must agree on the pair, even when both start at the same instant."""
    first = take(fd, 1, 1)
    require(first or take(fd, 2, 1), "jobs_busy", 4)
    # In two disjoint ranges, reserve complementary prefixes and suffixes. Equal
    # splits never overlap. With different splits one of the two ranges conflicts.
    # Closing the descriptor releases both ranges, even after a parent interruption.
    width = 2**60 + 1
    split = 1 + int(digest(reference)[:15], 16)
    for base, prefix in ((2 * width, first), (3 * width, not first)):
        start, size = (base, split) if prefix else (base + split, width - split)
        require(take(fd, start, size), "different_pair", 4)


@contextmanager
def lease(path, action, client=None, case=None, files=None, independent=None):
    """Keep disable local, but coordinate execution and apply across registrations of one store."""
    with reserve(path, action, client, case, files, independent):
        if client and "anchor" in client.config:
            anchor = client.state / (".sol-bridge-" + client.project)
            with reserve(anchor, action, client, case, files, independent, shared_store=True):
                yield
        else:
            yield


@contextmanager
def reserve(path, action, client, case, files, independent, *, shared_store=False):
    with os.fdopen(os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK), "r+b") as stream:
        fd = stream.fileno()
        meta = os.fstat(fd)
        require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1, "unsafe_config")
        # Byte 0 covers case edits (including revocation). Bytes 1 onward cover execution.
        # An original-tree apply or disable excludes both. Reads never hold a lease.
        if action in ("apply", "disable"):
            require(take(fd, 0, 0), "jobs_busy", 4)
        elif action == "track":
            # Serialize revision checks and replacement, without occupying an execution slot.
            require(take(fd, 0, 1), "jobs_busy", 4)
        elif action not in EFFECTS:
            require(take(fd, 0, 1, shared=True), "jobs_busy", 4)
        elif files is None:
            require(take(fd, 1, 0), "jobs_busy", 4)
        else:
            require(action == "study" and client.limits["jobs"] == 2 and files and independent, "parallel_disabled", 2)
            reserve_pair(fd, independent)
            keys = [("case", case)]
            for name in files:
                info = (client.root / name).lstat()
                require(stat.S_ISREG(info.st_mode), "unsafe_path")
                keys.extend([("name", name), ("file", info.st_dev, info.st_ino)])
            for key in keys:
                require(take(fd, 3 + int(digest(key)[:15], 16), 1), "overlapping_study", 4)
        require(os.path.samestat(meta, path.lstat()), "configuration_changed", 4)
        if shared_store:
            require(digest([meta.st_dev, meta.st_ino]) == client.config["anchor"], "state_changed", 4)
        elif client:
            require(sha(stream.read(8193)) == client.registration, "configuration_changed", 4)
        yield
