# Codex CLI Harness

[日本語](README.md) · [Japanese documentation](docs/ja/README.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

A community project for Codex CLI. It combines a Rust command-line tool with seven lifecycle hooks, twelve skills, five profiles and project-specific checks. It is independent of OpenAI.

When a task ends, the harness records two separate facts. **Can the turn finish? Did verification pass?** For example, a clean checkout can release the turn with `allow` while recording `not_run`. A failed test can trigger `block` and record `failed`. The [Stop reference](docs/ja/stop.md) covers the full decision process.

## Try one hook without installing it

Use Bash, Git and a recent stable Rust toolchain with Cargo. The build may download locked dependencies. This example runs a local policy check against two JSON fixtures without starting Codex or running the commands described by those fixtures.

```bash
git clone https://github.com/tonny-lec/codex-cli-harness.git
cd codex-cli-harness
cargo build --release --locked --target-dir target
```

```bash
(
  set -eu
  demo=$(mktemp -d)
  cp codex/harness-policy.toml "$demo/"
  h=./target/release/codex-harness
  "$h" --codex-home "$demo" hook pre-tool-use < tests/fixtures/pre_tool_safe_command.json
  if "$h" --codex-home "$demo" hook pre-tool-use < tests/fixtures/pre_tool_git_add_all.json; then
    echo 'Unexpected approval of bulk staging' >&2
    exit 1
  else
    test "$?" -eq 2
  fi
  "$h" --codex-home "$demo" telemetry summary --days 1
  printf 'Demo files are in %s\n' "$demo"
)
```

Expect one allowed status query and one blocked attempt to stage all files. The second fixture should print `blocked` and return exit code `2`. The summary should contain `GIT_ADD_ALL: 1`.

## Before you install

1. Inspect [the installer](scripts/install.sh), [the base configuration](codex/config.base.toml), [the hook commands](codex/hooks.json) and [the policy](codex/harness-policy.toml). Select a model available to your account. Review the named profiles too.
2. Try the [temporary home walkthrough](docs/ja/install.md#trial) first. The normal installer replaces `~/.local/bin/codex-harness`, merges settings into `~/.codex/config.toml` and links configuration and skills to your checkout. Keep the checkout in place. Back up your configuration and any existing binary before installing.
3. For the default locations, run `bash scripts/install.sh` at the repository root. Use the default Cargo target directory. Then run `"$HOME/.local/bin/codex-harness" validate --strict` and `"$HOME/.local/bin/codex-harness" doctor`. Codex CLI, `git`, `jq` and `rg` are required for a full diagnostic.
4. Review each definition in [Codex’s hooks manager](https://developers.openai.com/codex/hooks/) using `/hooks`. A trusted hook can run project code. Inspect the project’s verification script and the commands it calls before enabling execution.
5. Configure the [project template](templates/project-codex/.codex/verify.sh). It exits with `78` and `CODEX_VERIFY_UNCONFIGURED` until you replace both placeholders. Test a known failure and a passing case with both `--fast` and `--full`. Stop runs the fast check when its conditions are met.

## Find the implementation

| Area | Entry point |
| --- | --- |
| CLI and hook arguments | [cli.rs](crates/codex-harness/src/cli.rs) |
| Project discovery | [target.rs](crates/codex-harness/src/hooks/target.rs) |
| Stop conditions and verification | [stop.rs](crates/codex-harness/src/hooks/stop.rs) · [verify.rs](crates/codex-harness/src/hooks/verify.rs) |
| Local event records | [telemetry.rs](crates/codex-harness/src/telemetry.rs) |
| Regression coverage | [Rust integration tests](crates/codex-harness/tests/) · [policy checks](tests/rules_eval.sh) |

## License

Original code and documentation are provided under the [MIT License](LICENSE). The included [Open Knowledge Format v0.2 specification](codex/skills/engineering-theories/references/okf/SPEC.md) retains its [Apache License 2.0](codex/skills/engineering-theories/references/okf/LICENSE.md). [Upstream revision](https://github.com/open-knowledge-format/open-knowledge-format/tree/ad30107c31c06aec8a7d5636e0d1058118604e6f).
