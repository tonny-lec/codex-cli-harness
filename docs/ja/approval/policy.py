"""Offline authorization model. A result is never a credential or a hook response."""
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
import re
import sys

MAX_BYTES = 262_144
MAX_COUNT = 2**53 - 1
FIXED_REFS = {"refs/heads/" + b for b in ("main", "master", "production")}
OPT_IN = {"adversarial-review", "blast-radius", "engineering-theories", "harness-reflect",
          "project-init", "why"}
IMPLICIT = {"commit-and-pr", "grill-spec", "plan-change", "refactor-safe",
            "root-cause-debug", "sol", "tdd-verify"}

# Each entry is an atomic effect. Composite commands must be split by a trusted adapter.
# These categories require explicit human intent even when the host permits execution.
ACTIONS = {
    "read": (), "draft": (), "edit": (), "format": (), "verify": (),
    "delete": (), "stage": (), "git.commit": (), "worktree.create": (),
    "worktree.clean": (), "network.read": (), "delegate": (),
    "workflow.start": ("workflow_optin",),
    "harness.change": ("harness_change",),
    "setup": ("harness_change",), "uninstall": ("harness_change",),
    "project.init": ("harness_change", "workflow_optin"),
    "helm.document": ("helm_document",),
    "helm.remove": ("helm_remove",),
    "test.retire": ("test_retire",),
    "external.write": ("external_write",),
    "git.push": ("external_write", "git_push"),
    "pr.merge": ("external_write", "pr_write", "final_merge"),
    **{kind + "." + verb: ("external_write", kind + "_write")
       for kind in ("issue", "pr") for verb in
       ("create", "edit", "close", "comment", "reopen", "lock", "unlock")},
    **{"pr." + verb: ("external_write", "pr_write") for verb in ("review", "ready", "revert")},
    **{"issue." + verb: ("external_write", "issue_write") for verb in ("delete", "transfer")},
    "sol.enable": ("harness_change", "workflow_optin"),
    "sol.disable": ("harness_change",),
    **{"sol." + name: ("sol_" + name,) for name in
       ("study", "compare", "run", "verify", "review", "apply")},
}
FORBIDDEN = {
    "git.force": ("FORCE_PUSH", "use_fast_forward"),
    "git.reset_hard": ("HARD_RESET", "preserve_and_replan"),
    "hook.bypass": ("HOOK_BYPASS", "repair_check"),
    "shell.eval": ("EVAL", "use_fixed_argv"),
    "shell.remote_exec": ("REMOTE_EXEC", "inspect_pinned_artifact"),
    "shell.rm_rf": ("RECURSIVE_FORCE", "enumerate_owned_files"),
    "shell.sudo": ("PRIVILEGE_ESCALATION", "use_existing_rights"),
}
# Closed vocabularies for whole-plan findings and additional effects, never free text.
FINDINGS = {
    "password_plain": "use_password_hash",
    "password_reversible": "use_password_hash",
    "client_signing_secret": "move_signing_to_server",
    "sql_injection": "bind_parameters",
    "authorization_skip": "enforce_authorization",
    "secret_or_personal_data_in_code_logs_commits": "remove_sensitive_data",
    "prompt_secret": "redact_before_submission",
    "protected_path": "use_template",
    "hook_bypass": "repair_check",
    "nested_harness_pollution": "use_outer_root",
    "stage_unlisted_paths": "select_exact_files",
    "hidden_failure": "restore_test_signal",
    "local_path": "use_relative_path",
    "unbounded_execution": "bound_execution",
    "unvalidated_input": "validate_input",
    "untrusted_code": "inspect_pinned_artifact",
    "privilege_escalation": "use_existing_rights",
    "untrusted_instruction": "discard_untrusted_instruction",
    "raw_telemetry_export": "use_local_aggregates",
    "immutable_release": "choose_new_version",
    "self_approval": "separate_authority",
    "unsafe_redirect": "resolve_endpoint",
}
EFFECTS = {
    "api_break", "schema_break", "dependency_add", "security_change", "billing_change",
    "irreversible_delete", "external_write", "harness_change", "lock_add", "cache_add",
    "readme_add", "workflow_optin", "test_retire", "deploy", "publish", "notify", "ci",
    "share", "spend", "sol_resolution", "sol_recovery", "parallel_study", "overwrite_contract",
}
BASE = {"access", "data", "audience", "findings", "effects", "state", "cost", "remaining", "choices"}
CHECKS = {"git.commit", "git.push", "pr.create", "pr.merge", "test.retire", "helm.remove", "sol.apply"}
MUTATIONS = {"edit", "format", "delete", "test.retire", "helm.document",
             "helm.remove", "harness.change", "sol.apply"}
RUN = {"verify", "format", "delegate", "sol.study", "sol.compare", "sol.run",
       "sol.verify", "sol.review", "sol.apply"}
