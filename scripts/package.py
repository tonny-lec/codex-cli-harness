#!/usr/bin/env python3
"""Build the plugin tree, release archives and the SHA-pinned marketplace."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.search(r'^version = "(\d+\.\d+\.\d+)"$', (ROOT/"crates/codex-harness/Cargo.toml").read_text(), re.M)[1]
REPO = "tonny-lec/codex-cli-harness"
URL = f"https://github.com/{REPO}"
TARGETS = ("darwin-arm64", "darwin-x86_64", "linux-arm64", "linux-x86_64")
NOTICES = ("LICENSE", "THIRD_PARTY_NOTICES.txt")
SOL_FILES = ("SKILL.md", "agents/openai.yaml", "references/operations.md", "references/progress.md",
             "scripts/bridge.py",
             "scripts/protocol.py", "scripts/acceptance.py", "scripts/dashboard.py", "scripts/reflection.py",
             "scripts/budget.py", "scripts/progress.py", "scripts/monitor.py", "scripts/startup.py",
             "scripts/registration.py")


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def catalog(revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Pin the plugin payload to a full Git SHA")
    return {"name": "codex-cli-harness", "interface": {"displayName": "Codex CLI Harness"},
            "plugins": [{"name": "harness",
                         "source": {"source": "git-subdir", "url": URL+".git", "path": "./harness",
                                    "ref": f"dist/v{VERSION}", "sha": revision},
                         "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                         "category": "Productivity"}]}


def copy(src, dst, executable=False):
    if src.is_symlink() or not src.is_file() or dst.exists():
        raise ValueError(f"Unexpected package input or duplicate: {src.name}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    dst.chmod(0o755 if executable else 0o644)


def plugin(dest, binaries, *, local=False):
    dest.mkdir(parents=True, exist_ok=False)
    manifest = dest/".codex-plugin/plugin.json"
    manifest.parent.mkdir()
    manifest.write_text(dump({
        "name": "harness", "version": VERSION,
        "description": "編集対象と Git 操作を点検し、プロジェクトの検証結果を記録します。",
        "license": "MIT", "homepage": URL, "repository": URL,
        "skills": "./codex/skills/", "hooks": "./hooks/hooks.json",
        "interface": {"displayName": "Codex CLI Harness",
                      "shortDescription": "7 つのフックと Sol 連携を含む開発スキル",
                      "defaultPrompt": ["このプロジェクトの検証方法を提案してください。"]}}))
    definitions = json.loads((ROOT/"codex/hooks.json").read_text())
    events = definitions["hooks"]
    if len(events) != 7:
        raise ValueError("Review the new event set before packaging")
    for groups in events.values():
        for group in groups:
            for hook in group["hooks"]:
                event = hook["command"].removeprefix('"$HOME/.local/bin/codex-harness" hook ')
                if not re.fullmatch(r"[a-z-]+", event):
                    raise ValueError("Unexpected hook command")
                hook["command"] = '"${PLUGIN_ROOT}/bin/harness" hook ' + event
    (dest/"hooks").mkdir()
    (dest/"hooks/hooks.json").write_text(dump(definitions))
    copy(ROOT/"packaging/harness", dest/"bin/harness", True)
    for target, path in binaries.items():
        copy(path, dest/"bin"/target/"codex-harness", True)
    copy(ROOT/"codex/harness-policy.toml", dest/"harness-policy.toml")
    for notice in NOTICES:
        copy(ROOT/notice, dest/notice)
    # Only the tracked skill and template trees. No global instructions, profiles or rules.
    tracked = subprocess.check_output(
        ["git", "ls-files", "-s", "-z", "--", "codex/skills/", "templates/project-codex/"],
        cwd=ROOT, timeout=15).decode().strip("\0").split("\0")
    for row in tracked:
        info, name = row.split("\t", 1)
        mode, _, stage = info.split()
        if stage != "0" or mode not in {"100644", "100755"}:
            raise ValueError("Non-regular or unmerged package source")
        copy(ROOT/name, dest/name, mode == "100755")
    for name in SOL_FILES:
        rel = Path("codex/skills/sol") / name
        # A local development build can include these specific files before the first commit.
        # Release packaging still fails if any component is missing from the Git index.
        if local and not (dest/rel).exists():
            copy(ROOT/rel, dest/rel)
        if not (dest/rel).is_file():
            raise ValueError("Missing Sol bridge component")
    if len(list((dest/"codex/skills").glob("*/SKILL.md"))) != 13:
        raise ValueError("Missing skill")
    if not (dest/"templates/project-codex/.codex/verify.sh").is_file():
        raise ValueError("Missing project template")


def archive(dest, binaries):
    dest.mkdir(parents=True, exist_ok=True)
    for target, path in binaries.items():
        if not path.is_file() or path.is_symlink():
            raise ValueError("Expected a regular binary")
        out = dest/f"codex-harness-{VERSION}-{target}.tar.gz"
        with out.open("xb") as file, gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as stream:
            with tarfile.open(fileobj=stream, mode="w") as tar:
                entries = [(path, "codex-harness", 0o755)]
                entries.extend((ROOT/name, name, 0o644) for name in NOTICES)
                for src, name, mode in entries:
                    info = tarfile.TarInfo(name)
                    info.size = src.stat().st_size
                    info.mode = mode
                    with src.open("rb") as contents:
                        tar.addfile(info, contents)
        print(hashlib.sha256(out.read_bytes()).hexdigest(), out.name, sep="  ")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subcommands = cli.add_subparsers(dest="mode", required=True)
    subcommands.add_parser("catalog").add_argument("revision")
    local = subcommands.add_parser("local", help="Make a new, local-only plugin marketplace for this host")
    local.add_argument("dest", type=Path)
    local.add_argument("binary", type=Path)
    for action in ("plugin", "archive"):
        opts = subcommands.add_parser(action)
        opts.add_argument("dest", type=Path)
        opts.add_argument("binaries", nargs="+", metavar="TARGET=PATH")
    args = cli.parse_args()
    if args.mode == "catalog":
        print(dump(catalog(args.revision)), end="")
        return
    if args.mode == "local":
        arch = {"aarch64": "arm64", "amd64": "x86_64"}.get(platform.machine().lower(), platform.machine())
        target = f"{platform.system().lower()}-{arch}"
        if target not in TARGETS:
            cli.error("Unsupported host")
        args.dest.mkdir(parents=True, exist_ok=False)
        plugin(args.dest/"harness", {target: args.binary}, local=True)
        manifest = args.dest/".agents/plugins/marketplace.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(dump({"name": "harness-local", "plugins": [{
            "name": "harness", "source": {"source": "local", "path": "./harness"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Productivity"}]}))
        return
    binaries = {}
    for item in args.binaries:
        target, _, path = item.partition("=")
        if target not in TARGETS or not path or target in binaries:
            cli.error("Provide one binary per supported target")
        binaries[target] = Path(path)
    (plugin if args.mode == "plugin" else archive)(args.dest, binaries)


if __name__ == "__main__":
    main()
