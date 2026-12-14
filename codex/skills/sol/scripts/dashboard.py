"""Bounded views over current public records. No prompts, logs or second case store."""
from collections import Counter
import re

from acceptance import BOUND, receipt
from budget import retry_remaining, usage
from protocol import COUNTS, Stop, count, decode, digest, ident, is_hash, regular, require

STAGES = {"study": "調査", "compare": "比較", "run": "実装", "review": "レビュー", "verify": "検査"}
LABELS = {"running": "実行中", "succeeded": "完了", "failed": "失敗", "interrupted": "中断",
          "partial": "一部未検証", "planned": "計画あり", "checked": "候補検査済み", "decided": "方針確定",
          "research": "調査可能", "input_changed": "入力変更", "needs_scope": "範囲待ち",
          "incomplete": "未完了", "unknown": "不明", "not_run": "未実施", "not_recorded": "記録なし",
          "passed": "合格", "unavailable": "実行不可", "skipped": "スキップ", "no_target": "対象なし",
          "recheck_failed": "再検査失敗", "recheck_interrupted": "再検査中断", "changed": "検証中に変更",
          "artifact_invalid": "成果物無効", "superseded": "失効",
          "recheck_incomplete": "再検査未完了", "timeout": "時間切れ", "limit": "試行上限"}
PHASES = {"before": "変更前", "replay": "旧版で再現", "after": "変更後", "holdout": "うち独立", "scope": "変更範囲"}
STOPPED = ("failed", "partial", "interrupted")
KINDS = {"decision": "決定", "constraint": "条件", "open": "未解決", "risk": "懸念", "rejected": "却下"}


def short(value, length=140):
    clean = " ".join("".join(c if c.isprintable() else " " for c in value).split())
    return clean if len(clean) <= length else clean[:length] + "…"


def read_receipt(path, project, case, run):
    """An application receipt is historical evidence, never a current verification."""
    if not run:
        return None
    file = receipt(path, case, run)
    if not file.exists() and not file.is_symlink():
        return None
    row = decode(regular(file, 16384))
    if "progress" in row or "checksum" in row:
        require(row.pop("checksum", None) == digest(row))
    check = row["project"]
    require((row["project_id"], row["case_id"], row["run_id"]) == (project, case, run)
            and is_hash(row["approval_digest"]) and is_hash(row["candidate_sha256"])
            and is_hash(row["patch_sha256"]) and row["applied"] is True
            and isinstance(row["ended_at"], str)
            and check["status"] in ("passed", "failed", "timeout", "interrupted", "unknown", "not_run", "changed"))
    if check["status"] == "passed":
        require(row["outcome"] == "succeeded" and check["exit"] == 0 and check["changed"] is False
                and is_hash(check["snapshot"]))
    return row


def project_record(path, project, case, run):
    try:
        row = read_receipt(path, project, case, run)
        if row is None:
            return {"status": "not_recorded"}
        check = row["project"]
        return dict(status=check["status"], applied=True, historical=True, ended_at=short(row["ended_at"], 40),
                    candidate=row["candidate_sha256"], patch=row["patch_sha256"])
    except (Stop, OSError, ValueError, TypeError, KeyError):
        return {"status": "unknown", "applied": None}


def current(op, state, active=None):
    if state["input_state"] != "current" or state["status"] in ("superseded", "artifact_invalid"):
        return False
    if op["action"] in ("study", "compare"):
        if op["status"] in ("succeeded", "partial"):
            # status alone cannot establish that the study's evidence survived a refresh.
            return None if active is None else bool(active.intersection(op.get("item_ids") or []))
        if not state["operation"] or op["id"] != state["operation"]["id"]:
            return False
        # A later revision can reflect new input without replacing the last operation.
        if op["status"] != "running" and state["revision"] != op["revision"] + 1:
            return None
        return True
    return (state["plan_valid"] and op["plan_id"] == state["plan_id"] and op["run_id"] == state["run_id"]
            and op.get("input_sha256") == state["input_sha256"])