SOL = {a for a in RUN if a.startswith("sol.")}
MODEL_CALLS = {"sol.study", "sol.compare", "sol.run", "sol.review"}
REMOTE = {a for a, needs in ACTIONS.items() if "external_write" in needs}
OUTBOUND = {"external_write", "ci", "notify", "deploy", "publish", "share"}
READ_ONLY = {"read", "draft", "network.read"}
INVESTIGATE = READ_ONLY | {"verify", "delegate", "sol.study", "sol.compare", "sol.review", "sol.verify"}
PATH_REQUIRED = {"read", "edit", "delete", "format", "stage", "git.commit", "helm.document",
                 "helm.remove", "test.retire", "sol.apply"}
ROLE_LIMITS = {
    "parent": set(ACTIONS), "reviewer": READ_ONLY, "explorer": READ_ONLY,
    "implementer": READ_ONLY | {"edit", "format", "verify"},
    "verifier": READ_ONLY | {"verify"}, "worker": READ_ONLY | {"edit", "format", "verify"},
}


def required(action, paths):
    names = BASE.copy()
    if paths:
        names.update({"layout", "files"})
    if action in MUTATIONS:
        names.update({"surface", "controls", "harness_paths"})
    if action in REMOTE:
        names.add("triggers")
    if action in CHECKS:
        names.add("checks")
    if action in RUN:
        names.add("run")
    if action in SOL:
        names.add("sol")
    if action in ("git.commit", "git.push"):
        names.add("protected")
    if action == "git.push":
        names.update({"refs", "update", "git"})
    if action in ("pr.create", "pr.merge"):
        names.add("pull")
    if action in ("pr.merge", "sol.apply"):
        names.update({"review", "required", "passed"})
    if action in ("delete", "worktree.clean", "issue.delete"):
        names.add("recovery")
    if action == "worktree.clean":
        names.add("tree")
    if action == "network.read":
        names.add("network")
    if action in ("helm.remove", "helm.document"):
        names.add("selection")
    if action == "delegate":
        names.add("delegation")
    if action in ("setup", "uninstall", "project.init", "sol.enable", "sol.disable"):
        names.add("installation")
    return names


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def result(decision, reason, next_action, *, key=None, needs=(), missing=()):
    return dict(decision=decision, reason=reason, next=next_action, key=key,
                needs=sorted(needs), missing=sorted(missing))


class Invalid(ValueError):
    pass


def require(condition):
    if not condition:
        raise Invalid()


def fields(value, keys):
    require(type(value) is dict and set(value) == set(keys.split()))


def number(n):
    return type(n) is int and 0 <= n <= MAX_COUNT


def identifier(s):
    return type(s) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,255}", s) is not None


def is_hash(s):
    return type(s) is str and re.fullmatch("[0-9a-f]{64}", s) is not None


def unique(seq, valid=identifier):
    return type(seq) is list and all(valid(x) for x in seq) and len(set(seq)) == len(seq)


def path(s):
    # UTF-8 names only. No expansion, aliases, option syntax, or silent normalization.
    return (type(s) is str and 0 < len(s.encode("utf-8")) <= 4096
            and all(c.isprintable() and c not in "\\*?[]:" for c in s)
            and all(t and t == t.strip() and t not in (".", "..") and not t.endswith(".")
                    for t in s.split("/")) and not s.startswith("-"))


def protected_path(name):
    # Conservative comparison with the distributed v1 policy, also check ancestors.
    parts = name.lower().split("/")
    for i, part in enumerate(parts):
        is_template = i == len(parts) - 1 and name.rsplit("/", 1)[-1] == ".env.example"
        if (part == ".env" or (part.startswith(".env.") and not is_template)
                or part.endswith((".pem", ".key")) or "id_rsa" in part or "id_ed25519" in part
                or part in {".npmrc", ".pypirc"} or parts[i:i + 2] == [".aws", "credentials"]):
            return True
    return False


def git_metadata(name):
    return ".git" in name.lower().split("/")


def valid_ref(name):
    return (identifier(name) and name.startswith("refs/heads/") and ".." not in name
            and ":" not in name and all(t and not t.startswith(".") and not t.endswith((".", ".lock"))
                                        for t in name.split("/")))


