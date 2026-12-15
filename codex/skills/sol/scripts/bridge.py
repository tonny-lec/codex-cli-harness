"""Parent-only CLI. Use python3 -I bridge.py at the registration root."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import select
import signal
import shutil
import sys
import time

HERE = Path(__file__).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from protocol import (COMMANDS, EFFECTS, MODEL, Stop, Workspace, count, decode, digest, ident, is_hash,
                      regular, require, timing, worker)
from budget import admit, lease
from registration import location, policy_home
from startup import configured, local_report, setup
from monitor import Monitor, prepare_recovery, proposal, stopped_progress

READS = {"show", "history", "checks", "artifacts", "status", "draft"}
OPTIONS = {
    "list": "offset limit", "create": "goal read human-ref", "scope": "read", "refresh": "",
    "note": "kind text reason human-ref line path source", "confirm": "item source human-ref",
    "decide": "text reason human-ref", "reject": "text reason human-ref", "withdraw": "item reason human-ref",
    "show": "item history", "history": "offset limit", "checks": "run plan check", "artifacts": "run",
    "draft": "", "plan": "task", "status": "request-id run", "capabilities": "",
    "study": "question independent", "compare": "question", "review": "run", "run": "plan attempts", "verify": "run plan",
    "enable": "bin harness-root timeout jobs budget study-limit compare-limit run-limit verify-limit review-limit",
    "doctor": "bin sandbox harness-root read-only", "disable": "", "apply": "plan run approval",
    "dashboard": "json work compact summary step since", "resume": "json work", "reflect": "days",
    "track": "revision", "works": "offset limit",
}
NO_CASE = {"enable", "doctor", "disable", "list", "capabilities", "create", "reflect", "works"}
FLAGS = {"history", "detail", "json", "work", "compact", "summary", "sandbox", "read-only"}
HELP = """Sol 連携   親のハーネスまたは開発先の登録したルートで実行。登録先は SOL_BRIDGE_DIR、案件の保存先は SOL_STATE_DIR で指定
  doctor --read-only [--harness-root /path/to/outer]  書き込み・外部コマンドなしで登録と保存先の識別情報を照合
  doctor [--bin /path/to/sol] [--harness-root /path/to/outer] [--sandbox]  互換性・保存先・検査環境を確認
  enable [--bin /path/to/sol] [--harness-root /path/to/outer] [--timeout 秒] [--jobs 1|2] [--budget 12]
         [--study-limit 4] [--compare-limit 2] [--run-limit 4] [--verify-limit 4] [--review-limit 3]
  disable                        設定を解除。案件と記録は保持
  reflect [--days 30]            この場所の案件と導入先全体のフックを集計
  list | create --goal 目的 [--read ファイル ...]
  status 案件ID [--request-id 依頼ID] | show 案件ID [--item 番号]
  dashboard 案件ID [--compact] [--json] | resume 案件ID [--json]
  works [--offset 位置 --limit 件数] | track 作業ID --revision 版    工程の一覧・更新（標準入力 JSON、作成は版0）
  dashboard 作業ID --work [--summary | --step 工程ID | --since 基準] [--json]
  resume 作業ID --work [--json]    目的・制約・判断と次の工程
  study|compare 案件ID --revision 版 --request-id ID --question 質問
  study のみ --independent 参照ID で独立性を確認済みの調査を最大2件まで並行
  run|verify|review 案件ID --revision 版 --request-id ID --plan 計画ID または --run 実行ID
  実行の監視  --wait 初回秒数 [--max-wait 総秒数]    停止後の復旧  --recover context|split
  apply 案件ID --revision 版 --plan 計画ID --run 実行ID
