"""Parent-only CLI. Use python3 -I bridge.py in the selected project root."""
import json
import os
from pathlib import Path
import select
import shutil
import signal
import sys
import time

HERE = Path(__file__).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from protocol import (Client, COMMANDS, EFFECTS, MODEL, Stop, count, decode, digest, ident, is_hash, regular,
                      require, sha, timing, worker)
from budget import admit, lease, limits
from monitor import Monitor, prepare_recovery, proposal, stopped_progress

READS = {"show", "history", "checks", "artifacts", "status", "draft"}
OPTIONS = {
    "list": "offset limit", "create": "goal read human-ref", "scope": "read", "refresh": "",
    "note": "kind text reason human-ref line path source", "confirm": "item source human-ref",
    "decide": "text reason human-ref", "reject": "text reason human-ref", "withdraw": "item reason human-ref",
    "show": "item history", "history": "offset limit", "checks": "run plan check", "artifacts": "run",
    "draft": "", "plan": "task", "status": "request-id run", "capabilities": "",
    "study": "question independent", "compare": "question", "review": "run", "run": "plan attempts", "verify": "run plan",
    "enable": "bin timeout jobs budget study-limit compare-limit run-limit verify-limit review-limit",
    "doctor": "bin", "disable": "", "apply": "plan run approval",
    "dashboard": "json work compact summary step since", "resume": "json work", "reflect": "days",
    "track": "revision", "works": "offset limit",
}
NO_CASE = {"enable", "doctor", "disable", "list", "capabilities", "create", "reflect", "works"}
FLAGS = {"history", "detail", "json", "work", "compact", "summary"}
HELP = """Sol 連携   選択したプロジェクトのルートで実行
  doctor [--bin /path/to/sol]    互換性と対象を確認
  enable [--bin /path/to/sol] [--timeout 秒] [--jobs 1|2] [--budget 12]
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
その他の操作と引数は sol case v1 に準拠。対象は起動ディレクトリ。進捗・再開以外は JSON 出力。"""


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


def location(root):
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
    require(home.is_absolute(), "invalid_home")
    if (HERE.parents[4] / ".codex-plugin/plugin.json").is_file():
        home /= "harness-plugin"
    directory = home / "sol-bridge"
    require(not directory.is_symlink() and not directory.resolve().is_relative_to(root), "unsafe_home")
    st = root.stat()
    return directory.resolve() / f"{st.st_dev}-{st.st_ino}.json"


def setup(action, opts, root, path):
    enabled = path.exists()
    require(not path.is_symlink(), "unsafe_config")
    if action == "disable":
        if enabled:
            require(path.is_file(), "unsafe_config")
            with lease(path, action):
                path.unlink()
        return {"enabled": False}
    if action == "doctor" and enabled and "bin" in opts:
        candidate = Path(opts["bin"])
        require(candidate.is_absolute(), "sol_unavailable")
        enabled = str(candidate.resolve()) == decode(regular(path, 8192))["binary"]
    if action == "doctor" and enabled:
        client = configured(root, path)
    else:
        binary = opts.get("bin") or shutil.which("sol")
        require(binary and Path(binary).is_absolute(), "sol_unavailable")
        state = Path(os.getenv("SOL_STATE_DIR") or
                     Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "sol-dev-harness")
        timeout = int(opts.get("timeout", "900"))
        require(state.is_absolute() and 1 <= timeout <= 3600, "invalid_config", 2)
        client = Client(Path(binary).resolve(), root, state.resolve(), timeout=timeout)
        client.limits = limits({k.removesuffix("-limit"): int(v) for k, v in opts.items()
                                if k not in ("bin", "timeout")})
    identity = client.call("list", None, "--limit", "1")["project_id"]
    config = dict(version=1, binary=str(client.binary), state=str(client.state), project_id=identity,
                  timeout=client.timeout, limits=client.limits)
    if action == "enable":
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if enabled:
            previous = decode(regular(path, 8192))
            previous.setdefault("limits", limits({}))
            require(config == previous, "already_configured")
        else:
            with path.open("x", encoding="utf-8") as f:
                json.dump(config, f)
        enabled = True
    return {"enabled": enabled, "project_id": identity, "schema_version": 1,
            "capabilities": client.caps, "timeout": client.timeout, "limits": client.limits}


def configured(root, path, *, read_only=False):
    require(path.is_file() and not path.is_symlink(), "not_enabled")
    raw = regular(path, 8192)
    config = decode(raw)
    require(config["version"] == 1 and is_hash(config["project_id"]) and count(config["timeout"])
            and 1 <= config["timeout"] <= 3600, "invalid_config")
    client = Client(config["binary"], root, Path(config["state"]), config["project_id"], config["timeout"],
                    read_only=read_only)
    client.registration = sha(raw)
    client.limits = limits(config.get("limits", {}))
    return client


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


def dispatch(argv):
    require(not worker(), "recursive_call")
    action, case, opts = parse(argv)
    root = Path.cwd().resolve()
    path = location(root)
    if action in ("doctor", "enable", "disable"):
        return setup(action, opts, root, path)
    read_only = (action in READS | {"dashboard", "resume", "works", "list", "reflect", "capabilities"}
                 or (action == "plan" and "task" not in opts))
    client = configured(root, path, read_only=read_only)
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
        result = dispatch(sys.argv[1:])
        if isinstance(result, str):
            print(result)
            return 0
        code = 3 if (result.get("error") or {}).get("code") == "approval_required" else 0
    except Stop as exc:
        result, code = exc.output, exc.status
    except KeyboardInterrupt:
        result, code = Stop("interrupted", 130).output, 130
    except (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError, RecursionError):
        result, code = Stop("environment_or_protocol").output, 1
    if code and sys.argv[1:2] in (["dashboard"], ["resume"]):
        result = dict(status="unknown", error=result["error"], next="照会に失敗しました。対象と終了理由を確認してください",
                      **({"diagnostic": result["diagnostic"]} if "diagnostic" in result else {}))
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    return code


if __name__ == "__main__":
    sys.exit(main())