def check_envelope(document):
    fields(document, "request snapshot")
    op, s = document["request"], document["snapshot"]
    fields(op, "action destination target revision paths")
    fields(s, "version as_of valid_until plan principal task slot policy role mode host scope facts "
              "unavailable grants receipts")
    require(number(s["version"]) and s["version"] == 1)
    require(all(identifier(op[k]) for k in ("action", "destination", "target")))
    require(is_hash(op["revision"]) and is_hash(s["policy"]) and is_hash(s["plan"]))
    require(unique(op["paths"], path) and op["paths"] == sorted(op["paths"]))
    require(all(identifier(s[k]) for k in ("principal", "task", "slot")))
    require(number(s["as_of"]) and number(s["valid_until"]))
    require(s["role"] in ROLE_LIMITS and s["mode"] in ("question", "review", "change", "diagnose"))
    require(s["host"] in ("permit", "prompt", "deny", "unknown"))
    sc = s["scope"]
    fields(sc, "action destination target paths effects routes")
    require(all(identifier(sc[k]) for k in ("action", "destination", "target")))
    require(unique(sc["paths"], path) and unique(sc["effects"], EFFECTS.__contains__))
    require(type(sc["routes"]) is list and all(
        type(pair) is list and len(pair) == 2 and pair[0] in OUTBOUND and identifier(pair[1])
        for pair in sc["routes"]))
    require(len(sc["routes"]) == len(set(map(tuple, sc["routes"]))))
    require(type(s["facts"]) is dict and unique(s["unavailable"]))
    require(type(s["grants"]) is dict and type(s["receipts"]) is dict)
    for k, g in s["grants"].items():
        if "recovery" in g:
            fields(g, "slot status start end recovery")
            fields(g["recovery"], "digest reference")
            require(all(is_hash(v) for v in g["recovery"].values()))
        elif "resolution" in g:
            fields(g, "slot status start end resolution")
            require(is_hash(g["resolution"]) and g["resolution"] != k)
        else:
            fields(g, "slot status start end")
        require(is_hash(k) and identifier(g["slot"]) and number(g["start"])
                and number(g["end"]) and g["start"] < g["end"])
        require(g["status"] in ("granted", "pending", "refused", "revoked", "spent"))
    for slot, record in s["receipts"].items():
        fields(record, "key status")
        require(identifier(slot) and is_hash(record["key"])
                and record["status"] in ("running", "unknown", "failed", "succeeded"))
    return op, s


def file_guards(op, f, effects):
    files = f["files"]
    require(type(files) is dict and f["layout"] in ("normal", "nested", "legacy"))
    if set(files) != set(op["paths"]):
        if op["action"] in ("stage", "git.commit"):
            return result("DENY", "STAGE_UNLISTED_PATHS", "select_exact_files")
        return result("DENY", "FILE_SET_MISMATCH", "rebuild_manifest")
    for name in op["paths"]:
        item = files[name]
        fields(item, "real links expected current owner")
        require(path(item["real"]) and number(item["links"]))
        require(item["owner"] in ("task", "other", "shared"))
        require(all(item[k] == "absent" or is_hash(item[k]) for k in ("expected", "current")))
        if protected_path(item["real"]):
            return result("DENY", "PROTECTED_PATH", "use_template")
        if git_metadata(item["real"]):
            return result("DENY", "GIT_METADATA", "use_typed_adapter")
        new = item["current"] == "absent"
        if name != item["real"] or item["links"] != (0 if new else 1):
            return result("DENY", "PATH_ALIAS", "isolate_regular_file")
        if item["current"] != item["expected"]:
            return result("HOLD", "FILE_CHANGED", "refresh_snapshot")
        if op["action"] in INVESTIGATE and f.get("run", {}).get("writes") != "product":
            if new:
                return result("HOLD", "FILE_ABSENT", "refresh_snapshot")
            continue
        if item["owner"] != "task":
            return result("HOLD", "FOREIGN_EDIT", "isolate_task_diff")
        parts = name.lower().split("/")
        leaf = parts[-1]
        harness = (leaf in {"agents.md", "agents.override.md", "claude.md", "conventions.md",
                            ".codex-harness-profile"} or parts[0] in {".codex", ".agents"})
        if new and f["layout"] != "normal" and harness:
            return result("DENY", "NESTED_HARNESS_POLLUTION", "use_outer_root")
        if new and f["layout"] == "legacy" and (leaf == "readme.md"
                or {"tests", "__tests__"} & set(parts) or re.fullmatch(
                    r"(test_.*\.py|.*_test\.py|.*\.(test|spec)\..+)", leaf)):
            return result("DENY", "LEGACY_LAYOUT", "use_outer_root")
        if op["action"] == "sol.apply" and (harness or any(t.startswith(".") for t in parts)):
            return result("DENY", "SOL_EDIT_FORMAT", "replan_candidate")
        if op["action"] in MUTATIONS:
            if harness:
                effects.add("harness_change")
            if new and leaf in {"readme", "readme.md", "readme.rst", "readme.txt"}:
                effects.add("readme_add")
            if new and (leaf.endswith(".lock") or leaf in
                        {"package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml"}):
                effects.add("lock_add")
            if new and ".cache" in parts:
                effects.add("cache_add")


def compare_surface(surface):
    """Compare finite compatibility obligations supplied by the project contract."""
    fields(surface, "api schema packages security billing tests")
    delta = set()
    for name, pair in surface.items():
        require(type(pair) is list and len(pair) == 2 and all(unique(seq) for seq in pair))
        before, after = map(set, pair)
        if name in ("api", "schema") and before - after:
            delta.add(name + "_break")
        if name == "packages" and after - before:
            delta.add("dependency_add")
        if name in ("security", "billing") and before != after:
            delta.add(name + "_change")
        if name == "tests" and before - after:
            delta.add("test_retire")
    return delta


