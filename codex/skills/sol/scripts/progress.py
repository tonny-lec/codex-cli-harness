"""Optional parent plan. Only references and parent decisions persist, never Sol results."""
from collections import Counter
from datetime import datetime, timezone
from graphlib import CycleError, TopologicalSorter
import json

from acceptance import BOUND, ignored_stamp, latest, passive_snapshot, receipt, record
from budget import retry_remaining, usage
from dashboard import LABELS, STAGES, budget_line, check_summary, read_receipt, short
from protocol import EFFECTS, Stop, count, decode, digest, execute, ident, is_hash, regular, require

MAX_SIZE = 512 * 1024
OMIT = {"skipped", "cancelled"}
WAIT = {"pending", "draft", "approval", "decision", "stale"} | OMIT
PARENT = WAIT | {"running", "interrupted", "failed", "done", "retrying"}
LINK = {"case", "request", "at", "run"}
SPEC = {"name", "kind", "after", "check"}
FIELDS = {"id", "state", "proof"} | SPEC | LINK
TEXT = {"goal", "constraints", "decisions"}
ALERTS = ("unknown", "failed", "stale", "interrupted", "decision", "approval", "unverified", "draft")
NAMES = dict(pending="未着手", draft="暫定", ready="実行可能", running="実行中", done="完了",
             blocked="依存待ち", approval="承認待ち", decision="判断待ち", retrying="再試行中",
             failed="失敗", interrupted="中断", unknown="不明", stale="失効", cancelled="取消",
             skipped="不要", unverified="未検証")


def line(value, limit=140):
    return isinstance(value, str) and 0 < len(value) <= limit and value.isprintable() and value.strip()


def check(ok):
    require(ok, "invalid_work", 2)


def validate(plan):
    check(line(plan["goal"]))
    for key in ("constraints", "decisions"):
        rows = plan[key]
        check(isinstance(rows, list) and len(rows) <= 12 and all(line(x) for x in rows))
    steps = plan["steps"]
    check(isinstance(steps, list) and 1 <= len(steps) <= 256)
    graph, used = {}, set()
    for row in steps:
        check(isinstance(row, dict) and row.keys() <= FIELDS and SPEC | {"id", "state"} <= row.keys())
        key, kind, state, after = (row[k] for k in ("id", "kind", "state", "after"))
        check(ident(key) and key not in graph and line(row["name"], 60) and line(row["check"]))
        check(isinstance(after, list) and len(after) <= 64 and all(ident(i) for i in after)
              and len(set(after)) == len(after))
        graph[key] = after
        check(kind in EFFECTS | {"parent", "apply"} and state in (PARENT if kind == "parent" else WAIT))
        check(ident(row.get("proof")) if state == "done" else "proof" not in row)
        if LINK & row.keys():
            field = "run" if kind == "apply" else "request"
            check(kind != "parent" and state not in OMIT | {"draft", "stale"}
                  and ident(row.get("case")) and ident(row.get(field))
                  and (LINK & row.keys()) == ({"case", "run"} if kind == "apply" else {"case", "request", "at"}))
            if kind != "apply":
                check(count(row["at"]) and row["at"] > 0)
            link = (row["case"], field, row[field])
            check(link not in used)
            used.add(link)
    check(all(set(deps) <= graph.keys() for deps in graph.values()))
    try:
        return tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise Stop("cyclic_plan", 2) from exc


def branch(client):
    if not any((p / ".git").exists() for p in (client.root, *client.root.parents)):
        return None
    # Read refs only. No status, filters, project scripts or external diff tools.
    parts = []
    for args in (("symbolic-ref", "-q", "HEAD"), ("rev-parse", "--verify", "--quiet", "HEAD")):
        rc, raw = execute(["git", "--no-optional-locks", *args], client.root, client.env, 5, limit=4096)
        require(rc in (0, 1) and bool(raw) == (rc == 0), "git_check_failed", 4)
        parts.append(raw.hex())
    require(any(parts), "git_check_failed", 4)
    return digest(parts)


def prefix(client, path):
    return "work-" + digest([client.project, path.stem, str(client.root), str(client.state)]) + "-"


def location(client, path, name):
    return path.parent / (prefix(client, path) + digest(name) + ".json")


