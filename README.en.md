# Codex CLI Harness

[日本語](README.md) · [Japanese documentation](docs/ja/README.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

The published v0.2.0 plugin for Codex CLI has seven hooks and twelve skills. It checks file targets and Git operations, runs project checks and records verification outcomes locally. It is independent of OpenAI.

The source tree also has an optional skill, `$harness:sol`. See the [local build and opt-in guide in Japanese](docs/ja/sol.md#start). It requires a separate compatible Sol installation. Registration leaves normal conversations and development with the parent. Invoke `$harness:sol` (`$sol` in a full installation) only for the task you want to delegate. Model use, checks and application have distinct approval scopes. The published marketplace pin remains unchanged.

For multi-step work the parent can show a plan, track dependencies across cases and resume from a compact view. The [progress CLI](docs/ja/sol.md#work) runs without a model. See the [measurements](docs/ja/sol-evaluation.md#phase7) for costs and limits.

See [limits and parallel studies](docs/ja/sol.md#limits), [local reporting](docs/ja/telemetry.md#sol-reflection), [measurements and limitations](docs/ja/sol-evaluation.md#measure) and [disabling the integration](docs/ja/sol.md#remove).

## Quick start

Use Git, Bash and a Codex CLI with `codex plugin` on macOS or Linux with glibc 2.34+ (arm64 or x86_64). We tested Codex CLI 0.177.4. If you use the older `scripts/install.sh` installation, review [migration](docs/ja/install.md#migrate) first to avoid duplicate hooks.

```bash
codex plugin marketplace add tonny-lec/codex-cli-harness
codex plugin add harness@codex-cli-harness
```

Open a new Codex session, run `/hooks` and review the seven commands before trusting them. The Stop hook can execute a project's verification script. Inspect that script and what it calls before enabling it.

In the project, send this message to Codex.

> $harness:project-init Find the project's test commands and suggest a fast check and a full check. Wait before making changes.

Review the commands, then ask Codex to configure them and demonstrate both a failing and a passing case. The bundled template exits with `78` until configured.

For a [product-only checkout](docs/ja/project.md#workspace), start Codex in the outer workspace. Ask `$harness:project-init` to use the nested legacy layout with `./project` as the checkout, keeping `docs/`, `verify.sh` and `harness-tests/` in the parent. Each directory can have its own Git repository. The source build uses the same selection for `suggest`, Stop and explicit Sol requests.

Codex records the marketplace and plugin registration. Your model, reasoning effort, permissions, credentials and existing instructions stay in place. Plugin data lives in `$CODEX_HOME/harness-plugin/` (normally `~/.codex/harness-plugin/`). The plugin includes the executables. You do not need Rust or a local clone.

To uninstall, run `codex plugin remove harness@codex-cli-harness`. If you no longer use the marketplace, run `codex plugin marketplace remove codex-cli-harness`. User data and project changes remain.

### Optional command-line tool

For an interactive installer in Japanese, backups, status and suggestions, install the [v0.2.0 CLI](https://github.com/tonny-lec/codex-cli-harness/releases/tag/v0.2.0) or use Homebrew.

```bash
brew tap tonny-lec/harness https://github.com/tonny-lec/codex-cli-harness
brew install tonny-lec/harness/codex-cli-harness
codex-harness setup --dry-run
```

Run `codex-harness setup` to apply the preview. If you already installed the plugin, use `codex-harness status`. Run `codex-harness suggest` in a project to see candidate checks without executing scripts. [Update and removal guide](docs/ja/install.md#update)

## How to read results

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

## Optional full installation from source

This method also installs five profiles, global instructions and rules. Use only one installation method at a time.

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

The executable packages include [third-party notices](THIRD_PARTY_NOTICES.txt). Original code and documentation are provided under the [MIT License](LICENSE). The included [Open Knowledge Format v0.2 specification](codex/skills/engineering-theories/references/okf/SPEC.md) retains its [Apache License 2.0](codex/skills/engineering-theories/references/okf/LICENSE.md). [Upstream revision](https://github.com/open-knowledge-format/open-knowledge-format/tree/ad30107c31c06aec8a7d5636e0d1058118604e6f).
