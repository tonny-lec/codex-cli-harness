"""Local, read-only aggregates. All identifiers stay inside the join."""
from collections import Counter
from datetime import datetime, timezone
import re

from acceptance import BOUND
from dashboard import project_record
from protocol import EFFECTS, ERRORS, Stop, count, decode, execute, require

HOOKS = {"SessionStart", "UserPromptSubmit", "PreToolUse", "PermissionRequest", "PostToolUse", "Stop", "SessionEnd"}
REASONS = set.union(*ERRORS.values())
MISSING = ("cases_started cases_completed case_completion_rate resume_success user_interventions "
           "parent_tokens combined_tokens parent_return_bytes billed_tokens cost false_positives "
           "unnecessary_approvals unnecessary_calls skill_usage duplicate_executions rejection_repeated "
           "study_for_missing_context requested_material plan_rework").split()


def instant(text):
    try:
        # Python 3.10 accepts six fractional digits, chrono can produce nine.
        stamp = re.sub(r"(\.\d{6})\d+", r"\1", text.removesuffix("Z") + ("+00:00" if text.endswith("Z") else ""))
        value = datetime.fromisoformat(stamp)
        require(value.tzinfo is not None, "invalid_timestamp")
        return value.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise Stop("invalid_timestamp") from exc


def rate(positive, total):
    return dict(numerator=positive, denominator=total, ratio=positive / total if total else None)