def read_plan(client, path, file):
    require(file.is_file() and not file.is_symlink() and file.stat().st_nlink == 1, "work_unavailable")
    plan = decode(regular(file, MAX_SIZE))
    require(isinstance(plan, dict) and plan.pop("checksum", None) == digest(plan)
            and type(plan["version"]) is int and plan["version"] == 1
            and ident(plan["id"]) and file == location(client, path, plan["id"])
            and (plan["head"] is None or is_hash(plan["head"]))
            and ("finish" not in plan or ident(plan["finish"]))
            and count(plan["revision"]) and plan["revision"] and line(plan["updated"]), "invalid_record")
    validate(plan)
    client.guard(fields=plan)
    return plan


def list_work(client, path, opts):
    check(all(s.isascii() and s.isdecimal() and len(s) <= 8 for s in opts.values()))
    offset, limit = int(opts.get("offset", 0)), int(opts.get("limit", 10))
    check(1 <= limit <= 100)
    current = branch(client)
    items = []
    files = sorted(path.parent.glob(prefix(client, path) + "*.json"),
                   key=lambda f: (f.lstat().st_mtime_ns, f.name), reverse=True)
    for file in files[offset:offset + limit]:
        try:
            plan = read_plan(client, path, file)
            items.append({k: plan[k] for k in ("id", "goal", "revision", "updated")} |
                         {"same_head": plan["head"] == current})
        except (Stop, OSError, KeyError, TypeError, ValueError):
            items.append({"status": "unknown"})
    return {"works": items, "total": len(files)}


def revise(plan, patch):
    """Merge by ID. Changes to a premise invalidate its transitive consumers only."""
    check(isinstance(patch, dict) and patch.keys() <= TEXT | {"steps", "remove", "finish", "adopt_head"})
    if "adopt_head" in patch:
        check(len(patch) == 1 and plan["revision"] and is_hash(patch["adopt_head"]))
        require(plan["head"] != patch["adopt_head"], "head_changed", 4)
        # Observe the exact new branch/commit again before writing. Never modify Git.
        plan["head"] = patch["adopt_head"]
        plan.pop("mark", None)
    changes, remove = patch.get("steps", []), patch.get("remove", [])
    check(isinstance(changes, list) and isinstance(remove, list) and all(ident(k) for k in remove))
    rows = {s["id"]: s for s in plan["steps"]}
    check(set(remove) <= rows.keys() and len(remove) == len(set(remove)))
    for key in remove:
        del rows[key]
    touched: set[str] = set()
    changed, edits = set(), set()
    global_edit = "adopt_head" in patch or any(plan.get(k) != patch[k] for k in TEXT & patch.keys())
    for item in changes:
        check(isinstance(item, dict) and ident(item.get("id")) and item["id"] not in touched | set(remove))
        key = item["id"]
        touched.add(key)
        old = rows.get(key)
        row = (old or dict(kind="parent", state="pending", after=[])) | item
        if old and old["kind"] != row["kind"]:
            # A new owner or action has no authority over the previous operation.
            row = {k: v for k, v in old.items() if k in SPEC} | {"state": "pending"} | item
        if row["state"] != "done" and "proof" not in item:
            row.pop("proof", None)
        if row["state"] in OMIT | {"draft", "stale"}:
            check(not (LINK & item.keys()))
            for field in LINK:
                row.pop(field, None)
        if old and any(old.get(k) != row.get(k) for k in SPEC):
            edits.add(key)
        if old and (("case" in old and any(old.get(k) != row.get(k) for k in LINK))
                    or (old["state"] == "done" and old != row)
                    or (old["state"] != "decision" and row["state"] == "decision")):
            changed.add(key)
        rows[key] = row
    plan.update({k: patch[k] for k in TEXT & patch.keys()}, steps=list(rows.values()))
    order = validate(plan)
    invalid = []
    for key in order:
        row = rows[key]
        if not plan["revision"] or row["state"] in OMIT:
            continue
        if global_edit or changed.intersection(row["after"]) or key in edits:
            changed.add(key)
            if row["state"] not in ("draft", "pending") or "case" in row:
                for field in LINK | {"proof"}:
                    row.pop(field, None)
                row["state"] = "stale"
                invalid.append(key)
    if patch:
        plan.pop("finish", None)
    if "finish" in patch:
        check(ident(patch["finish"]))
        plan["finish"] = patch["finish"]
    return invalid, touched