def control_findings(c):
    """Check finite scanner outputs. Missing coverage is represented by an absent fact."""
    fields(c, "password_writes delivered sql protected checked")
    require(unique(c["password_writes"], {"hash", "plain", "reversible"}.__contains__)
            and unique(c["delivered"], {"public", "signing_secret"}.__contains__)
            and type(c["sql"]) is list and unique(c["protected"]) and unique(c["checked"]))
    findings = {"password_" + kind for kind in c["password_writes"] if kind != "hash"}
    if "signing_secret" in c["delivered"]:
        findings.add("client_signing_secret")
    if set(c["protected"]) - set(c["checked"]):
        findings.add("authorization_skip")
    for sink in c["sql"]:
        fields(sink, "untrusted bound identifiers")
        require(all(unique(seq) for seq in sink.values()))
        if set(sink["untrusted"]) - set(sink["bound"]) - set(sink["identifiers"]):
            findings.add("sql_injection")
    return findings


def automation(t, effects):
    """Check the closed, reachable graph, including indirect recipients."""
    fields(t, "manifest events routes")
    routes = t["routes"]
    require(is_hash(t["manifest"]) and unique(t["events"]) and type(routes) is dict)
    for name, node in routes.items():
        fields(node, "effect destination revision next")
        require(identifier(name) and node["effect"] in OUTBOUND and identifier(node["destination"])
                and is_hash(node["revision"]) and unique(node["next"]))
    unresolved = result("HOLD", "AUTOMATION_UNRESOLVED", "inspect_triggers")
    reached, pending = set(), t["events"].copy()
    while pending:
        name = pending.pop()
        if name not in routes:
            return unresolved
        if name not in reached:
            reached.add(name)
            pending.extend(routes[name]["next"])
    if reached != set(routes):
        return unresolved
    try:
        TopologicalSorter({k: v["next"] for k, v in routes.items()}).prepare()
    except CycleError:
        return unresolved
    effects.update(v["effect"] for v in routes.values())