def summarize_op(op, state, active=None):
    if not op:
        return None
    return {k: op[k] for k in ("id", "action", "status", "reason", "elapsed_ms", "request_id",
                                "run_id", "origin", "revision", "metrics_complete")} | {
        "current": current(op, state, active),
        "approval_recorded": bool(is_hash(op["approval_digest"]) and ident(op["reference"]))}


def pending_regressions(task, rows):
    """Match the whole contract, including private rows, before naming public checks."""
    expected, pending, seen = [], [], set()
    for check in task["checks"]:
        name = check["id"]
        kinds = check.keys() & {"red", "replay", "post"}
        if len(kinds) > 1 or name in seen or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
            return None
        seen.add(name)
        private = "holdout" in check
        kind = next(iter(kinds), "control")
        if kind in ("red", "control"):
            expected.append((name, kind, private, "before", "passed"))
        if kind == "replay":
            expected.append((name, kind, private, "replay", "not_run"))
        expected.append((name, kind, private, "after", "not_run"))
        if not private and kind in ("red", "replay"):
            pending.append(name)
    observed = [(r["id"], r["kind"], r["holdout"], r["phase"], r["status"]) for r in rows]
    return pending if Counter(expected) == Counter(observed) else None


def run_diagnosis(client, state, history, budget, task, rows):
    """A later study can change the case budget without replacing the current run."""
    run = next((op for op in history if op["action"] == "run"), None)
    if (not run or not current(run, state) or run["status"] != state["status"]
            or run["status"] not in ("failed", "interrupted")):
        return None
    remaining = dict(case=budget["remaining"], run=budget["stages"]["run"]["remaining"],
                     target=retry_remaining(client, history, run))
    stage = state["stage"]
    result = dict(case_id=state["case_id"], plan_id=state["plan_id"], run_id=run["run_id"],
                  request_id=run["request_id"], stage=stage, status="incomplete",
                  remaining=remaining, decision="inspect_run")
    if stage == "before":
        result["decision"] = "inspect_baseline"
    elif stage == "checks":
        result["decision"] = "inspect_checks"
    elif (stage == "model" and run["reason"] == "timeout" and run["metrics_complete"]
          and run.get("candidate") is None and state["candidate_sha256"] is None):
        result["decision"] = "inspect_timeout"
        # A later attempt can follow a failed candidate whose checks already ran.
        if state["attempt"] == run["model_calls"] == 1 and run.get("attempt_count") in (None, 1):
            pending = pending_regressions(task, rows)
            if pending is not None:
                result["pending"] = pending
                if len(pending) > 1 and remaining["case"] and remaining["run"]:
                    result.update(decision="isolate_regression", focus=pending[0])
    return result


def recovery_action(diagnosis: dict, run: dict) -> str:
    action = diagnosis["decision"]
    if action == "isolate_regression":
        text = f"検査 {diagnosis['focus']} を単独で試せるなら、他の要件と検査を残す分割案を提示"
    else:
        text = {
            "inspect_timeout": "実行環境と計画の範囲を確認",
            "inspect_baseline": "変更前の検査で停止。再現条件と検査環境を確認",
            "inspect_checks": "checks で失敗・未実施の検査を確認",
            "inspect_run": "実行記録と停止箇所を照合",
        }[action]
    text += "\n実装未完了"
    if action in ("isolate_regression", "inspect_timeout"):
        text += "（候補作成が時間切れ）"
    elif run["reason"] == "timeout":
        text += "（時間切れ）"
    left = diagnosis["remaining"]
    if not left["case"] or not left["run"]:
        text += "。案件または実装の上限。追加実行を保留"
    elif not left["target"]:
        text += "。同じ計画は上限"
    if run["status"] == "interrupted" or run["reason"] in ("timeout", "stalled"):
        text += "\n復旧案の明示承認まで停止。再実行は Sol のみ"
    return text


