"""Supervise a single approved Sol call. No persistent state or model polling."""
import json
import os
import select
import sys
import time

from protocol import Stop, count, decode, digest, require, timing


def proposal(cause, progressed=False):
    if cause in ("loop_detected", "stalled"):
        strategy, reason = "context", "同じ作業で新しい結果がありません。指示の矛盾や不足する前提を確認します"
    elif progressed:
        strategy, reason = "split", "途中成果があります。完了地点を境に残りを分割し、Sol に再計画を依頼します"
    else:
        strategy, reason = "context", "進展は不明です。入力、指示、終了した層の制約を先に確認します"
    return dict(state="awaiting_approval", suggested=strategy, reason=reason, cause="unknown")


def prepare_recovery(preview, history, action, opts):
    # Prefer the same stage. A later interruption elsewhere cannot prove that its inputs changed.
    latest = next((op for op in history if op["action"] == action), None)
    pending = [op for op in (latest, *history[:1]) if op and
               (op["status"] == "interrupted" or op["reason"] in ("timeout", "stalled"))]
    if not pending:
        require("recover" not in opts, "no_stopped_operation", 2)
        return ()
    stopped = pending[0]
    approval = preview["approval"]
    recovery = preview["recovery"] = dict(state="awaiting_approval", required=True, after=stopped["id"],
                                          strategy=opts.get("recover"))
    if "recover" in opts:
        if not preview["replayed"]:
            # Reconstruct the previous target. New identifiers, revision or settings
            # alone do not change the question, task, inputs or context.
            previous = dict(approval["target"], request_id=stopped["request_id"],
                            revision=stopped["revision"], settings=stopped["settings"])
            if action in ("run", "review", "verify"):
                previous["plan_id"] = stopped["plan_id"]
                if previous["run_id"]:
                    previous["run_id"] = stopped["run_id"]
            require(digest(previous) != stopped["approval_digest"], "recovery_unchanged", 4)
        recovery["digest"] = digest([stopped["id"], opts["recover"], approval["digest"],
                                     preview.get("monitor"), opts.get("independent")])
    return tuple(op["reference"] for op in pending)


def stage(action, doc):
    if action == "run":
        value = doc.get("stage")
        return value if value in ("before", "model", "scope", "checks", "patch", "done") else "unknown"
    if action == "verify":
        return "checks"
    if action in ("study", "compare", "review") and doc["operation"]["model_calls"]:
        return "model"
    return "unknown"


def probe(client, target, until):
    try:
        return client.call("status", target["case_id"], "--request-id", target["request_id"], until=until)
    except (Stop, OSError, KeyError, ValueError, TypeError, IndexError, AttributeError, RecursionError):
        # An unavailable observation supplies neither progress nor evidence of a loop.
        return None


def matches(doc, target):
    # Reserving the operation increments the case revision exactly once in Sol v1.
    op = doc and doc["operation"]
    return (op and doc["input_state"] == "current" and doc["revision"] == target["revision"] + 1
            and op["origin"] == "parent" and op["approval_digest"] == digest(target)
            and all(op[k] == target[k] for k in ("action", "request_id", "revision", "settings")))


def completed_checks(action, doc, fallback="unknown"):
    if action in ("run", "verify") and "verification" in doc:
        v = doc["verification"]
        if v["passed"] + v["failed"]:
            return dict(passed=v["passed"], failed=v["failed"])
    return fallback


def stopped_progress(client, target, diagnostic):
    # Fixed waits have no live samples. Once the group is dead, read its last checkpoint once.
    doc = probe(client, target, time.monotonic() + min(2, client.timeout))
    if matches(doc, target) and doc["operation"]["status"] == "interrupted":
        diagnostic.update(stage=stage(target["action"], doc), last_progress=completed_checks(target["action"], doc))


def backend_stop(action, doc, rc, elapsed, monitor, request):
    """Sol reports a deadline, but the exact inner call is not always identifiable."""
    op = doc["operation"]
    code = doc["error"]["code"]
    current = (op and op["action"] == action and op["reason"] == code and op["status"] == "failed"
               and request and op["request_id"] == request)
    phase = stage(action, doc) if current else "unknown"
    key = {"before": "check_timeout", "checks": "check_timeout", "model": "model_timeout"}.get(phase)
    seconds = op["settings"].get(key) if current and key and rc == 124 else None
    last = monitor.last if monitor else "unknown"
    if current:
        last = completed_checks(action, doc, last)
    data = timing(action, op["elapsed_ms"] if current and op["metrics_complete"] else elapsed,
                  seconds if count(seconds) and 0 < seconds <= 3600 else "unknown",
                  layer="sol", stage=phase, progress=last)
    if code == "stalled":
        data["repeat"] = dict(kind="candidate_and_failed_checks", count="unknown")
    explanation = "Sol が反復を検出しました" if code == "stalled" else "Sol 内の上限は実行中に変更できません"
    return dict(diagnostic=data, recovery=proposal(code, last != "unknown"),
                next=explanation + "。停止理由と復旧案を報告し、明示承認を待ってください")


