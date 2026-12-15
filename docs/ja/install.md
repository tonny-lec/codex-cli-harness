[日本語ガイド](README.md) · [検査を設定する](project.md) · [症状から調べる](troubleshooting.md)

# 導入・更新・元に戻す手順

**初めて使う場合は「プラグインを追加する」だけで始められます。** 確認用の CLI や一括導入は別の選択肢です。従来の一括導入を使っている人は、[重複を避ける手順](#migrate)から進んでください。

[試用](#sandbox) · [対話式の導入](#brew) · [配布ファイル](#download) · [更新](#update) · [解除](#remove) · [従来の一括導入](#full)

<a name="plugin"></a>

## プラグインを追加する

macOS または Linux（glibc 2.34 以上）で Git、Bash と [Codex CLI](https://developers.openai.com/codex/cli/) を使います。`codex plugin --help` に `add` と `marketplace` が表示されることを確かめます。動作確認版は Codex CLI 0.177.4 です。

**ターミナルで実行**

```bash
codex plugin marketplace add tonny-lec/codex-cli-harness
codex plugin add harness@codex-cli-harness
```

1 行目はこのリポジトリを配布元として登録します。2 行目で [配布元の一覧ファイル](../../.agents/plugins/marketplace.json) に指定されたコミットから実行ファイルとスキルを取得します。GitHub に接続できる環境が必要です。フックの起動時に本体をダウンロードする処理はありません。

**新しい Codex セッションで確認**

1. `/plugins` で `harness` の登録を確認します。インストール済みの表示だけでは、フックが実行できるか分かりません。
2. `/hooks` で [7 イベント](hooks.md) を開き、[起動用スクリプト](../../packaging/harness)、[判定の設定](../../codex/harness-policy.toml)、実行先を確認します。信頼の判断は利用者が行います。`Stop` はプロジェクトのスクリプトを実行でき、`PostToolUse` は整形でファイルを更新する場合があります。[信頼する範囲](../../SECURITY.md)を確認してください。
3. テストを用意したいプロジェクトで、以下を **Codex の入力欄** に貼ります。プラグインのスキルには `harness:` が付きます。

> $harness:project-init このプロジェクトの CI と設定を調べ、短い検査と全体の検査を提案してください。変更はまだ行わないでください。

候補を確認した後で設定を依頼できます。スキルは対象に応じて [ひな型](project.md) を用意します。未設定のままなら `--fast` と `--full` は終了値 `78` を返します。[失敗する例と通る例](tutorial.md)の両方で、想定した検査が動くことを確認してください。

### どこに何が入るか

| 項目 | プラグインでの扱い |
| --- | --- |
| 登録 | Codex が `config.toml` に配布元とプラグインの登録を書き込み、キャッシュを管理します。既存のモデル、推論強度、承認、認証は引き継ぎます。独自のバックアップが必要な場合は [対話式](#brew) を選べます。 |
| 実行ファイル | 配布物の `bin/harness` が OS と CPU を判別します。手元の `PATH` や `~/.local/bin` への追加はありません。 |
| 個人用データ | 最初のフック実行時に `$CODEX_HOME/harness-plugin/` に設定 `harness-policy.toml` を作ります。状態は `state/`、集計用の記録は `telemetry/` です。既定の `CODEX_HOME` は `~/.codex`。更新後も設定と記録は残ります。 |
| 既存の指示や役割 | `AGENTS.md`、`agents/`、`rules/`、5 種類の起動設定、既存のスキルは置き換えません。これらの配布設定まで使いたい場合は [一括導入](#full) が対象です。 |
| 開発プロジェクト | 登録だけではファイルを追加しません。`$harness:project-init` に設定を依頼する際は、[通常配置と外側配置の違い](project.md)を確認します。 |

<a name="sandbox"></a>

## 普段の設定を変えずに試す

次のまとまりをターミナルに貼ると、一時ホームだけに登録して一覧を表示し、登録を解除します。フックの信頼やモデルの呼び出しは行いません。実行するプログラムを隔離するセキュリティ機能ではありません。

```bash
(
  set -eu
  trial=$(mktemp -d)
  printf '試用先 %s\n' "$trial"
  export HOME="$trial"
  export CODEX_HOME="$trial/.codex"
  mkdir -p "$CODEX_HOME"
  cd "$trial"
  codex plugin marketplace add tonny-lec/codex-cli-harness
  codex plugin add harness@codex-cli-harness
  codex plugin list --marketplace codex-cli-harness
  codex plugin remove harness@codex-cli-harness
  codex plugin marketplace remove codex-cli-harness
)
```

`harness@codex-cli-harness` が表示されることを確認します。一時ファイルは最初に表示されたフォルダーに残ります。フック単体で許可と拒否を試す場合は [README の開発者向けの例](../../README.md#sample) を使えます。

<a name="brew"></a>

## 任意の補助ツールを Homebrew で入れる

**プラグインを追加済みなら `setup` は不要です。** ターミナルから登録状態や検査候補を見たい場合や、導入前に設定を退避したい場合に使います。Homebrew の [tap](https://docs.brew.sh/Taps) はパッケージの配布元です。このリポジトリの [Formula](../../Formula/codex-cli-harness.rb) を使います。

```bash
brew tap tonny-lec/harness https://github.com/tonny-lec/codex-cli-harness
brew install tonny-lec/harness/codex-cli-harness
codex-harness --version
```

| 行いたいこと | ターミナルに入力 | 確認点 |
| --- | --- | --- |
| 変更前に内容を見る | `codex-harness setup --dry-run` | 登録先を表示。取得と設定変更は行いません。 |
| 日本語の案内で導入する | `codex-harness setup` | `はい` または `y` で続行。空の返事なら中止します。最後に Codex で `/hooks` を開きます。 |
| 登録を確かめる | `codex-harness status` | 登録の有効性と次の手順を表示。フックの信頼やテストの成功は判定しません。 |
| 検査を探す | `codex-harness suggest` | プロジェクトのルートで実行。検査の候補を表示し、プロジェクトのコードは実行しません。 |
| プラグインを解除する | `codex-harness uninstall` | 解除対象を表示して確認します。補助ツールの削除は [別の操作](#remove) です。 |

`setup` と `uninstall` は変更前に既存の `config.toml` を `$CODEX_HOME/harness-setup/before-*.toml` に退避します。共有しないでください。`--yes` は対話を省略します。自動信頼は行いません。Codex の 2 コマンドを直接使った場合、この退避は作られません。

### 導入が途中で止まったら

`setup` は今回の導入で登録した項目の解除を試みます。既存の配布元や無関係な編集は残します。自動復元が完了しなかった場合は、`codex plugin marketplace list` と `codex plugin list` で現状を確認します。退避後に別の変更があれば差分を手元で確認し、必要な設定だけを戻してください。登録が残った場合の操作は [解除](#remove) にあります。

<a name="download"></a>

## Homebrew を使わずに補助ツールを試す

[v0.2.0 の配布ファイル](https://github.com/tonny-lec/codex-cli-harness/releases/tag/v0.2.0) から `SHA256SUMS` と次のうち **1 ファイル** を同じ空のフォルダーに保存します。ターミナルの `uname -s` で OS、`uname -m` で CPU を調べられます。

| OS | CPU | ファイル名 |
| --- | --- | --- |
| Darwin（macOS） | arm64 | `codex-harness-0.2.0-darwin-arm64.tar.gz` |
| Darwin（macOS） | x86_64 | `codex-harness-0.2.0-darwin-x86_64.tar.gz` |
| Linux | aarch64 / arm64 | `codex-harness-0.2.0-linux-arm64.tar.gz` |
| Linux | x86_64 | `codex-harness-0.2.0-linux-x86_64.tar.gz` |

Linux 版は glibc 2.34 以上を必要とします。musl 専用環境は対象外です。以下をダウンロード先で実行します。Linux で `shasum` がなければ `shasum -a 256 -c -` の部分を `sha256sum -c -` に置き換えます。

```bash
(
  set -eu
  set -- codex-harness-0.2.0-*.tar.gz
  test "$#" -eq 1 && test -f "$1" || exit 1
  awk -v file="$1" '$2 == file { print }' SHA256SUMS | shasum -a 256 -c -
  tar -xzf "$1" codex-harness LICENSE THIRD_PARTY_NOTICES.txt
  ./codex-harness --version
  ./codex-harness setup --dry-run
)
```

`OK` と `codex-harness 0.2.0` が表示されることを確かめます。照合に失敗した場合は実行を中止します。同じ配布元のチェックサムはダウンロードの破損を見つけるためのものです。独立した署名はありません。配布元を確認し、OS の警告を無効にしないでください。実際に使う際はこのフォルダーで `./codex-harness setup` など、先頭に `./` を付けます。

<a name="update"></a>

## プラグインを更新する

[変更内容](https://github.com/tonny-lec/codex-cli-harness/releases) と [配布先のコミット](../../.agents/plugins/marketplace.json) を先に確認します。次の 1 行目が配布元の情報を更新し、2 行目がその版をインストールします。

```bash
codex plugin marketplace upgrade codex-cli-harness
codex plugin add harness@codex-cli-harness
```

新しいセッションの `/hooks` でコマンドと信頼状態を再度確認します。手元の `harness-plugin/harness-policy.toml` は保持されるため、既定値の変更は [配布設定](../../codex/harness-policy.toml) と比較して取り込みます。補助ツールも使っている場合は、別途 `brew upgrade tonny-lec/harness/codex-cli-harness` または [ファイルの再取得](#download) を行います。

<a name="remove"></a>

## プラグインを解除する

**2 コマンドで追加した人**は最初の行でプラグインを外します。ほかのプラグインがこの配布元を使っていない場合だけ、2 行目も実行します。

```bash
codex plugin remove harness@codex-cli-harness
codex plugin marketplace remove codex-cli-harness
```

**`setup` で追加した人**は次の手順が使えます。自分で先に登録していた配布元は残ります。

```bash
codex-harness uninstall --dry-run
codex-harness uninstall
```

新しいセッションの `/plugins` と `/hooks` で確認します。どちらも `harness-plugin/` の設定・記録、`harness-setup/` の退避、プロジェクトのファイルは削除しません。必要に応じて Git の差分を見て、自分が追加したものだけを整理します。

補助ツールも不要なら `brew uninstall tonny-lec/harness/codex-cli-harness` を実行します。この tap をほかに使っていなければ `brew untap tonny-lec/harness` で解除できます。Homebrew の削除操作だけでは Codex のプラグイン登録は残ります。

<a name="migrate"></a>

## すでに一括導入を使っている場合

`/hooks` で `"$HOME/.local/bin/codex-harness" hook` など従来のフックが表示されている場合、プラグインを重ねると同じ処理が 2 回動き得ます。従来方式を継続する場合は追加の登録は不要です。`setup` は既存設定内にこの形式のコマンドを見つけると停止します。

切り替える場合は、まず [一時ホーム](#sandbox) で試し、[元の設定を復元](#restore) します。フックの重複が解消されたら [プラグインを追加](#plugin) します。従来のプロファイル、ルール、記録、個人用のポリシーは自動移行されません。既存のプロジェクト検証ファイルは引き続き利用できます。

<a name="full"></a>

## 上級者向け　従来の一括導入

ここからは起動設定や常設指示もまとめて配置する場合の手順です。まず [一時ホームでの配置](#trial) を試します。普段の設定を変更するのは [実際に配置する手順](#install) です。

### 用意するもの

| 用途 | 必要なもの | 確認 |
| --- | --- | --- |
| ビルド | Git、Bash、Rust と Cargo。パッケージの `rust-version` は `1.85`。依存関係も含めて新しい安定版を推奨 | `git --version`、`rustc --version`、`cargo --version` |
| Codex と組み合わせる | [Codex CLI](https://developers.openai.com/codex/cli/)、利用できるモデル、CLI での認証 | `codex --version` |
| 環境の診断 | Git、Codex CLI、導入方式、ポリシー、記録先。検索用の `rg`、開発検査用の `jq`、補助スクリプト用の Python、`fd`、`gh` は基本動作の診断では参考情報 | `codex-harness doctor` |
| 追加の作業 | 兄弟フォルダーを使うひな型の生成や理論索引の処理には Python 3。開発用の全体検査には rustfmt と Clippy | [開発手順](../../CONTRIBUTING.md) |

動作確認に使ったのは macOS、Rust 1.100.1、Codex CLI 0.177.4 です。以下の手順は Bash、実行権限、シンボリックリンクを使用します。Windows の標準シェル向けの手順は用意していません。

<a name="trial"></a>

### 一時ディレクトリで導入を試す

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

通常の `doctor` は、プラグインの有効化設定がある場合は `harness-plugin/` のポリシーと記録先、一括導入では `hooks.json` の7イベントの実行先とポリシーを確認します。Git と Codex のバージョン照会は各4秒までです。本人用の記録先で短い書き込み試験を行います。プラグインで未使用の記録先は親で作成できるか確認します。プラグインの保存先が読み取れない場合や隠し項目以外のデータがある場合は、失われたポリシーを既定値で作り直しません。既存のポリシーが見つからない場合は手元の設定を確認し、上書きや保護の解除を避けてください。`status` と `/hooks` では登録元と信頼状態を別に確認します。

環境変数 `HOME`、`CODEX_HOME` には絶対パスを使います。明示した `--codex-home` の相対パスは起動時に解決します。Git の場所、対象、現在のローカルブランチを確認できない場合は、保護ブランチの判定を必要とするコミットを止めます。状態確認や環境診断で原因を切り分けてください。

`validate --strict` では設定やコマンドを調べ、インストール済みの Codex の診断も呼びます（上限 20 秒）。設定の読み込みと起動時の警告を確認します。認証や通信の可否は別に確認してください。`doctor --json` は必須の検査が通れば `"ok": true` を返します。`"advisory": true` の項目は参考情報です。試用先には設定、実行ファイル、リンクが残ります。確認が終わったら最初に表示された一時ディレクトリだけを片付けてください。

### 本導入で変わるもの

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

### 本導入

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

- 既存の対象があれば、必要に応じて `$CODEX_HOME/backup-pre-harness-日時.識別子/` に退避されます。表示された場所を控えてください。処理全体をまとめて自動復元する仕組みはありません。
- コマンド名だけで呼ぶには導入先を `PATH` に加えます。既定では [フック定義](../../codex/hooks.json) へのリンクを使い、空白を含むホームにも対応します。独自の `BIN_DIR` では実行先を反映した `hooks.json` をホーム側に生成します。クローン側の定義を更新したら再導入してください。絶対パスを使い、引用符や展開を必要とする特殊文字は避けます。
- `CARGO_TARGET_DIR` を設定したビルドにも対応します。`--skip-build` では先に実行可能なバイナリを `BIN_DIR` に用意します。実行権限の不足、記録先へのリンク、書き込み不可は導入を止める理由です。
- 新しい Codex セッションで `/hooks` を開き、登録元と実行内容を確認します。必要な定義だけを信頼してください。変更後にも再確認します。[公式のフック設定と信頼の手順](https://developers.openai.com/codex/hooks/)
- 案件に合わせて [検証スクリプト](tutorial.md) を用意します。未確認のリポジトリでは、フックが呼ぶスクリプトとその依存先を実行前に確認してください。

### 一括導入の更新

まず現在のコミットを `git rev-parse HEAD` で控えます。リンクしているファイルはチェックアウトの変更で内容が変わるため、更新内容を先に確認してください。新しい版を別の場所で試してから切り替えると比較できます。

実行ファイルはリンクと別に更新が必要です。基準設定との違いは `"$HOME/.local/bin/codex-harness" sync-config --base codex/config.base.toml --check` で調べます。終了値 `1` なら表示された原因を確認してください。再導入すると基準の値が再適用されます。`--skip-build` は設定の適用を行い、ビルドとバイナリの配置を省略します。

更新で配布から外れたスキルへのリンクは自動で削除されません。`codex-harness doctor` が `skills/` のリンク切れを報告したら、`readlink` で参照先を確認し、このクローンからなくなったスキルを指すリンクだけを退避します。再度 `doctor` を実行し、独自のスキルが残っていることも確認してください。

<a name="restore"></a>

### 一括導入の前に戻す

1. Codex を終了します。導入時の出力で実際の退避先と、置き換えられた項目を確認します。更新を重ねた場合、直近の退避先だけに全項目があるとは限りません。
2. 現在の `config.toml` と独自の変更を別途保管します。導入後に増えたプロジェクト設定や信頼設定があれば復元する値を選びます。
3. `ls -ld` と `readlink` で導入先を確認し、このクローンを指すリンクだけを移動します。退避した元のファイルやディレクトリを元の位置へ戻します。`skills/` の独自項目や認証用ファイルは保持します。
4. 元の実行ファイルがあれば戻します。なかった場合は今回配置した実行ファイルだけを退避します。記録の保管や削除は別に決めます。
5. Codex を再起動し、設定、スキルと `/hooks` を確認します。リンクが残っていないことを確認してからクローンを片付けます。

古いリンクが切れているときは [設定の復元条件](cli.md#replacement) を参照してください。クローンに過去の個人用設定が含まれていない場合、Git からは復元できません。