def phase_counts(rows: list[dict]) -> dict[str, dict[str, int]]:
    """Count each row once. Independent checks are also a subset across phases."""
    phases: dict[str, Counter[str]] = {key: Counter() for key in PHASES}
    for row in rows:
        phases[row["phase"]][row["status"]] += 1
        if row["holdout"]:
            phases["holdout"][row["status"]] += 1
    return {k: dict(v) for k, v in phases.items() if v or k != "scope"}


def details(client, state):
    case, revision = state["case_id"], state["revision"]

    def read(action, *args):
        doc = client.call(action, case, *args)
        require(all(doc[k] == state[k] for k in BOUND) and doc["input_state"] == state["input_state"]
                and doc["plan_valid"] == state["plan_valid"] and doc["status"] == state["status"],
                "revision_conflict", 4)
        return doc["data"]

    view = read("show")
    latest: dict[str, dict] = {}
    expired = set(view["expired"])
    live = [i for i in view["items"] if not i.get("retired") and i["id"] not in expired]
    active = {i["id"] for i in live}
    history = client.history(case, revision)
    for op in history:
        if op["action"] not in latest and current(op, state, active):
            latest[op["action"]] = summarize_op(op, state, active)
    result = dict(latest=latest, artifact_available=False, review={"status": "not_run"},
                  budget=usage(client, history))
    recent = state["operation"]
    if recent and current(recent, state, active) and recent["status"] in STOPPED:
        result["budget"]["retry_remaining"] = retry_remaining(client, history, recent)
    if state["input_state"] != "current" or state["status"] in ("superseded", "artifact_invalid"):
        result["review"]["status"] = "superseded" if state["run_id"] else "unknown"
        return result
    records = [r for r in live if r["kind"] in KINDS]
    # Keep references to original text even when a display is abbreviated.
    records.sort(key=lambda r: list(KINDS).index(r["kind"]))
    result.update(conditions=[dict(id=r["id"], kind=r["kind"], origin=r["origin"], text=short(r["text"]))
                              for r in records[:12]], omitted=max(0, len(records) - 12), expired=len(expired))
    if state["plan_valid"]:
        plan = read("plan", "--revision", revision)
        result["check_count"] = len(plan["task"]["checks"])
        result["manual"] = [short(x) for x in plan["manual"][:4]]
    if state["plan_valid"] and state["run_id"] and state["status"] != "running":
        rows = read("checks", "--run", state["run_id"])["rows"]
        if state["status"] in ("failed", "interrupted"):
            result["run_diagnosis"] = run_diagnosis(client, state, history, result["budget"], plan["task"], rows)
        result["phases"] = phase_counts(rows)
        result["problems"] = [short(r["id"], 40) for r in rows
                              if not r["holdout"] and r["status"] == "failed"][:5]
    review = latest.get("review")
    if review:
        stored = view["review"]
        if (review["status"] in ("succeeded", "partial") and stored.get("operation_id") == review["id"]
                and stored.get("candidate") == state["candidate_sha256"] and stored["run_id"] == state["run_id"]):
            result["review"] = dict(status=review["status"], coverage=stored["coverage"],
                                    findings=len(stored["findings"]), unchecked=len(stored["unchecked"]),
                                    omitted=stored["omitted"])
        else:
            result["review"] = {"status": "unknown" if review["status"] == "succeeded" else review["status"]}
    if state["status"] == "checked" and state["verification"]["status"] == "passed":
        data = read("artifacts", "--run", state["run_id"])
        result["artifact_available"] = bool(data["patch"]["verified"] and data["run_id"] == state["run_id"]
                                            and data["plan_id"] == state["plan_id"])
        if result["artifact_available"]:
            result["patch_sha256"] = data["patch"]["sha256"]
            result["changed_count"] = len(data["changed"])
    read("status")
    return result