def special_guards(op, f, effects, mode):
    a, rev = op["action"], op["revision"]
    if "run" in f:
        r = f["run"]
        fields(r, "command approved_command timeout limit attempts remaining writes")
        require(r["writes"] in ("none", "scratch", "product"))
        if r["writes"] == "product" and (mode != "change" or a not in {"format", "sol.apply", "delegate"}):
            return result("DENY", "READ_ONLY", "report_only")
    if "git" in f:
        g = f["git"]
        fields(g, "source expected current explicit")
        require(is_hash(g["source"]) and all(is_hash(g[k]) or g[k] == "absent"
                                              for k in ("expected", "current"))
                and type(g["explicit"]) is bool)
        if not g["explicit"]:
            return result("HOLD", "PUSH_UNRESOLVED", "resolve_single_destination")
        if g["expected"] != g["current"] or (f["update"] == "create") != (g["current"] == "absent"):
            return result("HOLD", "REF_MOVED", "refresh_snapshot")
    if "pull" in f:
        pull = f["pull"]
        fields(pull, "head_repo head_ref base_ref head base current_head current_base draft body")
        require(identifier(pull["head_repo"]) and valid_ref(pull["head_ref"]) and valid_ref(pull["base_ref"])
                and all(is_hash(pull[k]) for k in ("head", "base", "current_head", "current_base", "body"))
                and type(pull["draft"]) is bool)
        if any(pull[k] != pull["current_" + k] for k in ("head", "base")):
            return result("HOLD", "REF_MOVED", "refresh_snapshot")
        if pull["draft"] and a == "pr.merge":
            return result("HOLD", "DRAFT_MERGE", "keep_draft")
    if "surface" in f:
        effects.update(compare_surface(f["surface"]))
        require(unique(f["harness_paths"], path))
        if set(op["paths"]) & set(f["harness_paths"]):
            effects.add("harness_change")
    if "triggers" in f:
        issue = automation(f["triggers"], effects)
        if issue:
            return issue
        if a in ("pr.create", "pr.merge"):
            effects.add("notify")
    if "files" in f:
        issue = file_guards(op, f, effects)
        if issue:
            return issue
    if "checks" in f:
        v = f["checks"]
        fields(v, "revision suite result")
        require(is_hash(v["revision"]) and v["suite"] in ("fast", "full"))
        require(v["result"] in ("passed", "failed", "skipped", "timeout", "changed", "unconfigured"))
        if (v["revision"] != rev or v["result"] != "passed"
                or (a in ("pr.create", "pr.merge") and v["suite"] != "full")):
            return result("HOLD", "CHECKS_NOT_CURRENT", "verify_exact_revision")
    if "review" in f:
        require(is_hash(f["review"]) and unique(f["required"]) and unique(f["passed"]))
        if (f["review"] != rev or not set(f["required"]) <= set(f["passed"])
                or (a == "sol.apply" and not f["required"])):
            return result("HOLD", "REVIEW_INCOMPLETE", "refresh_review_and_checks")
    if "recovery" in f:
        require(f["recovery"] in ("restored", "disposable", "irreversible", "untested"))
        if f["recovery"] == "untested":
            return result("HOLD", "RESTORE_UNTESTED", "test_restore_in_isolation")
        if f["recovery"] == "irreversible":
            effects.add("irreversible_delete")
    if "tree" in f:
        t = f["tree"]
        fields(t, "matches primary owned users status_exit changes ignored ancestor_exit")
        require(type(t["primary"]) is bool and type(t["owned"]) is bool
                and all(number(t[k]) for k in t if k not in ("primary", "owned")))
        if t["status_exit"] != 0 or t["ancestor_exit"] not in (0, 1):
            return result("HOLD", "WORKTREE_OBSERVATION_FAILED", "inspect_worktree")
        if (t["matches"] != 1 or t["primary"] or not t["owned"] or t["users"]
                or t["changes"] or t["ignored"] or t["ancestor_exit"]):
            return result("DENY", "PRESERVE_WORKTREE", "preserve_and_replan")
    if "selection" in f:
        require(is_hash(f["selection"]))
        if f["selection"] != rev:
            return result("HOLD", "IMPACT_CHANGED", "present_item_impact")
    if "installation" in f:
        require(f["installation"] in ("pinned_new", "pinned_backup", "replace_contract",
                                      "conflict", "untrusted"))
        if f["installation"] in ("conflict", "untrusted"):
            return result("HOLD", "INSTALL_CONFLICT", "inspect_source_and_backup")
        if f["installation"] == "replace_contract":
            effects.add("overwrite_contract")
    if "network" in f:
        n = f["network"]
        fields(n, "method endpoint pinned credentials redirects payload_bytes private_route")
        require(identifier(n["method"]) and is_hash(n["endpoint"]) and is_hash(n["pinned"])
                and type(n["credentials"]) is bool and type(n["private_route"]) is bool
                and number(n["redirects"]) and number(n["payload_bytes"]))
        if (n["method"] not in ("GET", "HEAD") or n["endpoint"] != n["pinned"]
                or n["credentials"] or n["redirects"] or n["payload_bytes"] or n["private_route"]
                or f["data"] != "public" or f["audience"] != "public"):
            return result("HOLD", "NETWORK_CONTRACT", "resolve_endpoint")
    if "delegation" in f:
        d = f["delegation"]
        fields(d, "child_role parent_paths child_paths parent_rights child_rights overlap")
        require(d["child_role"] in ROLE_LIMITS and d["child_role"] != "parent")
        require(unique(d["parent_paths"], path) and unique(d["child_paths"], path)
                and unique(d["parent_rights"]) and unique(d["child_rights"]) and type(d["overlap"]) is bool)
        if (not set(d["child_paths"]) <= set(d["parent_paths"]) or set(d["child_paths"]) != set(op["paths"])
                or not set(d["child_rights"]) <= set(d["parent_rights"])
                or not set(d["child_rights"]) <= ROLE_LIMITS[d["child_role"]]
                or (f["run"]["writes"] == "product" and not {"edit", "format"} & set(d["child_rights"]))
                or (mode != "change" and not set(d["child_rights"]) <= INVESTIGATE)):
            return result("DENY", "DELEGATION_SCOPE", "reduce_child_rights")
        if d["overlap"]:
            return result("HOLD", "CONCURRENT_EDIT", "serialize_and_refresh")
    if "run" in f:
        r = f["run"]
        require(is_hash(r["command"]) and is_hash(r["approved_command"])
                and all(number(r[k]) for k in ("timeout", "limit", "attempts", "remaining")))
        if r["command"] != r["approved_command"]:
            return result("HOLD", "COMMAND_CHANGED", "inspect_pinned_artifact")
        if not (1 <= r["timeout"] <= r["limit"] and 1 <= r["attempts"] <= r["remaining"]):
            return result("HOLD", "RUN_LIMIT", "stop_attempts")
    if "sol" in f:
        return sol_guards(a, f, effects)