def application(client, path, state, run):
    """A receipt remains historical. Only a matching chain ending at this tree can close work."""
    case = state["case_id"]
    data = read_receipt(path, client.project, case, run)
    if data is None:
        return {"status": "not_recorded"}, None
    project = {"status": data["project"]["status"], "applied": True}
    if not data.get("progress"):  # Phase 6 receipts cannot certify the current tree.
        return project, None
    client.guard(fields=data)
    facts = data["progress"]
    v = data["verification"]
    require(all(data[k] == state[k] for k in ("project_id", "case_id", "revision", "plan_id",
                                             "run_id", "source", "input_sha256"))
            and data["run_id"] == run and is_hash(data["plan_id"]) and ident(data["reference"])
            and line(data["ended_at"], 48) and (data.get("resolution") is None or ident(data["resolution"]))
            and all(count(facts[k]) for k in ("manual", "findings", "unchecked"))
            and v["scope"] == "candidate" and v["status"] == "passed" and v["passed"] > 0
            and all(ident(facts[k]) for k in ("run_operation", "review_operation", "check_operation"))
            and is_hash(facts["evidence_sha256"]) and is_hash(facts["before"])
            and (project["status"] != "passed" or is_hash(facts["after"]))
            and (not (data["open_count"] or facts["manual"] or facts["findings"] or facts["unchecked"])
                 or ident(data.get("resolution"))), "invalid_receipt")
    if "ignored" in facts or "ignored_sha256" in facts:
        require(is_hash(facts["ignored_sha256"]), "invalid_receipt")
        project["ignored_current"] = ignored_stamp(client, facts["ignored"]) == facts["ignored_sha256"]
    return project, data


def case_view(client, path, case, rows, detail):
    """One current snapshot per case. Look up old requests only when explicitly linked."""
    kinds = {r["kind"] for r in rows}
    doc = client.call("show" if kinds & {"study", "compare", "review"} else "status", case)
    op = doc["operation"]
    requests = {r["request"] for r in rows if "request" in r}
    revision = doc["revision"]
    targets = [r["run"] for r in rows if "run" in r]
    require(len(targets) <= 1, "ambiguous_application")
    project, saved = application(client, path, doc, targets[0]) if targets else (None, None)
    history = [op] if op else []
    if detail or saved or (op and requests - {op["request_id"]}):
        # Keep newer operations through the last linked request. An isolated old
        # success cannot show whether a later review replaced it.
        history = []
        missing = requests.copy()
        for page in client.history_pages(case, revision):
            require(all(page[k] == doc[k] for k in (*BOUND, "input_state", "status", "plan_valid")),
                    "revision_conflict", 4)
            operations = page["data"]["operations"]
            history.extend(operations)
            missing.difference_update(o["request_id"] for o in operations)
            if not detail and not saved and not missing:
                break
    budget = usage(client, history) if detail else None
    if history or op:
        require(history and op and history[0]["id"] == op["id"] and history[0]["status"] == op["status"],
                "incomplete_history")
    by_request = {o["request_id"]: o for o in history if o["request_id"]}
    require(len(by_request) == sum(bool(o["request_id"]) for o in history)
            and len(history) == len({o["id"] for o in history}), "duplicate_operation")
    # A baseline verification has no run ID. Its scope is lost from the default status
    # once a candidate exists. Query exactly that request, never borrow the candidate's pass.
    baselines = {}
    for key in requests & by_request.keys():
        past = by_request[key]
        if past["action"] == "verify" and past["run_id"] is None:
            selected = doc if past == op and doc["verification"]["scope"] == "baseline" else client.call(
                "status", case, "--request-id", key)
            require(selected["revision"] == revision and selected["operation"]["id"] == past["id"],
                    "request_conflict")
            baselines[key] = selected
    # A live review masks verification.status with "running" at the case level.
    # Only a targeted public response can confirm the earlier checks on this exact candidate.
    checked_doc = doc
    if (op and op["action"] == "review" and op["status"] == "running" and doc["plan_valid"]
            and doc["input_state"] == "current" and is_hash(doc["candidate_sha256"])
            and kinds & {"run", "verify"} and doc["verification"]["scope"] == "candidate"):
        source = "verify" if doc["verification"]["source"] == "recheck" else "run"
        target = latest(history, source, doc)
        require(ident(target["request_id"]), "incomplete_history")
        checked_doc = client.call("status", case, "--request-id", target["request_id"])
        require(checked_doc["operation"]["id"] == target["id"]
                and all(checked_doc[k] == doc[k] for k in (*BOUND, "plan_valid", "input_state")
                        if k != "verification")
                and checked_doc["verification"]["source"] == doc["verification"]["source"], "request_conflict")
    if saved:
        facts = saved["progress"]
        checked = "verify" if saved["verification"]["source"] == "recheck" else "run"
        for action, key in (("run", "run_operation"), ("review", "review_operation"), (checked, "check_operation")):
            require(latest(history, action, saved)["id"] == facts[key], "incomplete_history")
    return dict(doc=doc, ops=by_request, history=history, budget=budget, project=project, saved=saved,
                baselines=baselines, checked_doc=checked_doc)