def case_blocker(view: dict, op: dict) -> str | None:
    """Resolve application and input state before considering any further work."""
    status = view["status"]
    project = view["project"]
    if project["status"] == "unknown":
        return "適用記録を確定できません。原本と検証状況を確認し、再適用を保留してください"
    if project.get("applied"):
        if project["status"] != "passed":
            return "適用済み。全体検証の結果と原本を確認し、未達の原因を調べてください"
        return "適用時の全体検証は合格。現在の差分と追加変更を確認して報告してください"
    if view["input_state"] == "needs_scope":
        return "共有してよい対象を選び、scope で指定してください"
    if status == "artifact_invalid":
        return "適用を保留し、パッチと保存記録の破損・不一致を確認してください"
    if view["input_state"] != "current" or status == "superseded":
        return "古い計画の利用を止め、入力と要件を見直して refresh または scope で再確認してください"
    if status == "running" or op.get("status") == "running":
        return "完了または重要な変化を待ち、同じ依頼の status を確認してください"
    details = view.get("details")
    if details and view.get("run_diagnosis"):
        return recovery_action(view["run_diagnosis"], details["latest"]["run"])
    if not details and stopped(status, op):
        return f"再実行せず resume {view['case_id']} （照会のみ）"
    if status in ("failed", "interrupted") and view["run_id"]:
        return "実装は未完了です。履歴と現行の計画・実行を照合できません。再実行を保留してください"
    return None


def operation_blocker(status: str, op: dict, details: dict) -> str | None:
    budget = details["budget"]
    if budget.get("retry_remaining") == 0:
        return "同じ対象の試行上限に達しました。反例と前提を親に戻し、方針を見直してください"
    if op.get("action") == "review" and op["status"] == "partial":
        return "レビュー範囲が不完全です。差分と除外箇所を確認し、分割を検討してください"
    needed = op["action"] if op.get("status") in STOPPED else None
    if not needed and status == "checked" and details["review"]["status"] != "succeeded":
        needed = "review"
    if not needed and status == "planned":
        needed = "run"
    if needed and (not budget["remaining"] or not budget["stages"][needed]["remaining"]):
        return STAGES[needed] + "の試行枠がありません。追加実行せず親へ戻してください"
    return None


def stopped(status: str, op: dict) -> bool:
    return (status in ("failed", "interrupted", "incomplete") or status.startswith("recheck_")
            or op.get("status") in STOPPED)


def next_action(view: dict) -> str:
    status, last, details = view["status"], view["operation"], view.get("details")
    op = last if last and last["current"] else {}
    blocker = case_blocker(view, op)
    if not blocker and details:
        blocker = operation_blocker(status, op, details)
    if blocker:
        return blocker
    if op.get("status") == "interrupted" or op.get("reason") in ("timeout", "stalled"):
        return "停止理由と進展を報告し、復旧案への明示承認を待ってください。再実行は Sol のみです"
    if stopped(status, op):
        return "失敗・中断・未確認箇所を照合し、再試行の根拠と残予算を確認してください"
    if status == "checked":
        if details is None:
            return f"resume {view['case_id']} でレビューと成果物を照合"
        review = details["review"]
        if review["status"] != "succeeded" or not details["artifact_available"]:
            return "独立レビューと成果物の確認が必要です。直近の履歴を確認してください"
        if (view["verification"]["manual_count"] or view["open_count"] or review["findings"]
                or review["unchecked"] or review["omitted"]):
            return "手動確認待ち。指摘・未確認点・未解決事項の採否を記録してください"
        return "実際の差分と全体検証を確認し、適用の承認対象を下見してください"
    if view["plan_valid"]:
        return "計画と検査内容を確認し、実行対象を下見して承認を照合してください"
    if status == "decided":
        return "draft で条件を確認し、編集と検査の範囲を決めてください"
    if last and last["action"] in ("study", "compare") and not last["current"]:
        if last["current"] is None:
            return ("現在の入力で調査・比較の要否を見直し、下見で残りの試行枠を確認してください"
                    if details else "resume で調査・比較の根拠が有効か照合してください")
        return "以前の調査・比較の根拠を確認できません。現在の範囲で再調査の要否を判断してください"
    return "根拠と反証を確認し、質問に答えるか次の調査・判断を選んでください"