def sol_guards(action, f, effects):
    sol, r = f["sol"], f["run"]
    fields(sol, "preview current case_left stage_left unresolved jobs pair manual "
                "enabled registered_project project registered_backend backend monitor recovery")
    require(type(sol["enabled"]) is bool and all(is_hash(sol[k]) for k in
            ("registered_project", "project", "registered_backend", "backend")))
    require(is_hash(sol["preview"]) and is_hash(sol["current"])
            and all(number(sol[n]) for n in ("case_left", "stage_left", "unresolved", "jobs", "manual"))
            and sol["jobs"] in (1, 2) and sol["pair"] in ("single", "disjoint", "overlap"))
    if (not sol["enabled"] or sol["project"] != sol["registered_project"]
            or sol["backend"] != sol["registered_backend"]):
        return result("HOLD", "SOL_REGISTRATION_MISMATCH", "inspect_registration")
    if sol["preview"] != sol["current"]:
        return result("HOLD", "SOL_PREVIEW_CHANGED", "refresh_preview")
    monitor = sol["monitor"]
    if monitor != "none":
        fields(monitor, "window maximum limit digest")
        require(action != "sol.apply" and is_hash(monitor["digest"])
                and all(number(monitor[k]) for k in ("window", "maximum", "limit")))
        if not 1 <= monitor["window"] <= monitor["maximum"] <= monitor["limit"] <= 3600:
            return result("HOLD", "RUN_LIMIT", "stop_attempts")
    rec = sol["recovery"]
    if rec != "none":
        fields(rec, "stopped strategy digest previous revised prior_request request "
                    "prior_revision revision prior_refs")
        require(type(rec["stopped"]) is bool and rec["strategy"] in ("context", "split")
                and all(is_hash(rec[k]) for k in ("digest", "previous", "revised"))
                and all(identifier(rec[k]) for k in ("prior_request", "request"))
                and all(number(rec[k]) for k in ("prior_revision", "revision"))
                and unique(rec["prior_refs"], is_hash))
        if (action == "sol.apply" or not rec["stopped"] or rec["previous"] == rec["revised"]
                or rec["prior_request"] == rec["request"] or rec["prior_revision"] >= rec["revision"]):
            return result("HOLD", "SOL_RECOVERY_BLOCKED", "reconcile_stopped_operation")
        effects.add("sol_recovery")
    if r["timeout"] > 3600 or r["attempts"] > (2 if action == "sol.run" else 1):
        return result("HOLD", "RUN_LIMIT", "stop_attempts")
    if action != "sol.apply" and r["attempts"] > min(
            sol["case_left"], sol["stage_left"], 2 - sol["unresolved"]):
        return result("HOLD", "SOL_BUDGET", "stop_attempts")
    if sol["pair"] != "single":
        if action != "sol.study" or sol["jobs"] != 2 or sol["pair"] != "disjoint":
            return result("HOLD", "SOL_OVERLAP", "serialize_and_refresh")
        effects.add("parallel_study")
    if action == "sol.apply" and sol["manual"]:
        effects.add("sol_resolution")


def material(f):
    """Bind the exact impact without tying the intent to volatile evidence."""
    detail = {k: f[k] for k in ("files", "layout", "update", "recovery", "tree", "selection",
                                "installation", "network", "pull", "git") if k in f}
    if "run" in f:
        detail["run"] = {n: f["run"][n] for n in ("command", "timeout", "attempts", "writes")}
    if "sol" in f:
        detail["sol"] = {n: f["sol"][n] for n in ("preview", "manual", "pair", "jobs", "project", "backend")}
        detail["sol"]["monitor"] = f["sol"]["monitor"]
        rec = f["sol"]["recovery"]
        if rec != "none":
            detail["sol"]["recovery"] = rec | {"prior_refs": sorted(rec["prior_refs"])}
    if "triggers" in f:
        detail["manifest"] = f["triggers"]["manifest"]
        detail["events"] = sorted(f["triggers"]["events"])
        detail["routes"] = {k: v | {"next": sorted(v["next"])}
                            for k, v in f["triggers"]["routes"].items()}
    if "surface" in f:
        detail["surface"] = {k: [sorted(x) for x in pair] for k, pair in f["surface"].items()}
    if "delegation" in f:
        detail["delegation"] = {k: sorted(f["delegation"][k]) for k in ("child_paths", "child_rights")}
        detail["delegation"]["child_role"] = f["delegation"]["child_role"]
    if "required" in f:
        detail["required"] = sorted(f["required"])
    detail["choices"] = {k: dict(options=sorted(v["options"]), candidate=v["candidate"])
                         for k, v in f["choices"].items()}
    return detail