def verified_chain(client, cases):
    passed = {case: info["saved"]["progress"] for case, info in cases.items()
              if info.get("saved") and info["project"]["status"] == "passed"
              and info["project"].get("ignored_current", True)}
    accepted: set[str] = set()
    if passed:
        try:
            stamp, _ = passive_snapshot(client)
        except Stop as exc:
            # An unavailable outer verifier invalidates current proof, not the historical receipts.
            # Keep the same snapshot mandatory for apply and propagate unrelated failures.
            if str(exc) not in ("full_check_unconfirmed", "full_check_required", "invalid_harness_root"):
                raise
            for case in passed:
                cases[case]["project"]["reason"] = str(exc)
            return accepted
        while passed:
            # An ignored-only edit leaves the shared Git tree unchanged. Its
            # separate proof can match alongside an ordinary predecessor.
            for case in [c for c, f in passed.items() if "ignored" in f and f["before"] == f["after"] == stamp]:
                accepted.add(case)
                del passed[case]
            links = [case for case, facts in passed.items() if facts["after"] == stamp]
            if len(links) != 1:
                break
            accepted.add(links[0])
            stamp = passed.pop(links[0])["before"]
    return accepted


def application_state(row, info, accepted):
    doc = info["doc"]
    project = info["project"]
    row.update(project=project["status"], applied=project.get("applied", False))
    if project["status"] == "unknown":
        return "unknown"
    if row["applied"]:
        if "reason" in project:
            row.update(historical=True, reason=project["reason"])
            return "unverified"
        if project["status"] != "passed":
            return {"failed": "failed", "interrupted": "interrupted", "changed": "stale"}.get(
                project["status"], "unverified")
        if accepted:
            data = info["saved"]
            row.update(patch=data["patch_sha256"], approval_ref=data["reference"],
                       resolution=data.get("resolution"), verified_at=data["ended_at"])
            return "done"
        return "stale" if info["saved"] else "unverified"
    if doc["run_id"] != row["run"] or doc["input_state"] != "current":
        return "stale"
    return "approval" if doc["status"] == "checked" else "unverified"


def check_record(info, op):
    """Show checks only when the request, plan, run and input agree."""
    kind = op["action"]
    exact = info["baselines"].get(op["request_id"])
    doc = exact or (info["doc"] if kind == "review" else info["checked_doc"])
    if exact and (doc["status"] == "superseded" or doc["plan_id"] != info["doc"]["plan_id"]):
        return None
    if any(op[k] != doc[k] for k in ("plan_id", "run_id", "input_sha256")):
        return None
    # The public baseline status identifies replacements. Other checks need the latest operation.
    if not exact and kind in ("verify", "review"):
        ids = (o["id"] for o in info["history"] if o["action"] == kind and o["run_id"] == op["run_id"])
        if next(ids, None) != op["id"]:
            return None
    return doc