def dashboard(client, path, case, resume):
    state = client.call("status", case)
    view = {k: state[k] for k in ("project_id", "case_id", "revision", "status", "stage", "plan_valid",
                                   "plan_id", "run_id", "input_state", "open_count", "attempt", "max_attempts")}
    if state["input_state"] != "current" or state["status"] in ("superseded", "artifact_invalid"):
        view["attempt"] = view["max_attempts"] = None
    view.update(goal=short(state["goal"]), operation=summarize_op(state["operation"], state),
                input_invalidations=state["input_invalidations"],
                approval_required=state["approval"]["required"],
                project=project_record(path, client.project, case, state["run_id"]),
                verification={k: v for k, v in state["verification"].items() if k != "project"})
    op = state["operation"]
    if op and op["action"] == "review":
        view["operation"].update({k: op.get(k) for k in ("findings", "unchecked_count", "omitted")})
    if resume:
        view["details"] = details(client, state)
        diagnosis = view["details"].pop("run_diagnosis", None)
        if diagnosis and view["project"]["status"] == "not_recorded":
            view["run_diagnosis"] = diagnosis
        op = view["operation"]
        if op and op["current"] is None and op["status"] in ("succeeded", "partial"):
            latest = view["details"]["latest"].get(op["action"])
            op["current"] = bool(latest and latest["id"] == op["id"])
    view["next"] = next_action(view)
    return view


def check_summary(v: dict, historical: bool = False) -> str:
    """The candidate total includes checks on the original. Only resume has per-phase rows."""
    status = v["status"]
    if status == "running":
        return "検査結果は操作終了後に再確認"
    if status in ("needs_scope", "input_changed", "superseded", "artifact_invalid"):
        return "検査  " + LABELS[status] + "のため再照合が必要"
    total = sum(v[k] for k in COUNTS)
    baseline = v["scope"] == "baseline"
    scope = "変更前検査" if baseline else f"検査（変更前を含む全{total}行）"
    keys = COUNTS if baseline else COUNTS[1:]
    counts = [f"{LABELS[k]} {v[k]}" for k in keys if v[k]]
    if status not in keys or not v[status]:
        counts.insert(0, LABELS[status])
    if v["manual_count"]:
        counts.append(f"手動 {v['manual_count']}")
    title = ("適用時の" if historical else "") + (scope if total else "検査")
    return "  ".join([title, *counts])


def case_summary(view: dict) -> str:
    op = view["operation"]
    parts = []
    if not op or not op["current"] or view["status"] != op["status"]:
        parts.append(LABELS[view["status"]])
    if op:
        prefix = {True: "", False: "過去の", None: "未照合の"}[op["current"]]
        reason = "（時間切れ）" if op["reason"] == "timeout" and not view.get("run_diagnosis") else ""
        parts.append(prefix + STAGES[op["action"]] + LABELS[op["status"]] + reason)
        if op["status"] == "running":
            parts.append(f"経過 {op['elapsed_ms']/1000:.1f} 秒")
    if view["open_count"]:
        parts.append(f"未解決{view['open_count']}")
    if view["approval_required"]:
        parts.append("承認要")
    return "｜".join(parts)


def budget_line(budget: dict, stage: str = "", target: int | None = None) -> str:
    line = f"案件残り {budget['remaining']} / {budget['limit']}"
    if stage in STAGES:
        line += f"  {STAGES[stage]}残り {budget['stages'][stage]['remaining']}"
    if target is not None:
        line += ("  同じ計画の残り " if stage == "run" else "  同じ対象の残り ") + str(target)
    if budget["incomplete"]:
        line += f"  途中記録 {budget['incomplete']} 件"
    return line