承認対象は初回に終了3。同じ引数と --approval - で確認した承認 JSON を標準入力から渡します。
その他の操作と引数は sol case v1 に準拠。対象は現在地の .codex-harness-profile にある project_rel（目印がなければ現在地）。--read は開発先を基準に指定。進捗・再開以外は JSON 出力。"""


def parse(argv):
    require(argv and argv[0] in OPTIONS, "invalid_command", 2)
    action, *rest = argv
    case = None
    if action not in NO_CASE:
        require(rest and ident(rest[0]), "case_required", 2)
        case = rest.pop(0)
    allowed = set(OPTIONS[action].split())
    if action not in READS | NO_CASE | {"dashboard", "resume"}:
        allowed.add("revision")
    if action in EFFECTS:
        allowed.update(("request-id", "approval", "wait", "max-wait", "recover"))
        if action != "verify":
            allowed.update(("effort", "model-timeout"))
        if action in ("run", "verify"):
            allowed.add("check-timeout")
        if action in ("study", "compare", "review"):
            allowed.add("detail")
    opts = {}
    while rest:
        option, _, key = rest.pop(0).partition("--")
        require(not option and key in allowed and (key not in opts or key == "read"), "invalid_arguments", 2)
        if key in FLAGS:
            opts[key] = True
            continue
        require(rest and not rest[0].startswith("--"), "invalid_arguments", 2)
        value = rest.pop(0)
        if key == "read":
            opts.setdefault(key, []).append(value)
        else:
            opts[key] = value
    require("approval" not in opts or opts["approval"] == "-", "approval_stdin_only", 2)
    if action in EFFECTS | {"apply"}:
        require(opts.get("revision", "").isdigit() and int(opts["revision"]) > 0, "revision_required", 2)
        if action != "apply":
            require(ident(opts.get("request-id")), "request_required", 2)
    if action in ("study", "compare"):
        require(opts.get("question", "").strip() not in ("", "-"), "question_required", 2)
    if "independent" in opts:
        require(ident(opts["independent"]), "invalid_reference", 2)
    require("max-wait" not in opts or "wait" in opts, "invalid_wait", 2)
    for key in ("wait", "max-wait"):
        if key in opts:
            v = opts[key]
            require(v.isascii() and v.isdecimal() and len(v) <= 4 and 1 <= int(v) <= 3600, "invalid_wait", 2)
    if "recover" in opts:
        require(opts["recover"] in ("context", "split"), "invalid_recovery", 2)
    if action == "track":
        revision = opts.get("revision", "")
        require(revision.isascii() and revision.isdecimal() and len(revision) <= 16, "revision_required", 2)
    if action == "dashboard":
        modes = opts.keys() & {"compact", "summary", "step", "since"}
        require(len(modes) <= 1 and (not modes or ("work" in opts) == ("compact" not in modes))
                and all(ident(opts[k]) for k in ("step", "since") if k in opts), "invalid_arguments", 2)
    return action, case, opts


def arguments(opts):
    result = []
    for key, val in opts.items():
        if key in FLAGS:
            result.append("--" + key)
        elif key not in ("approval", "independent", "wait", "max-wait", "recover"):
            for item in val if isinstance(val, list) else [val]:
                result.append("--" + key + "=" + str(item))
    return result


def stdin_json(limit, *, line=False):
    require(not sys.stdin.isatty(), "stdin_required", 2)
    started = time.monotonic()
    deadline = started + 10
    raw = bytearray()
    while len(raw) <= limit:
        wait = max(0, deadline - time.monotonic())
        if not wait or not select.select([sys.stdin], [], [], wait)[0]:
            elapsed = round((time.monotonic() - started) * 1000)
            raise Stop("stdin_timeout", 124, diagnostic=timing(sys.argv[1], elapsed, 10, stage="stdin"))
        # In monitored mode leave every subsequent line on the parent's pipe.
        chunk = os.read(sys.stdin.fileno(), 1 if line else limit + 1 - len(raw))
        if not chunk or (line and chunk == b"\n"):
            break
        raw.extend(chunk)
    require(0 < len(raw) <= limit, "input_size", 2)
    return decode(raw)


def consent(client, target, *, resolution=False, independent=None, monitor=None, recovery=None, prior_refs=()):
    value = stdin_json(4096, line=bool(monitor))
    expected = {"actor", "reference", "digest"}
    if recovery:
        require(isinstance(value, dict) and value.get("actor") == "human" and recovery.get("digest")
                and value.pop("recovery", None) == recovery["digest"]
                and value.get("reference") not in prior_refs, "recovery_approval_required", 3)
    if monitor:
        require(isinstance(value, dict) and value.pop("monitor", None) == monitor["digest"], "approval_mismatch")
    if independent:
        require(isinstance(value, dict) and value.pop("independent", None) == independent, "approval_mismatch")
    if resolution:
        require(isinstance(value, dict) and ident(value.get("resolution")), "resolution_required", 3)
        expected.add("resolution")
    require(isinstance(value, dict) and set(value) == expected and value["actor"] == "human"
            and ident(value["reference"]), "approval_mismatch")
    require(value["digest"] == target["digest"], "approval_mismatch",
            4 if target["target"]["action"] == "apply" else 1)
    client.guard(fields=value)
    return value


def settings(action, opts, caps):
    values = {}
    if action != "verify":
        values["effort"] = opts.setdefault("effort", "medium")
        values["model_timeout"] = int(opts.setdefault("model-timeout", "180"))
    if action in ("run", "verify"):
        values["check_timeout"] = int(opts.setdefault("check-timeout", "30"))
    if action == "run":
        values["attempts"] = int(opts.setdefault("attempts", "1"))
        require(1 <= values["attempts"] <= min(2, caps["max_attempts"]), "attempt_limit", 2)
    require(all(1 <= v <= 3600 for k, v in values.items() if k.endswith("_timeout")), "invalid_timeout", 2)
    return values


def effect(client, path, action, case, opts):
    chosen = settings(action, opts, client.caps)
    maximum = int(opts.get("max-wait", client.timeout))
    window = int(opts.get("wait", maximum))
    if not window <= maximum <= client.timeout:
        raise Stop("invalid_wait", 2, maximum_seconds=client.timeout,
                   next="初回と総時間を登録上限内に収めるか、作業の分割を提案してください")
    args = arguments(opts)
    preview = client.call(action, case, *args, preview=True, request_id=opts["request-id"])
    approval = preview["approval"]
    if "wait" in opts:
        bounds = dict(window_seconds=window, maximum_seconds=maximum)
        preview["monitor"] = dict(bounds, digest=digest([approval["digest"], bounds]))
    independent = opts.get("independent")
    if preview["replayed"]:
        if "approval" in opts:
            prior_refs = ()
            if "recover" in opts:
                history = client.history(case, preview["revision"])
                index = next((i for i, op in enumerate(history) if op["id"] == preview["operation"]["id"]), None)
                require(index is not None, "incomplete_history")
                prior_refs = prepare_recovery(preview, history[index + 1:], action, opts)
            auth = consent(client, dict(target={"action": action}, digest=approval["digest"]),
                           independent=independent, monitor=preview.get("monitor"),
                           recovery=preview.get("recovery"), prior_refs=prior_refs)
            require(preview["operation"]["reference"] == auth["reference"], "approval_mismatch")
        preview.pop("recovery", None)
        preview.pop("monitor", None)
        return confirmed(preview, action, opts, chosen)
    require(preview["outcome"] == "incomplete" and preview["status"] == "awaiting_approval"
            and approval["required"] and is_hash(approval["digest"]), "missing_preview")
    target = approval["target"]
    require(digest(target) == approval["digest"] and type(target["schema_version"]) is int
            and target["schema_version"] == 1 and target["action"] == action
            and target["case_id"] == case and target["project_id"] == client.project
            and target["revision"] == int(opts["revision"]) == preview["revision"]
            and target["request_id"] == opts["request-id"] and target["settings"] == chosen
            and target["model"] == (None if action == "verify" else MODEL)
            and target["run_id"] == opts.get("run") and is_hash(target["input_sha256"])
            and target["source"] == preview["source"] and preview["input_state"] == "current"
            and (action == "verify" or is_hash(target["context_sha256"])), "target_mismatch")
    if action in ("study", "compare"):
        require(target["question_sha256"] == digest(opts["question"]) and target["plan_id"] is None,
                "question_mismatch")
    else:
        require(preview["plan_valid"] and is_hash(target["task_sha256"])
                and target["plan_id"] == preview["plan_id"] == opts.get("plan", preview["plan_id"])
                and target["input_sha256"] == preview["input_sha256"], "plan_mismatch")
        if opts.get("run"):
            require(is_hash(target["candidate"]) and target["candidate"] == preview["candidate_sha256"]
                    and opts["run"] == preview["run_id"], "candidate_mismatch")
    # Cases can also be created outside this bridge, and local policy may have changed.
    context = client.call("show", case)
    require(context["revision"] == target["revision"] and context["input_state"] == "current",
            "revision_conflict")
    scope = context if action in ("study", "compare") else client.call("plan", case)
    require(scope["revision"] == target["revision"] and scope["input_state"] == "current",
            "revision_conflict")
    if action not in ("study", "compare"):
        require(scope["plan_id"] == target["plan_id"] and digest(scope["data"]["task"]) == target["task_sha256"],
                "plan_mismatch")
    client.guard(scope["data"]["files"], opts, scope["data"].get("task"))
    if action != "verify":
        client.scan(scope["data"]["files"])
    if action == "review":
        from acceptance import screen_review
        screen_review(client, preview)
    if independent:
        require(action == "study" and client.limits["jobs"] == 2, "parallel_disabled", 2)
        preview["independent"] = independent
    history = client.history(case, target["revision"])
    preview["budget"] = admit(client, target, history)
    prior_refs = prepare_recovery(preview, history, action, opts)
    if "approval" not in opts:
        return preview
    require(shutil.which("codex", path=client.env["PATH"]), "codex_unavailable")
    if action in ("run", "review") or opts.get("run"):
        require(shutil.which("git", path=client.env["PATH"]), "git_unavailable")
    human = consent(client, approval, independent=independent, monitor=preview.get("monitor"),
                    recovery=preview.get("recovery"), prior_refs=prior_refs)
    files = scope["data"]["files"] if independent else None
    monitor = Monitor(client, target, window, maximum) if "wait" in opts else None
    with lease(path, action, client, case, files, independent):
        started = time.monotonic()
        try:
            result = client.call(action, case, *args, "--approval", "-", body=json.dumps(human).encode(),
                                 monitor=monitor, request_id=opts["request-id"])
        except KeyboardInterrupt as exc:
            now = time.monotonic()
            data = monitor.report(now) if monitor else timing(action, round((now - started) * 1000), maximum)
            # A signal alone does not establish who stopped the process or why.
            data["layer"] = "unknown"
            raise Stop("interrupted", 130, diagnostic=data,
                       recovery=proposal("interrupted", data["last_progress"] != "unknown")) from exc
        except Stop as exc:
            if exc.status in (124, 130):
                data = exc.output.get("diagnostic", {})
                if not monitor and data.get("layer") == "bridge" and data["action"] == action:
                    stopped_progress(client, target, data)
                exc.output.setdefault("recovery", proposal(str(exc), data.get("last_progress", "unknown") != "unknown"))
            raise
    return confirmed(result, action, opts, chosen, human, target)


def confirmed(result, action, opts, chosen, human=None, target=None):
    op = result["operation"]
    require(op["request_id"] == opts["request-id"] and op["action"] == action
            and op["revision"] == int(opts["revision"]) and op["status"] == "succeeded"
            and op["settings"] == chosen and op["origin"] == "parent" and op["reason"] is None
            and op["metrics_complete"] and not result["approval"]["required"]
            and (1 <= op["model_calls"] <= chosen["attempts"] if action == "run"
                 else op["model_calls"] == int(action != "verify"))
            and is_hash(op["input_sha256"]) and is_hash(op["approval_digest"]) and ident(op["reference"])
            and op["approval_digest"] == result["approval"]["digest"]
            and result["input_state"] == "current", "operation_mismatch")
    if human:
        require(op["approval_digest"] == human["digest"] and op["reference"] == human["reference"]
                and op["input_sha256"] == target["input_sha256"]
                and ("candidate" not in target or op["candidate"] == target["candidate"]), "approval_mismatch")
    if action in ("run", "review", "verify"):
        require(result["plan_valid"] and result["plan_id"] == opts.get("plan", op["plan_id"]) == op["plan_id"]
                and result["verification"]["status"] == "passed"
                and result["input_sha256"] == op["input_sha256"], "verification_mismatch")
        if action == "verify" and "plan" in opts:
            require(result["verification"]["scope"] == "baseline", "baseline_mismatch")
        else:
            require(result["verification"]["scope"] == "candidate" and result["status"] == "checked"
                    and result["run_id"] == op["run_id"] == opts.get("run", op["run_id"])
                    and is_hash(result["candidate_sha256"])
                    and result["candidate_sha256"] == op["candidate"],
                    "candidate_mismatch")
        if action == "review":
            data = result["data"]
            require(data["operation_id"] == op["id"] and data["run_id"] == op["run_id"]
                    and data["candidate"] == op["candidate"] and len(data["findings"]) == op["findings"]
                    and len(data["unchecked"]) == op["unchecked_count"], "review_mismatch")
    return result


def attach_run_diagnosis(client, path, case, opts, failure):
    """Enrich a failed run after releasing the lease. Never replace the original error or consent."""
    code = failure["error"]["code"]
    refused = code in ("retry_limit", "stage_budget", "case_budget", "recovery_unchanged")
    op = failure.get("operation") or {}
    stopped = (op.get("action") == "run" and op.get("request_id") == opts["request-id"]
               and op.get("status") in ("failed", "interrupted") and op.get("reason") == code)
    interrupted = (code in ("timeout", "interrupted", "loop_detected")
                   and failure.get("diagnostic", {}).get("action") == "run")
    if not (refused or stopped or interrupted):
        return
    failure.setdefault("next", "再実行せず同じ案件の resume と history を確認してください")
    try:
        from dashboard import dashboard
        view = dashboard(client.recovery_reader(), path, case, True)
        diagnosis = view.get("run_diagnosis")
        if not diagnosis or view["plan_id"] != opts.get("plan"):
            return
        if refused:
            if view["revision"] != int(opts["revision"]):
                return
        else:
            run = view["details"]["latest"]["run"]
            if (run["request_id"] != opts["request-id"] or run["revision"] != int(opts["revision"])
                    or (op and run["id"] != op["id"]) or failure.get("run_id", run["run_id"]) != run["run_id"]):
                return
        failure.update(run_diagnosis=diagnosis, next=view["next"])
    except (Stop, OSError, KeyError, ValueError, TypeError, IndexError, AttributeError, RecursionError):
        failure["run_diagnosis"] = {"decision": "unknown"}


def dispatch(argv, stack):
    require(not worker(), "recursive_call")
    action, case, opts = parse(argv)
    launch = Path.cwd().resolve()
    path = location(launch)
    if action == "disable":
        return setup(action, opts, launch, path, stack)
    workspace = Workspace.read(launch)
    root = workspace.root if workspace else launch
    if workspace:
        require(not worker(root), "recursive_call")
        require(not path.is_relative_to(root) and not policy_home().is_relative_to(root), "unsafe_home")
        require(opts.get("harness-root", str(launch)) == str(launch), "invalid_harness_root", 2)
    if action in ("doctor", "enable"):
        if opts.get("read-only"):
            require(opts.keys() <= {"read-only", "harness-root"}, "invalid_arguments", 2)
            result = local_report(root, path, opts, workspace)
        else:
            result = setup(action, opts, root, path, stack, workspace)
        if workspace:
            result.update(project_rel=workspace.project_rel, verify=workspace.verify)
        return result
    read_only = (action in READS | {"dashboard", "resume", "works", "list", "reflect", "capabilities"}
                 or (action == "plan" and "task" not in opts))
    client = configured(root, path, stack, read_only=read_only, workspace=workspace)
    if action == "reflect":
        from reflection import reflect
        days = opts.get("days", "30")
        require(days.isascii() and days.isdecimal() and 1 <= len(days) <= 5 and 1 <= int(days) <= 36500,
                "invalid_days", 2)
        return reflect(client, path, int(days))
    if action in ("track", "works") or opts.get("work"):
        from progress import list_work, track, view_work
        if action == "works":
            return list_work(client, path, opts)
        if action == "track":
            data = stdin_json(131072)
            with lease(path, action, client):
                return track(client, path, case, int(opts["revision"]), data)
        return view_work(client, path, case, opts, resume=action == "resume")
    if action in ("dashboard", "resume"):
        from dashboard import compact, dashboard, render
        view = dashboard(client, path, case, action == "resume")
        if opts.get("compact"):
            return compact(view, opts.get("json"))
        return view if opts.get("json") else render(view)
    if action == "apply":
        require(shutil.which("git", path=client.env["PATH"]), "git_unavailable")
        from acceptance import apply
        with lease(path, action, client):
            return apply(client, path, case, opts, consent)
    if action in EFFECTS:
        try:
            return effect(client, path, action, case, opts)
        except Stop as exc:
            if action == "run":
                attach_run_diagnosis(client, path, case, opts, exc.output)
            raise
    require(action in COMMANDS, "invalid_command", 2)
    body = b""
    if action not in READS and action != "capabilities":
        client.guard(opts.get("read", []) + ([opts["path"]] if "path" in opts else []), opts)
    if "task" in opts:
        name = opts["task"]
        if name != "-":
            client.guard([name])
        task = stdin_json(131072) if name == "-" else decode(regular(Path(name).absolute(), 131072))
        client.guard(task=task)
        opts["task"] = "-"
        body = json.dumps(task, ensure_ascii=False, separators=(",", ":")).encode()
    if action == "show" and "item" in opts:
        # Check current policy against the item's source before asking for the original line.
        overview = client.call("show", case, "--history")
        require(any(str(i["id"]) == opts["item"] for i in overview["data"]["items"]), "item_not_found")
    if read_only:
        doc = client.call(action, case, *arguments(opts), body=body)
    else:
        with lease(path, action, client):
            doc = client.call(action, case, *arguments(opts), body=body)
    if action == "status":
        if "run" in opts:
            require(doc["run_id"] == opts["run"], "run_mismatch")
        if "request-id" in opts:
            require(doc["operation"]["request_id"] == opts["request-id"], "request_conflict")
    return doc


def cancel(_signum, _frame):
    raise KeyboardInterrupt


def main():
    os.umask(0o077)
    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGHUP, cancel)
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(HELP)
        return 0
    try:
        with ExitStack() as stack:
            result = dispatch(sys.argv[1:], stack)
        if isinstance(result, str):
            print(result)
            return 0
        code = 3 if (result.get("error") or {}).get("code") == "approval_required" else 0
    except Stop as exc:
        result, code = exc.output, exc.status
    except KeyboardInterrupt:
        result, code = Stop("interrupted", 130).output, 130
    except (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError, RuntimeError):
        result, code = Stop("environment_or_protocol").output, 1
    hint = None
    if code and "next" not in result:
        hint = {
            "unsafe_home": "登録先のリンク・配置を確認し、Git 管理外の本人専用の SOL_BRIDGE_DIR を絶対パスで指定してください。案件の保存先は SOL_STATE_DIR です",
            "invalid_home": "HOME と CODEX_HOME はプロジェクト外の絶対パスを使用してください",
            "invalid_config": "登録ファイルの形式と導入した Sol の版を確認してください。元の登録は変更しません",
            "not_enabled": "登録したプロジェクトのルートと SOL_BRIDGE_DIR を doctor --read-only で確認してください",
            "unsafe_state": "案件の保存先は Git 管理外に置き、登録済みの SOL_STATE_DIR と照合してください",
            "wrong_project": "登録時の作業場所と現在のプロジェクトが一致しません。元の場所を確認してください",
            "unsafe_config": "登録先と登録ファイルの所有者、リンクの有無、本人だけが使える権限を確認してください",
            "environment": "入力の読み取り権限、接続と実行環境を確認してから状態を再照会してください",
            "storage_error": "案件保存先の接続、権限と使用中の案件を確認してから再照会してください",
            "state_changed": "登録した保存先の接続と SOL_STATE_DIR を確認してください。移行時は履歴を確認してから再登録します",
            "home_changed": "登録時の HOME と CODEX_HOME を確認してください",
            "scratch_changed": "登録時の SOL_TMPDIR と専用領域の接続を確認してください",
            "invalid_layout": "親の .codex-harness-profile と開発先の Git ルートを確認してください",
            "layout_changed": "登録時の配置と異なります。開発先と進行中の案件を照合し、意図した変更なら親で再登録してください",
            "invalid_harness_root": "外側の実体パス、プロファイルと開発対象の Git ルートを確認してください",
            "probe_unsupported": "この Sol は追加診断に未対応です。サンドボックスは未確認です",
            "locking_unavailable": "共有・同期先の排他機能を確認してください。競合する操作は保留します",
            "guard_changed": "登録時の CODEX_HARNESS_BIN と導入先を確認してください",
            "registration_read_only": "登録先の権限を確認してください。list と status は読み取りだけで使えます",
            "python_unavailable": "プロジェクト外の Python 3.10 以降を PATH に設定してください",
            "harness_unavailable": "実行可能な codex-harness を CODEX_HARNESS_BIN の絶対パスで指定してください",
            "git_unavailable": "Git の実行権限と登録時の PATH を確認してください",
            "codex_unavailable": "Codex CLI の実行権限と登録時の PATH を確認してください",
            "jobs_busy": "別の処理の状態を確認してください。実行要求は再送しません",
        }.get((result.get("error") or {}).get("code"))
        if hint:
            result["next"] = hint
    if code and sys.argv[1:2] in (["dashboard"], ["resume"]):
        # Only forward local guidance, never arbitrary text from a child response.
        result = dict(status="unknown", error=result["error"], next=hint or "照会に失敗しました。対象と終了理由を確認してください",
                      **({"diagnostic": result["diagnostic"]} if "diagnostic" in result else {}))
    elif code and len(sys.argv) > 1 and sys.argv[1] in ("note", "confirm", "decide", "reject", "withdraw"):
        # A failed write can leave a valid plan that predates the correction.
        warning = "変更の保存を確認できません。古い計画で進まず、同じ案件の show で条件を照合してください"
        result["next"] = warning + ("。" + result["next"] if result.get("next") else "")
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    return code


if __name__ == "__main__":
    sys.exit(main())
