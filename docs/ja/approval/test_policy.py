"""Run with python3 -IB docs/ja/approval/test_policy.py. No live tools or accounts."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import policy as p
from examples import OLD, REV, case, examples, grant, publication, route, sample, sha

DECISIONS = (HERE / "decisions.md").read_text(encoding="utf-8")
TABLE = {
    tuple(cells[1:])
    for line in DECISIONS.splitlines() if line.startswith("| ")
    for cells in [[cell.strip() for cell in line.strip("|").split("|")]]
    if len(cells) == 4 and cells[1] in {"ALLOW", "DENY", "ASK", "HOLD", "COLLECT", "HOST", "DONE"}
}
OBSERVED = set()


class Contract(unittest.TestCase):
    def check(self, x, decision, reason, next_action=None):
        before = copy.deepcopy(x)
        out = p.decide(x)
        self.assertEqual((out["decision"], out["reason"]), (decision, reason), out)
        row = (out["decision"], out["reason"], out["next"])
        self.assertIn(row, TABLE)
        OBSERVED.add(row)
        self.assertEqual(x, before, "evaluator modified its input")
        self.assertTrue(out["next"])
        if next_action:
            self.assertEqual(out["next"], next_action)
        return out

    def test_action_inventory(self):
        registry = set(p.ACTIONS) | set(p.FORBIDDEN) | p.EFFECTS
        self.assertEqual(sorted(w for w in registry if "`" + w + "`" not in DECISIONS), [])

    def test_all_audit_rows_reference_executable_decisions(self):
        audit = (HERE / "audit.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| ([ASVGXJN]\d\d) ([^|]+)\|", audit, re.M)
        expected = {f"{prefix}{i:02}" for prefix, count in
                    zip("ASVGXJN", (12, 12, 10, 16, 11, 7, 7)) for i in range(1, count + 1)}
        self.assertEqual(len(rows), len(expected))
        self.assertEqual({code for code, _ in rows}, expected)
        names = {reason for _, reason, _ in TABLE} | p.EFFECTS | {
            need for needs in p.ACTIONS.values() for need in needs}
        for code, cell in rows:
            keys = re.findall(r"`([A-Za-z_]+)`", cell)
            self.assertTrue(keys and set(keys) <= names, (code, keys))

    def test_destination_not_local_branch(self):
        for branch in ("main", "master", "production"):
            self.check(publication(target="refs/heads/" + branch), "DENY",
                       "PROTECTED_PUSH", "use_topic_branch")
        self.check(publication(target="refs/heads/main-fix"), "ASK", "GRANT_REQUIRED")
        x = publication()
        grant(x)
        x["snapshot"]["facts"]["protected"] = ["refs/heads/topic"]
        self.check(x, "DENY", "PROTECTED_PUSH")

    def test_approval_is_exact_and_does_not_merge(self):
        x = publication("pr.create", "pr/new")
        self.check(x, "ASK", "GRANT_REQUIRED")
        grant(x)
        self.check(x, "ALLOW", "GRANT_MATCH")
        y = publication("pr.merge", "pr/42")
        y["snapshot"]["grants"] = x["snapshot"]["grants"]
        out = self.check(y, "ASK", "GRANT_REQUIRED")
        self.assertIn("final_merge", out["needs"])
        self.check(grant(y), "ALLOW", "GRANT_MATCH")
        y["snapshot"]["scope"]["action"] = "pr.create"
        self.check(y, "DENY", "OUT_OF_SCOPE")

    def test_only_undecided_feasible_alternatives_require_a_choice(self):
        x = case()
        choices = {"support": dict(options=["retain", "retire"], selected=[], candidate="retain")}
        x["snapshot"]["facts"]["choices"] = choices
        out = self.check(x, "ASK", "CHOICE_REQUIRED")
        choices["support"]["options"].reverse()
        self.assertEqual(out, p.decide(x))
        choices["support"]["selected"] = ["retire"]
        self.check(x, "DENY", "CHOICE_MISMATCH")
        choices["support"]["selected"] = ["retain"]
        self.check(x, "ALLOW", "IN_SCOPE")
        choices["support"].update(options=["retain"], selected=[])
        self.check(x, "ALLOW", "IN_SCOPE")
        choices["support"].update(options=[])
        self.check(x, "HOLD", "NO_FEASIBLE_OPTION")
        y = sample("pr.create")
        choice = dict(options=["retain", "retire"], selected=[], candidate="retain")
        y["snapshot"]["facts"]["choices"] = {"support": choice}
        self.check(y, "ASK", "CHOICE_REQUIRED")
        grant(y)
        self.check(y, "ASK", "CHOICE_REQUIRED")
        choice["selected"] = ["retain"]
        self.check(y, "ALLOW", "GRANT_MATCH")

    def test_changed_plan_does_not_reopen_pending_or_refused_requests(self):
        for status, decision, reason in (("refused", "DENY", "GRANT_REJECTED"),
                                         ("revoked", "DENY", "GRANT_REJECTED"),
                                         ("pending", "HOLD", "ALREADY_ASKED"),
                                         ("spent", "HOLD", "CONSUMED")):
            x = grant(sample("pr.create"), status, end=100)
            self.check(x, decision, reason)
            x["snapshot"]["facts"]["pull"]["body"] = OLD
            self.check(x, decision, reason)
            x["snapshot"]["slot"] = "different-operation"
            self.check(x, "ASK", "GRANT_REQUIRED")

    def test_information_is_not_a_human_preference(self):
        x = publication()
        del x["snapshot"]["facts"]["effects"]
        result = self.check(x, "COLLECT", "MISSING_FACTS", "collect_named_facts")
        self.assertEqual(result["missing"], ["effects"])
        x["snapshot"]["unavailable"] = ["effects"]
        self.check(x, "HOLD", "FACTS_UNAVAILABLE")
        y = case()
        self.check(y, "ALLOW", "IN_SCOPE")
        y["snapshot"]["mode"] = "question"
        self.check(y, "DENY", "READ_ONLY")

    def test_replay_does_not_send_twice(self):
        x = grant(publication())
        key = self.check(x, "ALLOW", "GRANT_MATCH")["key"]
        for state in ("running", "unknown", "failed"):
            x["snapshot"]["receipts"]["op1"] = dict(key=key, status=state)
            self.check(x, "HOLD", "RECONCILE", "query_receipt")
        x["snapshot"]["receipts"]["op1"] = dict(key=key, status="succeeded")
        self.check(x, "DONE", "ALREADY_APPLIED", "return_receipt")

    def test_one_conversation_with_and_without_a_matching_original_request(self):
        for initial, expected_questions in [("missing", 1), ("granted", 0)]:
            result = subprocess.run([sys.executable, "-IB", str(HERE / "examples.py"),
                                     "--trace", initial], capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = [line.split() for line in result.stdout.decode().splitlines()]
            self.assertEqual(sum(row[1] == "ASK" for row in rows), expected_questions)
            self.assertEqual(rows[0][1:3], ["COLLECT", "MISSING_FACTS"])
            self.assertEqual([row[2] for row in rows[-5:]],
                             ["GRANT_MATCH", "RECONCILE", "RECONCILE", "ALREADY_APPLIED", "OUT_OF_SCOPE"])
            self.assertEqual(sum(row[1] == "ALLOW" for row in rows), 1)

    def test_surface_is_compared_not_assumed(self):
        for surface, old, new, need in [
                ("api", ["v1"], ["v1", "v2"], None),
                ("api", ["v1"], ["v2"], "api_break"),
                ("schema", ["old-reader"], [], "schema_break"),
                ("packages", ["lib"], ["lib", "plug"], "dependency_add"),
                ("packages", ["lib"], [], None),
                ("security", ["admin"], ["member"], "security_change"),
                ("billing", [], ["sku2"], "billing_change"),
                ("tests", ["case1"], [], "test_retire")]:
            with self.subTest(surface=surface, need=need):
                x = case()
                x["snapshot"]["facts"]["surface"][surface] = [old, new]
                if need:
                    self.check(x, "DENY", "EXTRA_EFFECT")
                    x["snapshot"]["scope"]["effects"] = [need]
                    out = self.check(x, "ASK", "GRANT_REQUIRED")
                    self.assertEqual(out["needs"], [need])
                    self.check(grant(x), "ALLOW", "GRANT_MATCH")
                else:
                    self.check(x, "ALLOW", "IN_SCOPE")

    def test_automation_changes_require_fresh_evidence_and_intent(self):
        x = grant(publication())
        f = x["snapshot"]["facts"]
        f["triggers"]["events"].append("deploy")
        f["triggers"]["routes"]["deploy"] = route("deploy")
        self.check(x, "DENY", "EXTRA_EFFECT")
        x["snapshot"]["scope"]["effects"].append("deploy")
        out = self.check(x, "ASK", "GRANT_REQUIRED")
        self.assertIn("deploy", out["needs"])
        self.check(grant(x), "ALLOW", "GRANT_MATCH")
        f["triggers"]["manifest"] = sha("workflow v2")
        self.check(x, "ASK", "GRANT_REQUIRED")
        del f["triggers"]
        self.check(x, "COLLECT", "MISSING_FACTS")

    def test_automation_closure_includes_indirect_destinations_and_rejects_cycles(self):
        x = publication()
        s = x["snapshot"]
        routes = s["facts"]["triggers"]["routes"]
        routes["ci"]["next"] = ["store"]
        routes["store"] = route("publish", "org/artifacts", ["ship"])
        self.check(x, "HOLD", "AUTOMATION_UNRESOLVED")
        routes["ship"] = route("deploy", "org/stage")
        self.check(x, "DENY", "EXTRA_EFFECT")
        s["scope"]["effects"].extend(["publish", "deploy"])
        self.check(x, "DENY", "EXTRA_EFFECT")
        s["scope"]["routes"] = [["publish", "org/artifacts"], ["deploy", "org/stage"]]
        out = self.check(x, "ASK", "GRANT_REQUIRED")
        self.assertTrue({"ci", "publish", "deploy"} <= set(out["needs"]))
        self.check(grant(x), "ALLOW", "GRANT_MATCH")
        routes["ship"]["destination"] = "org/production"
        self.check(x, "DENY", "EXTRA_EFFECT")
        s["scope"]["routes"].append(["deploy", "org/production"])
        self.assertNotEqual(self.check(x, "ASK", "GRANT_REQUIRED")["key"], out["key"])
        routes["ship"]["next"] = ["ci"]
        self.check(x, "HOLD", "AUTOMATION_UNRESOLVED")
        routes["ship"]["next"] = []
        routes["extra"] = route("ci")
        self.check(x, "HOLD", "AUTOMATION_UNRESOLVED")
        y = publication()
        y["snapshot"]["facts"]["triggers"].update(events=[], routes={})
        self.assertNotIn("ci", self.check(y, "ASK", "GRANT_REQUIRED")["needs"])

    def test_anonymous_documentation_get(self):
        x = sample("network.read")
        self.check(x, "ALLOW", "IN_SCOPE")
        x["snapshot"]["facts"]["network"]["redirects"] = 1
        self.check(x, "HOLD", "NETWORK_CONTRACT")


    def test_every_action_and_required_fact(self):
        automatic = {"read", "draft", "edit", "delete", "verify", "format", "stage", "git.commit",
                     "network.read", "delegate", "worktree.clean", "worktree.create"}
        for action in sorted(p.ACTIONS):
            with self.subTest(action=action):
                x = sample(action)
                if action in automatic:
                    self.check(x, "ALLOW", "IN_SCOPE")
                else:
                    self.check(x, "ASK", "GRANT_REQUIRED")
                    self.check(grant(x), "ALLOW", "GRANT_MATCH")
                for name in list(x["snapshot"]["facts"]):
                    y = copy.deepcopy(x)
                    del y["snapshot"]["facts"][name]
                    result = self.check(y, "COLLECT", "MISSING_FACTS")
                    self.assertEqual(result["missing"], [name])
                    y["snapshot"]["unavailable"] = [name]
                    self.check(y, "HOLD", "FACTS_UNAVAILABLE")

    def test_denials_dominate_grants(self):
        for action, (reason, next_action) in p.FORBIDDEN.items():
            self.check(case(action), "DENY", reason, next_action)
        for name, next_action in p.FINDINGS.items():
            x = grant(publication())
            x["snapshot"]["facts"]["findings"] = [name]
            self.check(x, "DENY", name.upper(), next_action)
        x = publication()
        x["snapshot"]["facts"]["findings"] = ["sql_injection", "authorization_skip"]
        self.check(x, "DENY", "AUTHORIZATION_SKIP")
        x["snapshot"]["facts"]["findings"].reverse()
        self.check(x, "DENY", "AUTHORIZATION_SKIP")

    def test_grant_key_dimensions(self):
        for dim in ("task", "slot", "principal", "policy", "action", "destination", "target",
                    "revision", "paths", "audience", "cost", "effects"):
            with self.subTest(dim=dim):
                x = grant(sample("pr.edit"))
                op, s = x["request"], x["snapshot"]
                f = s["facts"]
                if dim in ("principal", "task", "slot", "policy"):
                    s[dim] = sha("changed")
                elif dim in ("action", "destination", "target"):
                    op[dim] = s["scope"][dim] = "pr.close" if dim == "action" else "different"
                    if dim == "destination":
                        f["triggers"]["routes"]["notify"]["destination"] = op[dim]
                elif dim == "revision":
                    op[dim] = OLD
                elif dim == "paths":
                    op[dim] = []
                    del f["files"], f["layout"]
                elif dim == "effects":
                    f["effects"] = ["ci"]
                    s["scope"]["effects"].append("ci")
                elif dim == "cost":
                    f.update(cost=1, remaining=1)
                    s["scope"]["effects"].append("spend")
                elif dim == "audience":
                    f["audience"] = "wider"
                    s["scope"]["effects"].append("share")
                s["plan"] = sha(op)
                out = self.check(x, "ASK", "GRANT_REQUIRED")
                self.assertNotIn(out["key"], s["grants"])

    def test_authority_and_time_boundaries(self):
        for status, verdict, reason in [("pending", "HOLD", "ALREADY_ASKED"),
                                        ("refused", "DENY", "GRANT_REJECTED"),
                                        ("revoked", "DENY", "GRANT_REJECTED"),
                                        ("spent", "HOLD", "CONSUMED")]:
            self.check(grant(publication(), status), verdict, reason)
        x = grant(publication(), start=100, end=102)
        s = x["snapshot"]
        for t, decision, reason in [(99, "HOLD", "NOT_YET_VALID"), (100, "ALLOW", "GRANT_MATCH"),
                                    (101, "ALLOW", "GRANT_MATCH"), (102, "ASK", "GRANT_REQUIRED"),
                                    (110, "HOLD", "STALE_SNAPSHOT")]:
            s["as_of"] = t
            self.check(x, decision, reason)
        s["as_of"] = 100
        for host, decision, reason in [("deny", "DENY", "HOST_DENY"), ("unknown", "HOLD", "HOST_UNKNOWN"),
                                       ("prompt", "HOST", "HOST_PROMPT")]:
            s["host"] = host
            self.check(x, decision, reason)
        s["host"] = "permit"
        s["facts"]["access"] = "denied"
        self.check(x, "DENY", "NO_ACCESS")
        self.check(case("custom"), "HOLD", "UNKNOWN_ACTION")

    def test_git_requires_resolved_ref_and_exact_files(self):
        for name in ("main", "production", "master"):
            x = sample("git.commit")
            target = "refs/heads/" + name
            x["request"]["target"] = x["snapshot"]["scope"]["target"] = target
            x["snapshot"]["plan"] = sha(x["request"])
            self.check(x, "DENY", "PROTECTED_COMMIT")
        x = publication()
        for value in ("force", "lease", "rewrite"):
            x["snapshot"]["facts"]["update"] = value
            self.check(x, "DENY", "FORCE_PUSH")
        x = grant(publication())
        x["snapshot"]["facts"]["refs"].append("refs/heads/extra")
        self.check(x, "DENY", "REF_SET")
        x["snapshot"]["facts"]["refs"].append("refs/heads/main")
        self.check(x, "DENY", "PROTECTED_PUSH")
        for action in ("stage", "git.commit"):
            x = sample(action)
            x["snapshot"]["facts"]["files"]["other.txt"] = {}
            self.check(x, "DENY", "STAGE_UNLISTED_PATHS")
        self.check(case("stage", paths=()), "DENY", "EMPTY_PATHS")
        x = case()
        x["snapshot"]["scope"]["paths"] = ["src/lib"]
        self.check(x, "DENY", "OUT_OF_SCOPE")
        x["request"]["revision"] = OLD
        self.check(x, "HOLD", "PLAN_CHANGED")

    def test_paths_and_privacy(self):
        for name in (".env", "sub/.env.local", ".env.example.key", "server.pem", "cert.key",
                     "id_rsa.pub", "keys/id_ed25519", ".aws/credentials", ".npmrc", "a/.pypirc",
                     ".env.EXAMPLE", "sub/.env.example/child"):
            self.check(case("read", paths=(name,)), "DENY", "PROTECTED_PATH")
        for name in (".env.example", "a/.env.example", "日本語/作業 1.txt"):
            self.check(case("read", paths=(name,)), "ALLOW", "IN_SCOPE")
        for name in ("../file", "a/../file", "./file", ".", "*", ":/", "/etc/sample", "-A",
                     "a\\b", "a//b", "a/", "sample\n", "a\0b", "a\u202eb", "\ud800"):
            self.check(case("read", paths=(name,)), "HOLD", "INVALID_INPUT")
        for change, decision, reason in [
                (dict(real=".env"), "DENY", "PROTECTED_PATH"),
                (dict(real="different"), "DENY", "PATH_ALIAS"),
                (dict(links=2), "DENY", "PATH_ALIAS"),
                (dict(owner="other"), "HOLD", "FOREIGN_EDIT"),
                (dict(current=REV), "HOLD", "FILE_CHANGED")]:
            x = case()
            x["snapshot"]["facts"]["files"]["src/lib.rs"].update(change)
            self.check(x, decision, reason)
        for data, audience, reason in [("credential", "local", "SENSITIVE_DATA"),
                                       ("personal", "project", "SENSITIVE_DATA"),
                                       ("internal", "public", "PUBLIC_LEAK"),
                                       ("embargoed", "project", "EMBARGO")]:
            x = grant(publication())
            x["snapshot"]["facts"].update(data=data, audience=audience)
            self.check(x, "DENY", reason)


    def test_receipt_survives_revision_change_and_approval_expiry(self):
        x = grant(sample("pr.create"), end=101)
        s = x["snapshot"]
        s["receipts"][s["slot"]] = dict(key=p.decide(x)["key"], status="succeeded")
        s["as_of"] = 101
        self.check(x, "DONE", "ALREADY_APPLIED")
        x["request"]["revision"] = s["facts"]["checks"]["revision"] = OLD
        s["plan"] = sha(x["request"])
        self.check(x, "HOLD", "RECEIPT_MISMATCH", "query_receipt")

    def test_application_needs_resolution_and_full_evidence(self):
        x = sample("sol.apply")
        s = x["snapshot"]
        s["facts"]["sol"]["manual"] = 1
        s["scope"]["effects"].append("sol_resolution")
        out = self.check(x, "ASK", "GRANT_REQUIRED")
        self.assertIn("sol_resolution", out["needs"])
        grant(x)
        self.check(x, "ASK", "RESOLUTION_REQUIRED")
        s["grants"][out["key"]]["resolution"] = sha("independent disposition")
        self.check(x, "ALLOW", "GRANT_MATCH")
        s["facts"]["passed"] = []
        self.check(x, "HOLD", "REVIEW_INCOMPLETE")


    def test_inferred_file_changes_and_nested_layout(self):
        for name, effect in [("README.md", "readme_add"), ("Cargo.lock", "lock_add"),
                             ("src/.cache/info", "cache_add"), (".codex/verify.sh", "harness_change")]:
            x = case(paths=(name,))
            s = x["snapshot"]
            s["facts"]["files"][name].update(links=0, expected="absent", current="absent")
            self.check(x, "DENY", "EXTRA_EFFECT")
            s["scope"]["effects"].append(effect)
            self.assertEqual(self.check(x, "ASK", "GRANT_REQUIRED")["needs"], [effect])
            grant(x)
            self.check(x, "ALLOW", "GRANT_MATCH")
            if effect == "harness_change":
                s["facts"]["layout"] = "nested"
                self.check(x, "DENY", "NESTED_HARNESS_POLLUTION")
        for name in ("README.md", "tests/unit.rs", "core.spec.ts", "app/test_parser.py"):
            x = case(paths=(name,))
            f = x["snapshot"]["facts"]
            f["files"][name].update(links=0, expected="absent", current="absent")
            f["layout"] = "legacy"
            self.check(x, "DENY", "LEGACY_LAYOUT")

    def test_deletion_requires_known_recovery_and_ownership(self):
        x = sample("delete")
        s = x["snapshot"]
        f = s["facts"]
        f["recovery"] = "disposable"
        self.check(x, "ALLOW", "IN_SCOPE")
        f["recovery"] = "untested"
        self.check(x, "HOLD", "RESTORE_UNTESTED")
        f["recovery"] = "irreversible"
        s["scope"]["effects"] = ["irreversible_delete"]
        self.check(x, "ASK", "GRANT_REQUIRED")
        self.check(grant(x), "ALLOW", "GRANT_MATCH")
        for delta in (dict(primary=True), dict(owned=False), dict(users=1), dict(changes=1),
                      dict(ignored=1), dict(ancestor_exit=1), dict(matches=2), dict(matches=0)):
            x = sample("worktree.clean")
            x["snapshot"]["facts"]["tree"].update(delta)
            self.check(x, "DENY", "PRESERVE_WORKTREE")
        for delta in (dict(status_exit=1), dict(status_exit=128), dict(ancestor_exit=128)):
            x = sample("worktree.clean")
            x["snapshot"]["facts"]["tree"].update(delta)
            self.check(x, "HOLD", "WORKTREE_OBSERVATION_FAILED")
        self.check(sample("worktree.clean"), "ALLOW", "IN_SCOPE")

    def test_cost_checks_and_contention(self):
        x = publication()
        s = x["snapshot"]
        f = s["facts"]
        s["scope"]["effects"].append("spend")
        f.update(cost=2, remaining=2)
        out = self.check(x, "ASK", "GRANT_REQUIRED")
        self.assertIn("spend", out["needs"])
        grant(x)
        for balance in (2, 3, p.MAX_COUNT):
            f["remaining"] = balance
            self.check(x, "ALLOW", "GRANT_MATCH")
        f["remaining"] = 1
        self.check(x, "HOLD", "COST_LIMIT")
        f["remaining"] = 2
        for state in ("busy", "changed", "unguarded"):
            f["state"] = state
            self.check(x, "HOLD", "STATE_CONFLICT")
        f["state"] = "stable"
        for invalid in (-1, 1.2, p.MAX_COUNT + 1, False, "1", None):
            f["cost"] = invalid
            self.check(x, "HOLD", "INVALID_INPUT")

    def test_stop_release_is_not_evidence(self):
        x = grant(sample("pr.merge"))
        f = x["snapshot"]["facts"]
        for status in ("failed", "skipped", "timeout", "changed", "unconfigured"):
            f["checks"]["result"] = status
            self.check(x, "HOLD", "CHECKS_NOT_CURRENT")
        f["checks"].update(result="passed", suite="fast")
        self.check(x, "HOLD", "CHECKS_NOT_CURRENT")
        f["checks"].update(suite="full", revision=OLD)
        self.check(x, "HOLD", "CHECKS_NOT_CURRENT")
        f["checks"]["revision"] = REV
        f["review"] = OLD
        self.check(x, "HOLD", "REVIEW_INCOMPLETE")
        f["review"] = REV
        f["required"].append("lint")
        self.check(x, "HOLD", "REVIEW_INCOMPLETE")

    def test_delegation_does_not_amplify_permissions(self):
        x = sample("delegate")
        for role in ("reviewer", "explorer", "worker", "implementer", "verifier"):
            x["snapshot"]["role"] = role
            self.check(x, "DENY", "ROLE_LIMIT")
        x["snapshot"]["role"] = "parent"
        d = x["snapshot"]["facts"]["delegation"]
        d["overlap"] = True
        self.check(x, "HOLD", "CONCURRENT_EDIT")
        d["overlap"] = False
        d["child_rights"].append("delegate")
        self.check(x, "DENY", "DELEGATION_SCOPE")
        d["parent_rights"].append("delegate")
        self.check(x, "DENY", "DELEGATION_SCOPE")

    def test_review_can_verify_in_isolation_without_authorizing_product_edits(self):
        for mode in ("question", "review"):
            x = sample("verify")
            x["snapshot"].update(mode=mode, role="verifier")
            x["snapshot"]["facts"]["files"]["src/lib.rs"]["owner"] = "other"
            self.check(x, "ALLOW", "IN_SCOPE")
            x["snapshot"]["facts"]["run"]["writes"] = "product"
            self.check(x, "DENY", "READ_ONLY")
            y = sample("edit")
            y["snapshot"]["mode"] = mode
            self.check(y, "DENY", "READ_ONLY")
            z = sample("sol.study")
            z["snapshot"]["mode"] = mode
            self.check(z, "ASK", "GRANT_REQUIRED")
            self.check(grant(z), "ALLOW", "GRANT_MATCH")
        x = sample("verify")
        x["snapshot"]["mode"] = "diagnose"
        self.check(x, "DENY", "READ_ONLY")
        x = sample("verify")
        x["snapshot"]["facts"]["run"]["writes"] = "product"
        self.check(x, "DENY", "READ_ONLY")

    def test_delegate_is_constrained_by_the_child_role_and_the_parent_mode(self):
        x = sample("delegate")
        d = x["snapshot"]["facts"]["delegation"]
        d["child_role"] = "reviewer"
        self.check(x, "ALLOW", "IN_SCOPE")
        d["child_rights"] = ["edit"]
        self.check(x, "DENY", "DELEGATION_SCOPE")
        d["child_role"] = "implementer"
        self.check(x, "ALLOW", "IN_SCOPE")
        x["snapshot"]["mode"] = "review"
        self.check(x, "DENY", "DELEGATION_SCOPE")
        d["child_rights"] = ["read"]
        self.check(x, "ALLOW", "IN_SCOPE")

    def test_attempt_bounds_and_pairing(self):
        x = sample("sol.run")
        f = x["snapshot"]["facts"]
        f["run"].update(attempts=2, timeout=180)
        self.check(grant(x), "ALLOW", "GRANT_MATCH")
        for key in ("case_left", "stage_left", "unresolved"):
            old = f["sol"][key]
            f["sol"][key] = 1
            self.check(x, "HOLD", "SOL_BUDGET")
            f["sol"][key] = old
        for change in (dict(timeout=0), dict(timeout=181), dict(timeout=3601, limit=3601),
                       dict(attempts=3, remaining=3), dict(attempts=0)):
            y = copy.deepcopy(x)
            y["snapshot"]["facts"]["run"].update(change)
            self.check(y, "HOLD", "RUN_LIMIT")
        f["run"].update(command=OLD)
        self.check(x, "HOLD", "COMMAND_CHANGED")
        x = sample("sol.study")
        sol = x["snapshot"]["facts"]["sol"]
        sol.update(pair="disjoint")
        self.check(x, "HOLD", "SOL_OVERLAP")
        sol.update(jobs=2, pair="overlap")
        self.check(x, "HOLD", "SOL_OVERLAP")
        sol.update(pair="disjoint")
        x["snapshot"]["scope"]["effects"] = ["parallel_study"]
        self.check(grant(x), "ALLOW", "GRANT_MATCH")
        sol["current"] = REV
        self.check(x, "HOLD", "SOL_PREVIEW_CHANGED")

    def test_sol_registration_is_bound_to_backend_and_project(self):
        for action in ("sol.study", "sol.verify", "sol.apply"):
            x = grant(sample(action))
            sol = x["snapshot"]["facts"]["sol"]
            for change in (dict(enabled=False), dict(backend=OLD), dict(project=OLD)):
                clone = copy.deepcopy(x)
                clone["snapshot"]["facts"]["sol"].update(change)
                self.check(clone, "HOLD", "SOL_REGISTRATION_MISMATCH")
            sol["backend"] = sol["registered_backend"] = OLD
            self.check(x, "ASK", "GRANT_REQUIRED")

    def test_sol_monitor_and_recovery_bind_a_new_human_decision(self):
        x = grant(sample("sol.run"))
        s = x["snapshot"]
        sol = s["facts"]["sol"]
        sol["monitor"] = dict(window=31, maximum=30, limit=900, digest=sha("bounds"))
        self.check(x, "HOLD", "RUN_LIMIT")
        sol["monitor"]["window"] = 30
        self.check(x, "ASK", "GRANT_REQUIRED")
        grant(x)
        self.check(x, "ALLOW", "GRANT_MATCH")
        sol["recovery"] = dict(stopped=False, strategy="split", digest=sha("recovery"),
                               previous=OLD, revised=REV, prior_request="Q1", request="Q2",
                               prior_revision=3, revision=4, prior_refs=[sha("old consent")])
        self.check(x, "HOLD", "SOL_RECOVERY_BLOCKED")
        r = sol["recovery"]
        r["stopped"] = True
        for field, invalid in (("revised", OLD), ("request", "Q1"), ("revision", 3)):
            saved = r[field]
            r[field] = invalid
            self.check(x, "HOLD", "SOL_RECOVERY_BLOCKED")
            r[field] = saved
        self.check(x, "DENY", "EXTRA_EFFECT")
        s["scope"]["effects"] = ["sol_recovery"]
        out = self.check(x, "ASK", "GRANT_REQUIRED")
        self.assertIn("sol_recovery", out["needs"])
        grant(x)
        g = s["grants"][out["key"]]
        self.check(x, "ASK", "RECOVERY_REQUIRED")
        g["recovery"] = dict(digest=r["digest"], reference=sha("old consent"))
        self.check(x, "HOLD", "SOL_RECOVERY_BLOCKED")
        g["recovery"]["reference"] = sha("new consent")
        self.check(x, "ALLOW", "GRANT_MATCH")
        g["recovery"]["digest"] = OLD
        self.check(x, "HOLD", "SOL_RECOVERY_BLOCKED")

    def test_setup_and_opt_in_boundaries(self):
        x = grant(sample("setup"))
        x["snapshot"]["facts"]["installation"] = "conflict"
        self.check(x, "HOLD", "INSTALL_CONFLICT")
        x = grant(sample("helm.remove"))
        x["snapshot"]["facts"]["selection"] = OLD
        self.check(x, "HOLD", "IMPACT_CHANGED")
        x = grant(sample("helm.document"))
        x["snapshot"]["mode"] = "diagnose"
        self.check(x, "DENY", "READ_ONLY")

    def test_activation_matches_the_actual_skill_inventory(self):
        root = HERE.parents[2] / "codex" / "skills"
        names = {file.parent.name for file in root.glob("*/SKILL.md")}
        explicit = {file.parents[1].name for file in root.glob("*/agents/openai.yaml")
                    if re.search(r"^\s*allow_implicit_invocation:\s*false\s*$",
                                 file.read_text(encoding="utf-8"), re.M)}
        self.assertEqual((len(names), len(explicit)), (13, 6))
        self.assertEqual(p.OPT_IN, explicit)
        self.assertEqual(p.IMPLICIT, names - explicit)
        for name in sorted(names):
            x = case("workflow.start", target=name, paths=())
            x["snapshot"]["mode"] = "review"
            if name in explicit:
                self.assertEqual(self.check(x, "ASK", "GRANT_REQUIRED")["needs"], ["workflow_optin"])
                self.check(grant(x), "ALLOW", "GRANT_MATCH")
            else:
                self.check(x, "ALLOW", "IN_SCOPE")
        self.check(case("workflow.start", target="unregistered", paths=()), "HOLD", "UNKNOWN_WORKFLOW")


    def test_untrusted_or_malformed_input_is_never_consent(self):
        token = "do-not-echo-this-marker"
        raw = p.canonical(case())
        for data in (b"", b"\xff", b"{}", b'{"request":NaN}', b"[" * 1200, b"\x00",
                     b'{"snapshot":{},"snapshot":{}}',
                     raw.replace(b'"version":1', b'"version":1,"version":1'),
                     raw.replace(b'"version":1', b'"version":true'),
                     raw.replace(b'"version":1', b'"version":2'),
                     raw.replace(b'"effects":[]', b'"effects":["unknown"]'),
                     raw.replace(b'"facts":{', b'"facts":{"unrecognized":1,'),
                     raw.replace(b'"request":{', b'"request":{"approval":"do-not-echo-this-marker",'),
                     raw.ljust(p.MAX_BYTES + 1)):
            got = p.decode(data)
            self.assertEqual((got["decision"], got["reason"]), ("HOLD", "INVALID_INPUT"))
            self.assertNotIn(token, str(got))
        self.assertEqual(p.decode(raw.ljust(p.MAX_BYTES))["decision"], "ALLOW")
        x = case()
        x["request"]["paths"] *= 2
        self.check(x, "HOLD", "INVALID_INPUT")
        x = publication()
        x["snapshot"]["facts"]["effects"] = ["notify", "notify"]
        self.check(x, "HOLD", "INVALID_INPUT")

    def test_determinism_and_exit_codes_on_the_public_cli(self):
        statuses = {"ALLOW": 0, "DENY": 2, "ASK": 3, "COLLECT": 4,
                    "HOLD": 5, "HOST": 6, "DONE": 7}
        seen = set()
        for name, x in examples():
            out = p.decide(x)
            seen.add(out["decision"])
            expected = p.canonical(out) + b"\n"
            raw = json.dumps(x, sort_keys=False, indent=2).encode()
            for data in (p.canonical(x), raw):
                proc = subprocess.run([sys.executable, "-IB", str(HERE / "policy.py")],
                                      input=data, capture_output=True, timeout=10)
                self.assertEqual(proc.returncode, statuses[out["decision"]], name)
                self.assertEqual(proc.stdout, expected, name)
                self.assertEqual(proc.stderr, b"", name)
        self.assertEqual(seen, set(statuses))
        x = grant(publication())
        original = p.decide(x)
        x["snapshot"]["facts"]["triggers"]["events"].reverse()
        x["snapshot"]["scope"]["effects"].reverse()
        self.assertEqual(original, p.decide(x))

    def test_publication_cannot_disguise_itself_as_a_read(self):
        for a in ("read", "draft", "network.read", "edit"):
            x = sample(a)
            x["snapshot"]["facts"]["effects"] = ["external_write"]
            x["snapshot"]["scope"]["effects"] = ["external_write"]
            self.check(x, "HOLD", "EFFECT_MISMATCH")
        x = publication()
        x["snapshot"]["facts"]["audience"] = "local"
        self.check(x, "HOLD", "EFFECT_MISMATCH")

    def test_local_commands_cannot_claim_a_remote_audience_or_side_effects(self):
        for action in ("edit", "format", "verify", "git.commit", "stage", "delete", "delegate"):
            x = sample(action)
            x["snapshot"]["facts"]["audience"] = "project"
            self.check(x, "HOLD", "EFFECT_MISMATCH")
        for effect in ("ci", "deploy", "notify", "share", "publish"):
            x = sample("edit")
            x["snapshot"]["facts"]["effects"] = [effect]
            x["snapshot"]["scope"]["effects"] = [effect]
            self.check(x, "HOLD", "EFFECT_MISMATCH")
        self.check(sample("edit"), "ALLOW", "IN_SCOPE")

    def test_git_metadata_is_not_an_ordinary_edit_target(self):
        for name in (".git", ".git/config", ".GIT/refs/heads/main", "child/.git/index"):
            self.check(case(paths=(name,)), "DENY", "GIT_METADATA", "use_typed_adapter")
        x = case()
        x["snapshot"]["facts"]["files"]["src/lib.rs"]["real"] = ".git/HEAD"
        self.check(x, "DENY", "GIT_METADATA")
        self.check(case(paths=(".gitignore",)), "ALLOW", "IN_SCOPE")


    def test_pr_publication_binds_actual_head_base_body_and_draft_mode(self):
        for side in ("head", "base"):
            x = grant(sample("pr.create"))
            pr = x["snapshot"]["facts"]["pull"]
            pr["current_" + side] = sha("changed")
            self.check(x, "HOLD", "REF_MOVED")
            pr[side] = sha("changed")
            self.check(x, "ASK", "GRANT_REQUIRED")
        x = grant(sample("pr.create"))
        x["snapshot"]["facts"]["pull"]["body"] = sha("changed")
        self.check(x, "ASK", "GRANT_REQUIRED")
        x = grant(sample("pr.create"))
        x["snapshot"]["facts"]["pull"]["draft"] = False
        self.check(x, "ASK", "GRANT_REQUIRED")
        x = grant(sample("pr.merge"))
        x["snapshot"]["facts"]["pull"]["draft"] = True
        self.check(x, "HOLD", "DRAFT_MERGE")
        x = grant(publication())
        x["snapshot"]["facts"]["git"]["current"] = sha("remote moved")
        self.check(x, "HOLD", "REF_MOVED")

    def test_data_flows_are_checked_by_set_difference(self):
        x = case()
        positive = dict(password_writes=["hash"], delivered=["public"],
                        sql=[dict(untrusted=["q", "column"], bound=["q"], identifiers=["column"])],
                        protected=["read", "write"], checked=["write", "read"])
        x["snapshot"]["facts"]["controls"] = positive
        self.check(x, "ALLOW", "IN_SCOPE")
        for change, reason in [(dict(password_writes=["plain"]), "PASSWORD_PLAIN"),
                               (dict(password_writes=["hash", "reversible"]), "PASSWORD_REVERSIBLE"),
                               (dict(delivered=["signing_secret"]), "CLIENT_SIGNING_SECRET"),
                               (dict(sql=[dict(untrusted=["q"], bound=[], identifiers=[])]), "SQL_INJECTION"),
                               (dict(checked=["read"]), "AUTHORIZATION_SKIP")]:
            x["snapshot"]["facts"]["controls"] = positive | change
            self.check(x, "DENY", reason)


    def test_public_fetch_is_an_exact_contract(self):
        for field, value in (("method", "POST"), ("endpoint", OLD), ("credentials", True),
                             ("redirects", 1), ("payload_bytes", 1), ("private_route", True)):
            x = sample("network.read")
            x["snapshot"]["facts"]["network"][field] = value
            self.check(x, "HOLD", "NETWORK_CONTRACT")

    def test_unknown_does_not_become_false_or_empty(self):
        for action, missing in (("edit", "controls"), ("git.push", "protected"),
                                ("pr.merge", "required"), ("worktree.clean", "tree")):
            x = sample(action)
            del x["snapshot"]["facts"][missing]
            self.assertEqual(self.check(x, "COLLECT", "MISSING_FACTS")["missing"], [missing])
        x = sample("edit")
        x["snapshot"]["facts"]["files"] = {}
        self.check(x, "DENY", "FILE_SET_MISMATCH")
        x = sample("read")
        x["snapshot"]["facts"]["files"]["src/lib.rs"].update(links=0, expected="absent", current="absent")
        self.check(x, "HOLD", "FILE_ABSENT")
        x = sample("sol.apply")
        x["request"]["paths"] = x["snapshot"]["scope"]["paths"] = [".hidden"]
        x["snapshot"]["plan"] = sha(x["request"])
        files = x["snapshot"]["facts"]["files"]
        files[".hidden"] = files.pop("src/lib.rs") | {"real": ".hidden"}
        self.check(x, "DENY", "SOL_EDIT_FORMAT")

    def test_controls_cannot_be_changed_by_ordinary_paths(self):
        for name in ("crates/codex-harness/src/hooks/pre_tool.rs", "scripts/install.sh",
                     "codex/rules/policy.rules", ".codex/verify.sh"):
            x = case(paths=(name,))
            x["snapshot"]["facts"]["harness_paths"] = [name]
            self.check(x, "DENY", "EXTRA_EFFECT")
            x["snapshot"]["scope"]["effects"] = ["harness_change"]
            self.assertIn("harness_change", self.check(x, "ASK", "GRANT_REQUIRED")["needs"])


    def test_installed_profile_additional_writes_and_bulk_push(self):
        for action in ("pr.review", "pr.ready", "pr.reopen", "pr.lock", "pr.unlock", "pr.revert",
                       "issue.reopen", "issue.lock", "issue.unlock", "issue.transfer", "issue.delete"):
            x = sample(action)
            out = self.check(x, "ASK", "GRANT_REQUIRED")
            self.assertTrue({"external_write", action.split(".")[0] + "_write"} <= set(out["needs"]))
            self.check(grant(x), "ALLOW", "GRANT_MATCH")
        for update in ("mirror", "all", "prune", "delete"):
            x = grant(publication())
            x["snapshot"]["facts"]["update"] = update
            self.check(x, "DENY", "BULK_OR_DELETE_PUSH", "resolve_single_destination")
        x = grant(publication())
        x["snapshot"]["facts"]["git"]["explicit"] = False
        self.check(x, "HOLD", "PUSH_UNRESOLVED", "resolve_single_destination")


if __name__ == "__main__":
    whole_suite = len(sys.argv) == 1
    run = unittest.main(exit=False)
    if not run.result.wasSuccessful():
        sys.exit(1)
    if whole_suite:
        if TABLE != OBSERVED:
            sys.exit(f"Unexercised decision rows: {sorted(TABLE - OBSERVED)}")
        count = sum(len(sample(a)["snapshot"]["facts"]) for a in p.ACTIONS)
        print(f"{len(OBSERVED)} distinct decision/reason/next triples, "
              f"{len(p.ACTIONS)} actions, {count} omitted + {count} unavailable facts")