def operation_state(row, info, accepted):
    doc, kind = info["doc"], row["kind"]
    row["revision"] = doc["revision"]
    if kind == "apply":
        return application_state(row, info, accepted)
    op = info["ops"].get(row["request"])
    if not op:
        if doc["input_state"] != "current":
            return "stale"
        if row["at"] != doc["revision"]:
            return "unknown"
        return row["state"] if row["state"] != "pending" else "approval"
    if op["revision"] != row["at"] or op["action"] != kind or op["origin"] != "parent":
        return "unknown"
    row.update(operation=op["id"], result=op["status"], reason=op["reason"], elapsed_ms=op["elapsed_ms"],
               plan=op["plan_id"], run=op["run_id"], metrics_complete=op["metrics_complete"])
    if not accepted and (doc["input_state"] != "current" or doc["status"] in ("superseded", "artifact_invalid")):
        return "stale"
    if kind in ("run", "verify", "review"):
        linked = check_record(info, op)
        if linked is None:
            return "stale"
        doc = linked
        row["verification"] = doc["verification"]
    if op["status"] == "running":
        return "retrying" if doc["attempt"] > 1 and kind == "run" else "running"
    if op["status"] != "succeeded":
        return "unverified" if op["status"] == "partial" else op["status"]
    if (not op["metrics_complete"] or op["reason"] is not None or not is_hash(op["approval_digest"])
            or not ident(op["reference"])):
        return "unknown"
    row["approval_ref"] = op["reference"]
    if kind in ("study", "compare"):
        active = {r["id"] for r in doc["data"]["items"] if not r.get("retired")} - set(doc["data"]["expired"])
        items = op["item_ids"]
        if not items or not isinstance(items, list) or not all(count(i) for i in items) or not set(items) <= active:
            return "stale"
        row["items"] = items
        return "unverified" if op.get("omitted") or op["model_calls"] != 1 else "done"
    return checked_state(row, doc, op, info["saved"] if accepted else None)


def checked_state(row, doc, op, saved):
    kind = op["action"]
    baseline = kind == "verify" and op["run_id"] is None
    if saved and baseline:
        row.pop("verification")
        row["historical"] = True
        return "done" if op["check_calls"] and op["revision"] < saved["revision"] else "unverified"
    if saved:
        marker = {"run": "run_operation", "review": "review_operation", "verify": "check_operation"}[kind]
        if op["id"] != saved["progress"][marker] or op["candidate"] != saved["candidate_sha256"]:
            return "stale"
        row.update(verification=saved["verification"], historical=True)
        return "done"
    v = doc["verification"]
    if not doc["plan_valid"] or v["status"] != "passed":
        return "failed" if v["status"] == "failed" else "unverified"
    if baseline:
        return "done" if v["scope"] == "baseline" and v["source"] == "baseline" else "unverified"
    if (doc["status"] != "checked" or v["scope"] != "candidate" or not is_hash(op["candidate"])
            or op["candidate"] != doc["candidate_sha256"]):
        return "unverified"
    if kind == "run":
        return "done" if op["model_calls"] and op["check_calls"] else "unknown"
    if kind == "verify":
        return "done" if v["source"] == "recheck" and op["check_calls"] else "unverified"
    review = doc["data"]["review"]
    if (review.get("operation_id") != op["id"] or review.get("candidate") != op["candidate"]
            or review.get("run_id") != op["run_id"] or review.get("status") != "succeeded"
            or review.get("coverage") != "diff_provided" or op.get("coverage") != "diff_provided"
            or review.get("diff_included") is not True or review.get("origin") != "sol"
            or not all(isinstance(review.get(k), list) for k in ("findings", "unchecked"))
            or review.get("omitted") != 0 or op.get("omitted") != 0 or op["model_calls"] != 1):
        return "unverified"
    row.update(findings=len(review["findings"]), unchecked=len(review["unchecked"]))
    if row["findings"] != op["findings"] or row["unchecked"] != op["unchecked_count"]:
        return "unknown"
    return "decision" if row["findings"] or row["unchecked"] else "done"


def other_operation(doc, group):
    """Surface a concurrent retry or review without overwriting the linked result."""
    op = doc["operation"]
    if not op or op["request_id"] in {r["request"] for r in group if "request" in r}:
        return None
    risk = "unverified" if op["status"] == "partial" else op["status"]
    if risk == "succeeded" and op["action"] == "review":
        if op.get("coverage") != "diff_provided" or op.get("omitted") != 0:
            risk = "unverified"
        elif any(op.get(k) != 0 for k in ("findings", "unchecked_count")):
            risk = "decision"
    if risk != "succeeded":
        return dict(case=doc["case_id"], action=op["action"], state=risk, operation=op["id"])
    return None