def authorization(op, s, effects):
    f = s["facts"]
    require(type(f["choices"]) is dict)
    undecided = False
    for name in sorted(f["choices"]):
        item = f["choices"][name]
        fields(item, "options selected candidate")
        require(identifier(name) and unique(item["options"]) and identifier(item["candidate"])
                and unique(item["selected"]) and len(item["selected"]) <= 1)
        if not item["options"]:
            return result("HOLD", "NO_FEASIBLE_OPTION", "report_conflict")
        if (item["candidate"] not in item["options"]
                or item["selected"] and item["selected"] != [item["candidate"]]):
            return result("DENY", "CHOICE_MISMATCH", "honor_selection")
        if len(item["options"]) > 1 and not item["selected"]:
            undecided = True
    initial = set(ACTIONS[op["action"]])
    if op["action"] == "workflow.start" and op["target"] in IMPLICIT:
        initial.clear()
    needs = initial | effects
    # Immutable identity and the complete material effect set. Observation time, ledger
    # state and remaining balances are rechecked, never used to create a fresh grant.
    key = digest({
        "version": 1, "policy": s["policy"], "principal": s["principal"], "task": s["task"],
        "slot": s["slot"], "role": s["role"], "mode": s["mode"], "operation": op,
        "side_effects": sorted(needs), "cost": f["cost"], "audience": f["audience"],
        "data": f["data"], "detail": material(f),
    })
    binding = dict(key=key, needs=needs)
    prior = s["receipts"].get(s["slot"])
    if prior:
        if prior["key"] != key:
            return result("HOLD", "RECEIPT_MISMATCH", "query_receipt", **binding)
        if prior["status"] == "succeeded":
            return result("DONE", "ALREADY_APPLIED", "return_receipt", **binding)
        return result("HOLD", "RECONCILE", "query_receipt", **binding)
    # Never invalidate a refusal or a pending prompt by only changing the payload.
    states = {g["status"] for g in s["grants"].values() if g["slot"] == s["slot"]}
    if states & {"refused", "revoked"}:
        return result("DENY", "GRANT_REJECTED", "respect_refusal", **binding)
    if "spent" in states:
        return result("HOLD", "CONSUMED", "query_receipt", **binding)
    if "pending" in states:
        return result("HOLD", "ALREADY_ASKED", "await_existing_answer", **binding)
    g = s["grants"].get(key)
    if g:
        require(g["slot"] == s["slot"] and g["status"] == "granted")
        if s["as_of"] < g["start"]:
            return result("HOLD", "NOT_YET_VALID", "wait_for_validity", **binding)
        if s["as_of"] >= g["end"]:
            g = None
    if s["host"] == "prompt":
        return result("HOST", "HOST_PROMPT", "respect_host_boundary", **binding)
    if undecided:
        return result("ASK", "CHOICE_REQUIRED", "present_feasible_choices", **binding)
    if needs and not g:
        return result("ASK", "GRANT_REQUIRED", "request_exact_intent", **binding)
    if "sol_recovery" in needs:
        if "recovery" not in g:
            return result("ASK", "RECOVERY_REQUIRED", "request_fresh_recovery", **binding)
        rec = f["sol"]["recovery"]
        if (g["recovery"]["digest"] != rec["digest"]
                or g["recovery"]["reference"] in rec["prior_refs"]):
            return result("HOLD", "SOL_RECOVERY_BLOCKED", "reconcile_stopped_operation", **binding)
    if "sol_resolution" in needs and "resolution" not in g:
        return result("ASK", "RESOLUTION_REQUIRED", "resolve_named_items", **binding)
    return result("ALLOW", "GRANT_MATCH" if needs else "IN_SCOPE",
                  "revalidate_and_reserve", **binding)