def evidence(view: dict, d: dict) -> list[str]:
    phases = d.get("phases", {})
    checks = [label + "  " + "  ".join(f"{LABELS[k]} {n}" for k, n in phases[key].items())
              for key, label in PHASES.items() if phases.get(key)]
    out = ["｜".join(checks) or check_summary(view["verification"])]
    if d.get("problems"):
        out.append("失敗した検査  " + "  ".join(d["problems"]))
    diagnosis = view.get("run_diagnosis")
    if diagnosis and diagnosis.get("pending"):
        out.append("未実施の回帰検査  " + "  ".join(diagnosis["pending"]))
    out.append(budget_line(d["budget"], "run", diagnosis["remaining"]["target"]) if diagnosis
               else budget_line(d["budget"]))
    out.extend(f"{KINDS[row['kind']]} #{row['id']} ({row['origin']})  {row['text']}"
               for row in d.get("conditions", []))
    if d.get("omitted"):
        out.append(f"ほか {d['omitted']} 件は show で確認")
    manual = d.get("manual", [])
    out.extend(f"手動確認  {item}" for item in manual)
    if manual and len(manual) < view["verification"]["manual_count"]:
        remaining = view["verification"]["manual_count"] - len(manual)
        out.append(f"手動確認の残り {remaining} 件は plan {view['case_id']} で確認")
    r = d["review"]
    if r["status"] != "not_run" or view["status"] == "checked":
        line = "レビュー  " + LABELS[r["status"]]
        if "findings" in r:
            line += f"  指摘 {r['findings']}  未確認 {r['unchecked']}  除外 {r['omitted']}"
        out.append(line)
    if d["artifact_available"]:
        out.append(f"差分  {d['changed_count']} ファイル  artifacts {view['case_id']} --run {view['run_id']}")
    return out


def render(view: dict) -> str:
    out = ["次の操作  " + view["next"],
           f"案件 {view['case_id']}（第{view['revision']}版）  {case_summary(view)}  {view['goal']}"]
    if "details" in view:
        out.extend(evidence(view, view["details"]))
    else:
        out.append(check_summary(view["verification"]))
    project = view["project"]
    out.append("原本の全体検証  " + LABELS[project["status"]] + ("（適用時の記録）" if project.get("historical") else ""))
    return "\n".join(out)


def compact(view: dict, as_json: bool) -> str | dict:
    """One case, using only the existing status read. Never infer request completion."""
    v, op = view["verification"], view["operation"]
    project = view["project"]
    if as_json:
        data = {k: view[k] for k in ("revision", "status", "input_state", "open_count", "approval_required", "next")}
        data.update(project=project["status"], verification=v["status"], scope=v["scope"],
                    failed=v["failed"], manual=v["manual_count"])
        if op:
            data["operation"] = {k: op[k] for k in ("action", "status", "current", "reason",
                                                   "findings", "unchecked_count", "omitted") if k in op}
        return data
    parts = [case_summary(view)]
    if stopped(view["status"], op if op and op["current"] else {}):
        parts[0] = view["next"] + "  " + parts[0]
    if v["status"] in (*COUNTS, "incomplete") and not (view["status"] == "checked" and v["status"] == "passed"):
        parts.append(("変更前検査" if v["scope"] == "baseline" else "検査") + LABELS[v["status"]])
    if op and op["action"] == "review" and op["current"]:
        for label, key in (("指摘", "findings"), ("未確認", "unchecked_count"), ("除外", "omitted")):
            if op[key] != 0:
                parts.append(label + (str(op[key]) if count(op[key]) else "不明"))
    elif view["status"] == "checked":
        parts.append("レビュー未照合")
    if v["manual_count"]:
        parts.append(f"手動{v['manual_count']}")
    if project["status"] != "not_recorded":
        parts.append(("適用時" if project.get("historical") else "全体検証") + LABELS[project["status"]])
    return "｜".join(parts)