def observe(client, path, plan, detail=None):
    order = validate(plan)
    head = branch(client)
    current = head == plan["head"]
    rows = {s["id"]: dict(s) for s in plan["steps"]}
    groups: dict[str, list[dict]] = {}
    cases = {}
    for row in rows.values():
        if "case" in row and row["state"] not in OMIT and current:
            groups.setdefault(row["case"], []).append(row)
    for case, group in groups.items():
        try:
            cases[case] = case_view(client, path, case, group, any(r["id"] == detail for r in group))
        except (Stop, OSError, KeyError, ValueError, TypeError) as exc:
            cases[case] = {"error": exc.output["error"]["code"] if isinstance(exc, Stop) else "invalid_record"}
    accepted = verified_chain(client, cases)
    opened: int | None = 0
    manual: int | None = 0
    attention = []
    for case, info in cases.items():
        if "doc" in info and case not in accepted:
            opened += info["doc"]["open_count"]
            manual += info["doc"]["verification"]["manual_count"]
            issue = other_operation(info["doc"], groups[case])
            if issue:
                attention.append(issue)
    for key in order:
        row = rows[key]
        if row["state"] in OMIT:
            continue
        waiting = [dep for dep in row["after"] if rows[dep]["state"] != "done"]
        if not current:
            row["state"] = "stale"
            continue
        if "case" in row:
            info = cases[row["case"]]
            if "error" in info:
                row.update(state="unknown", reason=info["error"])
            else:
                observed = operation_state(row, info, row["case"] in accepted)
                if row["state"] != "decision" or observed not in ("approval", "done"):
                    row["state"] = observed
                if detail == key:
                    row["budget"] = info["budget"]
                    if row.get("request") in info["ops"]:
                        op = info["ops"][row["request"]]
                        row["budget"]["retry_remaining"] = retry_remaining(client, info["history"], op)
        elif row["state"] == "pending":
            row["state"] = "ready"
        if waiting:
            row["waiting"] = waiting
            if row["state"] in {"ready", "approval"}:
                row["state"] = "blocked"
            elif row["state"] == "done":
                row["state"] = "stale"
    counts = Counter(row["state"] for row in rows.values())
    total = sum(v for k, v in counts.items() if k not in OMIT)
    all_done = counts["done"] == total
    complete = bool(all_done and accepted and not opened and not manual and not attention and
                    all(r.get("case") in accepted for r in rows.values()
                        if r["kind"] in ("run", "review", "apply") and r["state"] not in OMIT))
    status = "completed" if complete and plan.get("finish") else "unverified" if all_done else "active"
    if complete:
        require(branch(client) == plan["head"], "head_changed", 4)
    if not current or any("error" in c for c in cases.values()):
        opened = manual = None
    result = dict(id=plan["id"], revision=plan["revision"], status=status, counts=counts, done=counts["done"],
                  total=total, open=opened, manual=manual, same_head=current)
    # No progress notification for ticks of the clock or for a budget read alone.
    marks = {k: digest({f: v for f, v in r.items() if f not in ("elapsed_ms", "revision", "budget")})[:24]
             for k, r in rows.items()}
    # Detect another session's edit even if only the case revision changed.
    versions = {case: info["doc"]["revision"] for case, info in cases.items() if "doc" in info}
    if not current:
        result["current_head"] = head
    if attention:
        result["other_operations"] = Counter(a["state"] for a in attention)
        result["attention"] = attention
    result["cursor"] = digest([plan["id"], head, {k: plan[k] for k in TEXT}, status, opened, manual,
                               versions, list(marks.items()), *attention])[:24]
    return result, rows, marks