class Monitor:
    """Only validated public checkpoints or explicit parent observations move the deadline."""

    def __init__(self, client, target, window, maximum):
        self.client, self.target = client, target
        self.window, self.maximum = window, maximum
        self.interval = min(30, window / 2)
        self.stream = sys.stdin.fileno()
        self.buffer = bytearray()
        self.last = self.activity = self.phase = "unknown"
        self.probes = self.seq = self.rows = self.rank = 0
        self.investigation = None
        self.continued = False
        self.findings = set()
        self.repeated = {}

    def start(self, now):
        self.start_time = self.last_probe = now
        self.deadline = now + self.window
        self.hard = now + self.maximum

    def next_probe(self):
        # Parent events can extend the wait, but cannot postpone the next regular status check.
        regular = self.last_probe + self.interval
        # Leave time for a final bounded query and the parent's decision.
        final_probe = self.deadline - min(5, self.window / 4)
        return min(regular, final_probe) if self.last_probe < final_probe else regular

    def report(self, now):
        data = timing(self.target["action"], round((now - self.start_time) * 1000),
                      round(self.deadline - self.start_time, 3), stage=self.phase, progress=self.last)
        return dict(data, maximum_seconds=self.maximum, activity=self.activity)

    def notify(self, decision, now):
        # Never wait for the parent to drain notices. stdout remains one final JSON document.
        payload = json.dumps(dict(self.report(now), decision=decision, probe=self.probes),
                             separators=(",", ":")).encode() + b"\n"
        if select.select([], [2], [], 0)[1]:
            os.write(2, payload)

    def check(self, now):
        if now >= self.deadline:
            why = "承認済みの上限です" if self.deadline == self.hard else "新しい進展や継続判断を確認できません"
            raise Stop("timeout", 124, diagnostic=self.report(now),
                       recovery=proposal("timeout", self.last != "unknown"),
                       next=why + "。上限の見直しか分割案を提示し、明示承認を待ってください")

    def wake(self, now):
        self.check(now)
        if now >= self.next_probe():
            # Bound the status call AND its policy check inside the current wait.
            until = now + min(5, (self.deadline - now) / 2)
            doc = probe(self.client, self.target, until)
            self.last_probe = now = time.monotonic()
            self.observe(doc if now < until else None, now)
        return min(self.deadline, self.next_probe())

    def observe(self, doc, now):
        self.check(now)
        self.probes += 1
        if not matches(doc, self.target) or not doc["status"] == doc["operation"]["status"] == "running":
            self.activity = self.phase = "unknown"
            self.investigation = None
            self.notify("investigate", now)
            return
        op, action = doc["operation"], self.target["action"]
        self.activity = dict(model_calls=op["model_calls"], check_calls=op["check_calls"])
        self.phase = stage(action, doc)
        # A review or study may show the previous build's stage and verification.
        if action in ("run", "verify"):
            v = doc["verification"]
            completed = v["passed"] + v["failed"]
            rank = {"model": 1, "scope": 2, "checks": 3, "patch": 4, "done": 5}.get(self.phase, 0)
            advanced = rank > self.rank and (self.phase != "model" or completed > 0)
            if completed > self.rows or (action == "run" and advanced):
                self.rows, self.rank = max(completed, self.rows), max(rank, self.rank)
                self.progress(dict(stage=self.phase, passed=v["passed"], failed=v["failed"]), now)
                return
        self.investigation = self.probes
        self.notify("investigate", now)

    def extend(self, now):
        self.investigation = None
        self.deadline = min(self.hard, now + self.window)
        self.notify("at_limit" if self.deadline == self.hard else "extended", now)

    def progress(self, evidence, now):
        self.last = dict(evidence, elapsed_ms=round((now - self.start_time) * 1000))
        self.repeated.clear()
        self.extend(now)

    def read(self):
        chunk = os.read(self.stream, 4096)
        self.buffer.extend(chunk)
        while b"\n" in self.buffer:
            line, _, self.buffer = self.buffer.partition(b"\n")
            require(len(line) <= 512, "invalid_observation", 2)
            self.event(decode(line), time.monotonic())
        require(len(self.buffer) <= 512 and (chunk or not self.buffer), "invalid_observation", 2)
        return bool(chunk)

    def event(self, item, now):
        """Parent-only JSON lines. No prompts, paths, commands or grants of new work."""
        self.check(now)
        require(isinstance(item, dict), "invalid_observation", 2)
        if set(item) == {"continue"}:
            require(count(item["continue"]) and item["continue"] == self.investigation
                    and not self.continued and any(self.activity.values()), "invalid_continuation", 2)
            self.continued = True
            self.extend(now)
            return
        require(set(item) == {"seq", "kind", "work", "result"}
                and item["kind"] in ("read", "search", "plan", "edit", "check")
                and all(count(item[k]) and item[k] <= 65535 for k in ("work", "result", "seq"))
                and item["work"] and 1 <= item["seq"] <= 512, "invalid_observation", 2)
        if item["seq"] <= self.seq:
            return
        require(self.activity != "unknown", "operation_unconfirmed", 4)
        self.seq = item["seq"]
        key = (item["kind"], item["work"])
        if item["result"] and item["result"] not in self.findings:
            self.findings.add(item["result"])
            self.progress(item, now)
            return
        self.repeated[key] = self.repeated.get(key, 0) + 1
        if self.repeated[key] >= 3:
            report = self.report(now)
            report["repeat"] = dict(kind=key[0], work=key[1], count=self.repeated[key])
            raise Stop("loop_detected", 4, diagnostic=report, recovery=proposal("loop_detected"),
                       next="反復、最後の進展、推定と不明点を報告し、復旧案の明示承認を待ってください")