def duration(values):
    ordered = sorted(values)
    n = len(ordered)
    return dict(count=n, total=sum(ordered) if n else None, p50=ordered[(n - 1) // 2] if n else None,
                p90=ordered[(9 * n - 1) // 10] if n else None)


def stage(ops):
    measured = [o for o in ops if o["metrics_complete"] and o["status"] != "running"]
    complete = bool(ops) and len(measured) == len(ops)
    tokens = [n for o in ops for n in o["tokens_shown"] if n is not None]
    calls = sum(o["model_calls"] for o in ops)
    known = all(len(o["tokens_shown"]) == o["model_calls"] for o in ops)
    retry = [n for o in ops for n in o["tokens_shown"][1:]]
    failures = Counter(o["reason"] if o["reason"] in REASONS else "other" for o in ops if o["reason"])
    def recorded(key):
        return sum(o[key] for o in ops) if complete and all(count(o.get(key)) for o in ops) else None
    return dict(operations=len(ops), status=Counter(o["status"] for o in ops), reasons=failures,
                timeouts=failures["timeout"], metrics_complete=len(measured),
                failed_checks=recorded("failed_checks"), holdout_failures=recorded("holdout_failures"),
                retry_calls=sum(max(0, o["model_calls"] - 1) for o in ops) if complete else None,
                retry_tokens_shown=sum(retry) if complete and known and retry and None not in retry else None,
                elapsed_ms=duration(o["elapsed_ms"] for o in measured),
                model_calls_observed=calls if ops else None, model_calls=calls if complete else None,
                check_calls_observed=sum(o["check_calls"] for o in ops) if ops else None,
                prompt_bytes_observed=sum(o["prompt_bytes"] for o in ops) if ops else None,
                tokens_shown_known=sum(tokens) if tokens else None, tokens_shown_count=len(tokens),
                tokens_shown=sum(tokens) if complete and calls and known and calls == len(tokens) else None)


def hooks(client, days):
    rc, raw = execute([client.program(), "telemetry", "summary", "--days", str(days), "--json"],
                      client.root, client.env, min(client.timeout, 30))
    require(rc == 0, "telemetry_unavailable")
    doc = decode(raw)
    start, end = instant(doc["from_utc"]), instant(doc["to_utc"])
    require(doc["days"] == days and start < end, "invalid_period")
    data = dict(scope="installation", coverage=doc["coverage"], total_events=None)
    # Tool names, individual reasons and unknown event names can contain project identifiers.
    if doc["coverage"]["state"] != "unavailable" and doc["total_events"]:
        data.update(total_events=doc["total_events"], by_role=doc["by_role"], blocks_by_role=doc["blocks_by_role"],
                    events_by_role={role: {k: v for k, v in rows.items() if k in HOOKS}
                                    for role, rows in doc["events_by_role"].items()},
                    verification_by_role=doc["verification_by_role"], stop_blocks=doc["stop_blocks"],
                    pre_tool_blocks=sum(doc["pre_tool_blocks"].values()),
                    blocked=doc["by_decision"].get("block", 0),
                    permission_requests=doc["by_event"].get("PermissionRequest", 0),
                    duration_ms={k: v for k, v in doc["duration_ms"].items() if k in HOOKS})
    return data, start, end


def cases(client, coverage):
    rows = {}
    offset = 0
    total = None
    while total is None or offset < total:
        page = client.call("list", None, "--offset", offset, "--limit", 100)["data"]
        if total is None:
            total = page["total"]
        require(total <= 10000 and page["total"] == total and len(page["cases"]) == min(100, total - offset),
                "incomplete_list")
        for item in page["cases"]:
            key = item["case_id"]
            if key in rows:
                require(rows[key] == item, "revision_conflict")
                coverage["duplicates"] += 1
            rows[key] = item
        offset += len(page["cases"])
    return rows


def check_rows(client, state, groups, coverage):
    case, run = state["case_id"], state["run_id"]
    doc = client.call("checks", case, "--run", run)
    require(all(doc[k] == state[k] for k in BOUND), "revision_conflict")
    rows = doc["data"]["rows"]
    require(len({(r["phase"], r["id"]) for r in rows}) == len(rows), "duplicate_check")
    for row in rows:
        if row["phase"] == "after":
            key = "holdout" if row["holdout"] else "public"
        elif row["phase"] == "replay" or (row["phase"] == "before" and row["kind"] == "red"):
            key = "reproduction"
        else:
            key = row["phase"]
        groups[key][row["status"]] += 1
    coverage["check_snapshots"] += 1
    coverage["manual_items"] += len(doc["data"]["manual"])


def snapshot(client, state, ops, groups, coverage):
    """Read only current retained results. Count historical exclusions separately."""
    case, run = state["case_id"], state["run_id"]
    if not run or not state["plan_valid"] or state["input_state"] != "current" or state["status"] in (
            "running", "superseded", "artifact_invalid"):
        return
    relevant = [o for o in ops if o["run_id"] == run and o["plan_id"] == state["plan_id"]]
    if any(o["action"] in ("run", "verify") for o in relevant):
        check_rows(client, state, groups, coverage)
    review = next((o for o in relevant if o["action"] == "review"), None)
    if review and review["status"] in ("succeeded", "partial"):
        view = client.call("show", case)
        stored = view["data"]["review"]
        require(all(view[k] == state[k] for k in BOUND) and stored["operation_id"] == review["id"]
                and stored["candidate"] == state["candidate_sha256"] and stored["run_id"] == run
                and len(stored["findings"]) == review["findings"], "review_mismatch")
        severity = [row["severity"] for row in stored["findings"]]
        require(set(severity) <= {"critical", "high", "medium", "low", "info"}, "invalid_severity")
        groups["severity"].update(severity)
        coverage["review_snapshots"] += 1


def observed(records, groups, project, coverage):
    ops = [o for rows in records.values() for o in rows]
    if not ops and (coverage["unreadable_cases"] or coverage["invalid_times"]):
        coverage["state"] = "unavailable"
        if coverage["unreadable_cases"] == coverage["cases_listed"]:
            coverage["lifetime_input_invalidations"] = None
        return dict(scope="project", cases_active=None, operations=None, runs=None, by_stage=None,
                    current_checks=None, first_attempt_pass=None, project=None, coverage=coverage)
    runs = [o for o in ops if o["action"] == "run"]
    tried = [o for o in runs if o.get("attempt_count") and o["metrics_complete"]]
    first = [o["first_attempt_passed"] for o in tried if o.get("first_attempt_passed") is not None]
    reviews = [o for o in ops if o["action"] == "review" and count(o.get("findings"))]
    coverage["excluded_runs"] = sum(len({o["run_id"] for o in rows if o["run_id"]
                                         and o["action"] in ("run", "verify")})
                                    for rows in records.values()) - coverage["check_snapshots"]
    coverage["excluded_reviews"] = len(reviews) - coverage["review_snapshots"]
    if not coverage["check_snapshots"]:
        coverage["manual_items"] = None
    studies = [sum(o["action"] == "study" for o in rows) for rows in records.values()]
    interrupted = sum(any(o["status"] == "interrupted" for o in rows) for rows in records.values())

    def outcome(group, key):
        counts = groups[group]
        return rate(counts[key], counts["passed"] + counts["failed"])

    checks = dict(groups=groups, public_pass=outcome("public", "passed"),
                  reproduction_pass=outcome("reproduction", "passed"), holdout_failure=outcome("holdout", "failed"))
    return dict(scope="project", cases_active=len(records), operations=len(ops),
                runs=sum(len({o["run_id"] for o in rows if o["run_id"]}) for rows in records.values()),
                origins=Counter(o["origin"] for o in ops),
                by_stage={k: stage([o for o in ops if o["action"] == k]) for k in sorted(EFFECTS)},
                interrupted_cases=rate(interrupted, len(records)),
                first_attempt_pass=rate(sum(first), len(first)),
                run_retry=rate(sum(o["attempt_count"] > 1 for o in tried), len(tried)),
                repeated_study=rate(sum(n > 1 for n in studies), sum(n > 0 for n in studies)),
                review_with_findings=rate(sum(bool(o["findings"]) for o in reviews), len(reviews)),
                review_unchecked=sum(o["unchecked_count"] for o in reviews)
                if reviews and all(count(o.get("unchecked_count")) for o in reviews) else None,
                current_checks=checks, project=dict(outcomes=project, failure=rate(
                    project["failed"], project["passed"] + project["failed"])), coverage=coverage)


def reflect(client, path, days):
    hook_data, start, end = hooks(client, days)
    coverage = Counter(duplicates=0, unreadable_cases=0, invalid_times=0, older=0, incomplete_metrics=0,
                       invalid_receipts=0, missing_snapshots=0, check_snapshots=0, review_snapshots=0,
                       lifetime_input_invalidations=0, manual_items=0)
    groups = {key: Counter() for key in ("public", "holdout", "reproduction", "before", "scope", "severity")}
    records, project = {}, Counter()
    entries = cases(client, coverage)
    coverage["cases_listed"] = len(entries)
    for case, item in entries.items():
        try:
            require(not item.get("error") and count(item["revision"]), "missing_case")
            state = client.call("status", case)
            require(state["revision"] == item["revision"], "revision_conflict")
            duplicates = []
            history = client.history(case, state["revision"], duplicates=duplicates)
            coverage["duplicates"] += len(duplicates)
        except (Stop, KeyError, TypeError):
            coverage["unreadable_cases"] += 1
            continue
        coverage["lifetime_input_invalidations"] += state["input_invalidations"]
        for run in {o["run_id"] for o in history if o["run_id"]}:
            saved = project_record(path, client.project, case, run)
            if saved["status"] == "not_recorded":
                continue
            try:
                stamp = instant(saved["ended_at"])
                require(stamp <= end, "future_receipt")
                if start <= stamp:
                    project[saved["status"]] += 1
            except (Stop, KeyError):
                coverage["invalid_receipts"] += 1
        for op in history:
            try:
                stamp = instant(op["started_at"])
                require(stamp <= end, "future_operation")
                if op["ended_at"] is not None:
                    require(stamp <= instant(op["ended_at"]) <= end, "invalid_interval")
                else:
                    require(not op["metrics_complete"] and op["status"] in ("running", "interrupted"),
                            "missing_end")
                if stamp < start:
                    coverage["older"] += 1
                    continue
            except Stop:
                coverage["invalid_times"] += 1
                continue
            coverage["incomplete_metrics"] += int(not op["metrics_complete"])
            records.setdefault(case, []).append(op)
        if case in records:
            try:
                snapshot(client, state, records[case], groups, coverage)
            except (Stop, KeyError, TypeError):
                coverage["missing_snapshots"] += 1
    coverage["state"] = "partial" if any(coverage[k] for k in (
        "duplicates", "unreadable_cases", "invalid_times", "incomplete_metrics", "invalid_receipts",
        "missing_snapshots")) else "observed"
    return dict(from_utc=start.isoformat(), to_utc=end.isoformat(), days=days, hooks=hook_data,
                sol=observed(records, groups, project, coverage), unavailable=dict.fromkeys(MISSING))