def track(client, path, name, revision, patch):
    file = location(client, path, name)
    if file.exists() or file.is_symlink():
        plan = read_plan(client, path, file)
    else:
        require(revision == 0, "work_unavailable", 4)
        client.call("list", None, "--limit", "1")
        plan = dict(id=name, version=1, revision=0, head=branch(client), steps=[], constraints=[], decisions=[])
    require(plan["revision"] == revision, "work_conflict", 4)
    check(isinstance(patch, dict) and (revision or "goal" in patch))
    client.guard(fields=patch)
    previous_targets = {(r["id"], r["case"], r["run"]) for r in plan["steps"] if "run" in r}
    invalid, touched = revise(plan, patch)
    # The activation lease excludes apply during registration. Never attach a pre-existing
    # receipt to a new goal, even if the user later supplies a finish reference.
    for row in plan["steps"]:
        if "run" in row and (row["id"], row["case"], row["run"]) not in previous_targets:
            target = receipt(path, row["case"], row["run"])
            require(not target.exists() and not target.is_symlink(), "historical_application", 4)
    plan.update(revision=revision + 1, updated=datetime.now(timezone.utc).isoformat())
    view, rows, marks = observe(client, path, plan)
    require(view["same_head"], "head_changed", 4)
    for key in touched:
        row = rows[key]
        if row.get("proof") or "request" in row or row["state"] in ("running", "retrying"):
            require(not row.get("waiting"), "dependency_wait", 4)
    if "finish" in patch:
        require(view["status"] == "completed", "not_verified", 4)
    # Keep a single baseline and only the changed hashes of its predecessor.
    context = digest({k: plan[k] for k in TEXT})
    old = plan.get("mark", {})
    if old.get("context") != context:
        old = {}
    previous = old.get("rows", {})
    plan["mark"] = dict(cursor=view["cursor"], context=context, rows=marks, previous=old.get("cursor"),
                        delta={k: previous.get(k) for k in previous.keys() | marks.keys()
                               if previous.get(k) != marks.get(k)})
    client.guard(fields=plan)
    plan["checksum"] = digest(plan)
    require(len(json.dumps(plan)) <= MAX_SIZE, "work_size", 2)
    record(file, plan)
    return dict(revision=plan["revision"], cursor=view["cursor"], invalidated=invalid, status=view["status"])


def difference(plan, marks, since):
    mark = plan.get("mark", {})
    if not isinstance(mark, dict) or since not in (mark.get("cursor"), mark.get("previous")):
        return None
    if not isinstance(mark.get("rows"), dict) or not isinstance(mark.get("delta"), dict):
        return None
    before = dict(mark["rows"])
    if since == mark.get("previous"):
        before.update(mark["delta"])
    if not all(ident(k) and (v is None or ident(v)) for k, v in before.items()):
        return None
    return {k for k in marks.keys() | before.keys() if marks.get(k) != before.get(k)}


def view_work(client, path, name, opts, *, resume):
    file = location(client, path, name)
    plan = read_plan(client, path, file)
    detail = opts.get("step")
    view, rows, marks = observe(client, path, plan, detail)
    require(not detail or detail in rows, "step_not_found", 2)
    # A concurrent plan update must not be mistaken for a consistent new baseline.
    require(decode(regular(file, MAX_SIZE)) == plan | {"checksum": digest(plan)}, "work_conflict", 4)
    focus = [k for state in ("running", "retrying", *ALERTS, "ready")
             for k, row in rows.items() if row["state"] == state]
    if not focus:
        focus = [k for k, row in rows.items() if row["state"] == "blocked"]
    view["focus"] = focus[:3]
    attention = view.pop("attention", [])
    if attention and (resume or detail):
        view["attention"] = [a for a in attention if resume or a["case"] == rows[detail].get("case")][:3]
    if detail:
        view["steps"] = [rows[detail]]
    elif resume:
        view.update({k: plan[k] for k in TEXT}, updated=plan["updated"], finish=plan.get("finish"),
                    steps=[rows[k] for k in focus[:3]])
        for label, states in (("done_ids", {"done"}), ("pending_ids", {"ready", "blocked", "draft"}),
                              ("deliverables", {"done"})):
            keys = [k for k, r in rows.items() if r["state"] in states and
                    (label != "deliverables" or r["kind"] == "apply")]
            view[label] = keys[:3]
            if len(keys) > 3:
                view[label + "_omitted"] = len(keys) - 3
    elif opts.get("summary") or "since" in opts:
        since = opts.get("since")
        changed = (set() if since == view["cursor"] else difference(plan, marks, since)) if since else None
        if since:
            view["reset"] = changed is None
            view["unchanged"] = since == view["cursor"]
        if changed is None:
            view.update(goal=plan["goal"], record=file.name)
        view["steps"] = [{k: row[k] for k in ("id", "name", "kind", "state")}
                         for key, row in rows.items() if changed is None or key in changed]
        if changed:
            view["removed"] = sorted(changed - rows.keys())
    return view if opts.get("json") else render(view, rows, resume, detail)


