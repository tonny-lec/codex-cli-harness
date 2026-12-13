[日本語ガイド](README.md) · [配置と起動設定](configuration.md) · [診断](troubleshooting.md) · [復元方法](#restore)

# 導入・更新・元に戻す手順

フックの判定だけなら [README の例](../../README.md) で試せます。ここでは、まず一時ディレクトリに一式を配置し、導入後に何が変わるかを確認します。普段使う設定に反映するのは [本導入](#install) の手順です。

## 用意するもの

| 用途 | 必要なもの | 確認 |
| --- | --- | --- |
| ビルド | Git、Bash、Rust と Cargo。パッケージの `rust-version` は `1.85`。依存関係も含めて新しい安定版を推奨 | `git --version`、`rustc --version`、`cargo --version` |
| Codex と組み合わせる | [Codex CLI](https://developers.openai.com/codex/cli/)、利用できるモデル、CLI での認証 | `codex --version` |
| 環境の診断 | `git`、`jq`、`rg`。`rg` は検出できる Codex 同梱版でも可。`fd` と `gh` は任意 | `codex-harness doctor` |
| 追加の作業 | 兄弟フォルダーを使うひな型の生成や理論索引の処理には Python 3。開発用の全体検査には rustfmt と Clippy | [開発手順](../../CONTRIBUTING.md) |

動作確認に使ったのは macOS、Rust 1.100.1、Codex CLI 0.177.4 です。以下の手順は Bash、実行権限、シンボリックリンクを使用します。Windows の標準シェル向けの手順は用意していません。

<a name="trial"></a>

## 一時ディレクトリで導入を試す

リポジトリのルートで実行します。`( … )` の内側だけ、ホームと配置先を一時ディレクトリに切り替えます。ビルドには普段使う Rust のツールと依存キャッシュを使い、出力はクローンの `target/` に置きます。インストーラー自体や依存パッケージを隔離するセキュリティ機能ではありません。事前に [スクリプト](../../scripts/install.sh) を確認してください。

```bash
(
  set -eu
  trial=$(mktemp -d)
  printf '試用先 %s\n' "$trial"
  export PATH="$HOME/.cargo/bin:$PATH"
  export CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
  export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
  export CARGO_TARGET_DIR="$PWD/target"
  export HOME="$trial"
  export CODEX_HOME="$HOME/.codex"
  export BIN_DIR="$HOME/.local/bin"
  bash scripts/install.sh
  "$BIN_DIR/codex-harness" validate --strict
  "$BIN_DIR/codex-harness" doctor --json
)
```

`validate --strict` では設定やコマンドを調べ、インストール済みの Codex の診断も呼びます。`doctor --json` は必須の検査が通れば `"ok": true` を返します。`"advisory": true` の項目は参考情報です。試用先には設定、実行ファイル、リンクが残ります。確認が終わったら最初に表示された一時ディレクトリだけを片付けてください。

## 本導入で変わるもの

既定の配置です。独自の環境変数を使っている場合は、まず `CODEX_HOME`、`BIN_DIR`、`CARGO_TARGET_DIR` の値と設定ファイル内の絶対パスを確認します。

| 場所 | 導入時の処理 | 注意点 |
| --- | --- | --- |
| `~/.local/bin/codex-harness` | ビルドした実行ファイルで置き換え | 旧バイナリは自動退避されません。 |
| `~/.codex/config.toml` | [基準ファイル](../../codex/config.base.toml)を統合した通常ファイル | 同じキーの値や配列は基準側が優先。独自のキーは保持。書き直すと元のコメントや書式は失われることがあります。 |
| `AGENTS.md`、`hooks.json`、`harness-policy.toml`、`agents/`、`rules/` | クローンへのリンク | `agents/` と `rules/` はディレクトリ全体を置き換えます。既存の独自項目は自動統合されません。 |
| `*.config.toml`、`skills/` の各スキル | 5 個の設定と 12 個のスキルを個別にリンク | `skills/` 自体がリンクなら退避して実ディレクトリを作ります。既に実ディレクトリなら対象外のスキルは残ります。 |
| `state/`、`telemetry/` | 作成しアクセス権を `700` に設定 | 既存のディレクトリにも適用されます。[記録の内容](telemetry.md)を確認してください。 |

**導入前に確認する 3 点**

1. クローンは移動・削除しない場所に置きます。リンク先を編集すると配布元の作業コピーも変わります。
2. モデル例は `gpt-6.3-astra` です。利用できない場合は [基準設定](../../codex/config.base.toml) と使う [プロファイル](configuration.md#profile) の `model` を自分の環境に合わせます。各役割のファイルには推論強度の指定があります。診断の合格だけではモデルの利用権限は分かりません。
3. Codex を終了し、今の設定、リンク先、独自のルール・スキル、既存の実行ファイルを非公開の場所に退避します。機密情報を含みうるためリポジトリ内には保存しません。`sync-config --dry-run` で統合結果を確認できますが、出力の共有は避けてください。

<a name="install"></a>

## 本導入

以下は **普段の設定を書き換えます**。既定の配置を使うときだけ、リポジトリのルートから実行してください。

```bash
(
  set -eu
  export CODEX_HOME="$HOME/.codex"
  export BIN_DIR="$HOME/.local/bin"
  export CARGO_TARGET_DIR="$PWD/target"
  bash scripts/install.sh
  "$BIN_DIR/codex-harness" validate --strict
  "$BIN_DIR/codex-harness" doctor
)
```

- 既存の対象があれば、必要に応じて `$CODEX_HOME/backup-pre-harness-日時/` に退避されます。表示された場所を控えてください。処理全体をまとめて自動復元する仕組みはありません。
- コマンド名だけで呼ぶには `$HOME/.local/bin` を `PATH` に加えます。`BIN_DIR` だけを変えても [フックの実行先](../../codex/hooks.json) と `doctor` の検査先は変わりません。
- 新しい Codex セッションで `/hooks` を開き、登録元と実行内容を確認します。必要な定義だけを信頼してください。変更後にも再確認します。[公式のフック設定と信頼の手順](https://developers.openai.com/codex/hooks/)
- 案件に合わせて [検証スクリプト](tutorial.md) を用意します。未確認のリポジトリでは、フックが呼ぶスクリプトとその依存先を実行前に確認してください。

## 更新

まず現在のコミットを `git rev-parse HEAD` で控えます。リンクしているファイルはチェックアウトの変更で内容が変わるため、更新内容を先に確認してください。新しい版を別の場所で試してから切り替えると比較できます。

実行ファイルはリンクと別に更新が必要です。基準設定との違いは `"$HOME/.local/bin/codex-harness" sync-config --base codex/config.base.toml --check` で調べます。終了値 `1` なら表示された原因を確認してください。再導入すると基準の値が再適用されます。`--skip-build` は設定の適用を行い、ビルドとバイナリの配置を省略します。

<a name="restore"></a>

## 導入前に戻す

1. Codex を終了します。導入時の出力で実際の退避先と、置き換えられた項目を確認します。更新を重ねた場合、直近の退避先だけに全項目があるとは限りません。
2. 現在の `config.toml` と独自の変更を別途保管します。導入後に増えたプロジェクト設定や信頼設定があれば復元する値を選びます。
3. `ls -ld` と `readlink` で導入先を確認し、このクローンを指すリンクだけを移動します。退避した元のファイルやディレクトリを元の位置へ戻します。`skills/` の独自項目や認証用ファイルは保持します。
4. 元の実行ファイルがあれば戻します。なかった場合は今回配置した実行ファイルだけを退避します。記録の保管や削除は別に決めます。
5. Codex を再起動し、設定、スキルと `/hooks` を確認します。リンクが残っていないことを確認してからクローンを片付けます。

古いリンクが切れているときは [設定の復元条件](cli.md#replacement) を参照してください。クローンに過去の個人用設定が含まれていない場合、Git からは復元できません。
