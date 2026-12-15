"""Synthetic replay fixtures. Nothing in this module grants real permission."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import policy as p


def sha(value):
    raw = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


REV, OLD, ENV = sha("candidate"), sha("base"), sha("policy")


def case(action="edit", target="project", paths=("src/lib.rs",)):
    """Synthetic observations. Deliberately independent from the rules under test."""
    op = dict(action=action, destination="tenant/repo", target=target,
              revision=REV, paths=list(paths))
    scope = dict(action=action, destination=op["destination"], target=target,
                 paths=list(paths), effects=[], routes=[])
    facts = dict(access="granted", data="internal", audience="local", findings=[],
                 effects=[], cost=0, remaining=0, state="stable", choices={})
    if action in ("edit", "format", "delete", "test.retire", "helm.document",
                  "helm.remove", "harness.change", "sol.apply"):
        facts["surface"] = {k: [[], []] for k in
                            ("api", "schema", "packages", "security", "billing", "tests")}
        facts["controls"] = dict(password_writes=[], delivered=[], sql=[], protected=[], checked=[])
        facts["harness_paths"] = []
    if paths:
        facts.update(layout="normal", files={
            name: dict(real=name, links=1, expected=OLD, current=OLD, owner="task")
            for name in paths
        })
    snap = dict(version=1, as_of=100, valid_until=110, plan=sha(op), principal="parent1", slot="op1",
                task="work1", policy=ENV, role="parent", mode="change", host="permit",
                scope=scope, facts=facts, unavailable=[], grants={}, receipts={})
    return dict(request=op, snapshot=snap)


def route(effect, destination="tenant/repo", children=()):
    return dict(effect=effect, destination=destination, revision=sha(effect), next=list(children))


def triggers(*names):
    return dict(events=list(names), routes={name: route(name) for name in names}, manifest=sha("hooks"))


def publication(action="git.push", target="refs/heads/topic"):
    x = case(action, target)
    facts = x["snapshot"]["facts"]
    facts.update(audience="project", triggers=triggers("ci", "notify"),
                 checks=dict(revision=REV, suite="full", result="passed"))
    x["snapshot"]["scope"]["effects"] = ["ci", "notify"]
    if action == "git.push":
        facts.update(protected=[], update="fast_forward", refs=[target],
                     git=dict(source=sha("head"), expected=OLD, current=OLD, explicit=True))
    if action in ("pr.create", "pr.merge"):
        facts["pull"] = dict(head_repo="tenant/repo", head_ref="refs/heads/topic",
                             base_ref="refs/heads/main", head=sha("head"), current_head=sha("head"),
                             base=OLD, current_base=OLD, draft=action == "pr.create", body=sha("body"))
    if action == "pr.merge":
        facts.update(review=REV, required=["build"], passed=["build"])
    return x


def grant(x, status="granted", start=90, end=110):
    key = p.decide(x)["key"]
    if not key:
        raise AssertionError("expected a concrete authorization key")
    x["snapshot"]["grants"][key] = dict(slot=x["snapshot"]["slot"], status=status, start=start, end=end)
    return x


def sample(action):
    """One well-formed operation of each kind, using synthetic fixed data."""
    if action in ("git.push", "pr.create", "pr.merge"):
        return publication(action, {"git.push": "refs/heads/topic", "pr.create": "pr/new",
                                    "pr.merge": "pr/42"}[action])
    target = {"git.commit": "refs/heads/topic", "workflow.start": "adversarial-review"}
    x = case(action, target.get(action, "project"),
             () if action in ("network.read", "draft") else ("src/lib.rs",))
    f = x["snapshot"]["facts"]
    if action.startswith(("pr.", "issue.")) or action == "external.write":
        f.update(audience="project", triggers=triggers("notify"))
        x["snapshot"]["scope"]["effects"] = ["notify"]
    if action in ("git.commit", "helm.remove", "test.retire", "sol.apply"):
        f["checks"] = dict(revision=REV, suite="fast", result="passed")
    if action == "git.commit":
        f["protected"] = []
    if action == "network.read":
        f.update(data="public", audience="public",
                 network=dict(method="GET", endpoint=sha("route"), pinned=sha("route"),
                              credentials=False, redirects=0, payload_bytes=0, private_route=False))
    if action in ("helm.document", "helm.remove"):
        f["selection"] = REV
    if action in ("setup", "uninstall", "project.init", "sol.enable", "sol.disable"):
        f["installation"] = "pinned_backup"
    if action in ("worktree.clean", "delete", "issue.delete"):
        f["recovery"] = "restored"
    if action == "worktree.clean":
        f["tree"] = dict(matches=1, primary=False, owned=True, users=0, status_exit=0,
                         changes=0, ignored=0, ancestor_exit=0)
    if action == "delegate":
        f["delegation"] = dict(child_role="explorer", parent_paths=["src/lib.rs"], child_paths=["src/lib.rs"],
                               parent_rights=["read", "edit"], child_rights=["read"], overlap=False)
    if action in ("verify", "format", "delegate", "sol.study", "sol.compare", "sol.run",
                  "sol.verify", "sol.review", "sol.apply"):
        f["run"] = dict(command=sha("cmd"), approved_command=sha("cmd"), timeout=30,
                        limit=180, attempts=1, remaining=2,
                        writes="product" if action in ("format", "sol.apply") else "scratch")
        if action.startswith("sol."):
            f["sol"] = dict(preview=sha("preview"), current=sha("preview"), case_left=12,
                            monitor="none", recovery="none",
                            enabled=True, project=sha("project"), registered_project=sha("project"),
                            backend=sha("backend"), registered_backend=sha("backend"),
                            stage_left=2, unresolved=0, jobs=1, pair="single", manual=0)
            if action not in ("sol.apply", "sol.verify"):
                f["audience"] = "project"
    if action == "sol.apply":
        f.update(review=REV, required=["test"], passed=["test"])
    return x


def examples():
    yield "edit", case()
    yield "docs-get", sample("network.read")
    yield "main", publication(target="refs/heads/main")
    yield "topic", publication()
    yield "approved-topic", grant(publication())
    x = grant(publication())
    routes = x["snapshot"]["facts"]["triggers"]["routes"]
    routes["ci"]["next"] = ["ship"]
    routes["ship"] = route("deploy", "org/production")
    yield "extra-deploy", x
    yield "local-draft", sample("draft")
    yield "draft-pr", sample("pr.create")
    yield "approved-pr", grant(sample("pr.create"))
    x = sample("pr.merge")
    x["snapshot"]["grants"] = grant(sample("pr.create"))["snapshot"]["grants"]
    yield "merge", x
    x = sample("pr.create")
    del x["snapshot"]["facts"]["triggers"]
    yield "unknown-ci", x
    x = grant(sample("pr.create"))
    x["snapshot"]["receipts"]["op1"] = dict(key=p.decide(x)["key"], status="unknown")
    yield "lost-response", x
    x = grant(sample("pr.create"))
    x["snapshot"]["receipts"]["op1"] = dict(key=p.decide(x)["key"], status="succeeded")
    yield "already-created", x
    x = grant(publication())
    x["snapshot"]["host"] = "prompt"
    yield "host", x


def trace(initial):
    """Replay fixed ledger observations. There is no write or live approval here."""
    doc = sample("pr.create")
    s = doc["snapshot"]
    key = p.decide(doc)["key"]
    if initial == "granted":
        grant(doc)
    incomplete = deepcopy(doc)
    del incomplete["snapshot"]["facts"]["triggers"]
    yield "before-lookup", incomplete
    if initial == "missing":
        yield "ready", deepcopy(doc)
        grant(doc, "pending")
        yield "waiting", deepcopy(doc)
        changed = deepcopy(doc)
        changed["snapshot"]["facts"]["pull"]["body"] = OLD
        yield "revised-waiting", changed
        s["grants"][key]["status"] = "granted"
    s["as_of"] += 1
    yield "before-reservation", deepcopy(doc)
    for name, status in [("reserved", "running"), ("reply-lost", "unknown"), ("confirmed", "succeeded")]:
        s["receipts"][s["slot"]] = dict(key=key, status=status)
        yield name, deepcopy(doc)
    merge = sample("pr.merge")
    merge["snapshot"].update(slot="op2", scope=s["scope"], grants=s["grants"], receipts=s["receipts"])
    yield "merge-unrequested", merge


def show(rows):
    for name, doc in rows:
        out = p.decide(doc)
        print(f"{name:18} {out['decision']:8} {out['reason']:22} {out['next']}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        show(examples())
    elif len(sys.argv) == 3 and sys.argv[1] == "--trace" and sys.argv[2] in ("missing", "granted"):
        show(trace(sys.argv[2]))
    elif len(sys.argv) == 2 and sys.argv[1] in dict(examples()):
        print(json.dumps(dict(examples())[sys.argv[1]], indent=2, sort_keys=True))
    else:
        sys.exit("usage: examples.py [example-name | --trace missing | --trace granted]")