def render(view, rows, resume, detail):
    counts = view["counts"]
    parts = [f"{view['done']}/{view['total']}工程完了"]
    if view["status"] != "active":
        parts.append("依頼完了" if view["status"] == "completed" else "依頼完了は未確認")
    if not view["same_head"]:
        parts.append("ブランチまたはHEAD変更")
    shown = set()
    if "steps" not in view:
        for key in view["focus"][:2]:
            row = rows[key]
            parts.append(f"{short(row['name'], 24)} {NAMES[row['state']]}")
            shown.add(row["state"])
    parts.extend(f"{NAMES[state]}{counts[state]}" for state in ALERTS
                 if counts[state] and (state not in shown or counts[state] > 1))
    parts.extend(f"別操作の{NAMES[state]}{n}" for state, n in view.get("other_operations", {}).items())
    if view["open"] is None:
        parts.append("未解決数不明")
    elif view["open"] or view["manual"]:
        parts.append(f"未解決{view['open']} 手動{view['manual']}")
    if "reset" in view:
        if view["reset"]:
            parts.append("基準不一致・全件表示")
        elif view["unchanged"]:
            if len(parts) == 1:
                return "変化なし"
            parts.insert(0, "変化なし")
        elif not view["steps"] and not view.get("removed"):
            parts.append("案件または集計が変更・再照合")
    out = []
    if "goal" in view:
        out.append(f"{view['goal']}  版{view['revision']}")
    out.append("｜".join(parts))
    out.extend(f"! {i['case']} {STAGES[i['action']]} {NAMES[i['state']]} 操作ID {i['operation']}"
               for i in view.get("attention", ()))
    if resume:
        for field, title in (("constraints", "制約"), ("decisions", "決定")):
            if view[field]:
                out.append(title + "  " + " / ".join(view[field]))
        out.append("内訳  " + "  ".join(f"{NAMES[k]}{v}" for k, v in counts.items()))
        for field, title in (("done_ids", "完了"), ("pending_ids", "未着手"), ("deliverables", "成果物")):
            if view[field]:
                omitted = view.get(field + "_omitted")
                out.append(title + " " + " ".join(view[field]) + (f" ほか{omitted}件" if omitted else ""))
        if view["finish"]:
            out.append(("最終確認 " if view["status"] == "completed" else "過去の確認 ") + view["finish"])
        out.append("承認は再照合。履歴から再実行しない")
    for row in view.get("steps", ()):
        state, key = row["state"], row["id"]
        mark = {"done": "✓", "running": "▶", "retrying": "▶", "failed": "×", "ready": "○"}.get(state, "·")
        owner = "親" if row["kind"] in ("parent", "apply") else "Sol"
        out.append(f"{mark} {key} {row['name']}  {owner}  {NAMES[state]}")
        if row.get("case") and (resume or detail):
            request = f"  依頼ID {row['request']}" if row.get("request") else ""
            out.append(f"  現在の案件を照会  resume {row['case']}{request}")
        if row.get("waiting"):
            out.append("  前提待ち " + ", ".join(row["waiting"]))
        if not detail:
            continue
        out.append("  完了条件 " + row["check"])
        if row.get("reason"):
            reason = row["reason"]
            action = "操作 " + LABELS[row["result"]] if "result" in row else "理由"
            detail_text = "" if reason == row.get("result") else "  " + LABELS.get(reason, reason)
            out.append(f"  {action}{detail_text}")
        for field, title in (("proof", "根拠"), ("findings", "指摘"), ("unchecked", "未確認")):
            if row.get(field) is not None:
                out.append(f"  {title} {row[field]}")
        if "project" in row:
            applied = {True: "適用済み", False: "適用記録なし", None: "適用不明"}[row["applied"]]
            label = "適用時の全体検証" if row.get("historical") else "全体検証"
            out.append(f"  原本 {applied}  {label} {LABELS[row['project']]}")
        if "verification" in row:
            out.append("  " + check_summary(row["verification"], bool(row.get("historical"))))
        if "budget" in row and state != "stale":
            out.append("  " + budget_line(row["budget"], row["kind"], row["budget"].get("retry_remaining")))
    out.extend(f"− {key} 削除" for key in view.get("removed", ()))
    return "\n".join(out)