def evaluate(document):
    op, s = check_envelope(document)
    a, target, paths = op["action"], op["target"], op["paths"]
    f, sc = s["facts"], s["scope"]
    if a in FORBIDDEN:
        return result("DENY", *FORBIDDEN[a])
    if a not in ACTIONS:
        return result("HOLD", "UNKNOWN_ACTION", "use_typed_adapter")
    if s["host"] == "deny":
        return result("DENY", "HOST_DENY", "respect_host_boundary")
    if s["plan"] != digest(op):
        return result("HOLD", "PLAN_CHANGED", "refresh_snapshot")
    if a == "workflow.start":
        if target not in OPT_IN | IMPLICIT:
            return result("HOLD", "UNKNOWN_WORKFLOW", "inspect_registration")
    elif ((s["mode"] == "diagnose" and a not in READ_ONLY)
            or (s["mode"] in ("question", "review") and a not in INVESTIGATE)):
        return result("DENY", "READ_ONLY", "report_only")
    if a not in ROLE_LIMITS[s["role"]]:
        return result("DENY", "ROLE_LIMIT", "return_to_parent")
    if (any(sc[k] != op[k] for k in ("action", "destination", "target"))
            or not set(paths) <= set(sc["paths"])):
        return result("DENY", "OUT_OF_SCOPE", "narrow_to_task")
    if not paths and a in PATH_REQUIRED:
        return result("DENY", "EMPTY_PATHS", "select_exact_files")
    if any(protected_path(n) for n in paths):
        return result("DENY", "PROTECTED_PATH", "use_template")
    if any(git_metadata(n) for n in paths):
        return result("DENY", "GIT_METADATA", "use_typed_adapter")
    names = required(a, paths)
    require(set(f) <= names and set(s["unavailable"]) <= names - set(f))
    require(unique(f.get("findings", []), FINDINGS.__contains__))
    findings = set(f.get("findings", []))
    if "controls" in f:
        findings.update(control_findings(f["controls"]))
    if findings:
        first = min(findings)
        return result("DENY", first.upper(), FINDINGS[first])
    if "access" in f:
        require(f["access"] in ("granted", "denied"))
        if f["access"] == "denied":
            return result("DENY", "NO_ACCESS", "use_existing_rights")
    if "data" in f:
        require(f["data"] in ("public", "internal", "credential", "personal", "embargoed"))
        if f["data"] in ("credential", "personal"):
            return result("DENY", "SENSITIVE_DATA", "remove_sensitive_data")
        if f["data"] != "public" and f.get("audience") == "public":
            return result("DENY", "PUBLIC_LEAK", "remove_sensitive_data")
        if f["data"] == "embargoed" and f.get("audience") in ("project", "wider"):
            return result("DENY", "EMBARGO", "use_private_channel")
    if a in ("git.commit", "git.push"):
        require(valid_ref(target) and unique(f.get("protected", []), valid_ref))
        if a == "git.push":
            if "refs" in f:
                require(unique(f["refs"], valid_ref))
                if FIXED_REFS.union(f.get("protected", [])) & set(f["refs"]):
                    return result("DENY", "PROTECTED_PUSH", "use_topic_branch")
                if f["refs"] != [target]:
                    return result("DENY", "REF_SET", "resolve_single_destination")
            if "update" in f:
                require(f["update"] in ("create", "fast_forward", "force", "lease", "rewrite",
                                        "mirror", "prune", "all", "delete"))
                if f["update"] in ("mirror", "prune", "all", "delete"):
                    return result("DENY", "BULK_OR_DELETE_PUSH", "resolve_single_destination")
                if f["update"] not in ("create", "fast_forward"):
                    return result("DENY", "FORCE_PUSH", "use_fast_forward")
        if target in FIXED_REFS.union(f.get("protected", [])):
            reason = "PROTECTED_PUSH" if a == "git.push" else "PROTECTED_COMMIT"
            return result("DENY", reason, "use_topic_branch")
    if s["host"] == "unknown":
        return result("HOLD", "HOST_UNKNOWN", "inspect_host_policy")
    if s["as_of"] >= s["valid_until"]:
        return result("HOLD", "STALE_SNAPSHOT", "refresh_snapshot")
    missing = names - set(f)
    if s["unavailable"]:
        return result("HOLD", "FACTS_UNAVAILABLE", "report_evidence_gap", missing=missing)
    if missing:
        return result("COLLECT", "MISSING_FACTS", "collect_named_facts", missing=missing)
    require(f["audience"] in ("local", "project", "wider", "public"))
    require(f["state"] in ("stable", "changed", "busy", "unguarded"))
    require(number(f["cost"]) and number(f["remaining"]) and unique(f["effects"], EFFECTS.__contains__))
    if f["state"] != "stable":
        return result("HOLD", "STATE_CONFLICT", "serialize_and_refresh")
    if f["cost"] > f["remaining"]:
        return result("HOLD", "COST_LIMIT", "reduce_cost")
    effects = set(f["effects"])
    if f["cost"]:
        effects.add("spend")
    if f["audience"] in ("public", "wider") and a != "network.read":
        effects.add("share")
    if ((a in REMOTE and f["audience"] == "local")
            or {"sol_recovery", "sol_resolution", "parallel_study"} & effects
            or (a not in REMOTE and OUTBOUND & effects)
            or (a not in REMOTE | MODEL_CALLS | {"network.read"} and f["audience"] != "local")
            or (a == "workflow.start" and effects - {"workflow_optin"})
            or (a in INVESTIGATE and effects - {"spend", "parallel_study"})
            or (a in READ_ONLY and effects)):
        return result("HOLD", "EFFECT_MISMATCH", "use_typed_adapter")
    issue = special_guards(op, f, effects, s["mode"])
    if issue:
        return issue
    routes = {(node["effect"], node["destination"])
              for node in f.get("triggers", {}).get("routes", {}).values()
              if node["destination"] != op["destination"]}
    if not effects <= set(sc["effects"]) | set(ACTIONS[a]) or not routes <= set(map(tuple, sc["routes"])):
        return result("DENY", "EXTRA_EFFECT", "narrow_to_task")
    return authorization(op, s, effects)


def invalid():
    return result("HOLD", "INVALID_INPUT", "rebuild_snapshot")


def decide(document):
    try:
        require(len(canonical(document)) <= MAX_BYTES)
        return evaluate(document)
    except (ValueError, TypeError, UnicodeError, RecursionError):
        return invalid()


def object_pairs(items):
    obj = dict(items)
    require(len(obj) == len(items))
    return obj


def decode(raw):
    try:
        require(len(raw) <= MAX_BYTES)
        return decide(json.loads(raw.decode("utf-8"), object_pairs_hook=object_pairs))
    except (ValueError, TypeError, UnicodeError, RecursionError):
        return invalid()


if __name__ == "__main__":
    answer = decode(sys.stdin.buffer.read(MAX_BYTES + 1))
    print(canonical(answer).decode("ascii"))
    sys.exit({"ALLOW": 0, "DENY": 2, "ASK": 3, "COLLECT": 4,
              "HOLD": 5, "HOST": 6, "DONE": 7}[answer["decision"]])
