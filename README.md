# Codex CLI Harness

Codex が編集するファイルと Git 操作を点検し、応答の前にプロジェクトのテストを実行できます。**テストが通ったときと、実行されなかったときを区別して記録します。**

[日本語ガイド](docs/ja/README.md) · [導入・更新・解除](docs/ja/install.md) · [よくある問題](docs/ja/troubleshooting.md) · [English](README.en.md)

## まずは 2 コマンドで導入

普段使うターミナルで実行します。対象は macOS と Linux（glibc 2.34 以上）の arm64 / x86_64 です。Git、Bash、`codex plugin` が使える Codex CLI が必要です。Rust の準備や手動でのクローンは不要です。

```bash
codex plugin marketplace add tonny-lec/codex-cli-harness
codex plugin add harness@codex-cli-harness
```

1. **新しい Codex セッションで `/hooks` を開きます。** 7 つのフックの実行内容を確認してから、使うものを信頼します。`Stop` は作業中のプロジェクトの検証スクリプトを実行できるので、呼び出し先も確認してください。
2. **テストを設定したいプロジェクトで、Codex に次の一文を送ります。** これはターミナルのコマンドではありません。

> $harness:project-init このプロジェクトのテストを調べて、短い検査と全体の検査を提案してください。まだ変更はしないでください。

候補を確認したら「この内容で設定して、失敗と成功を両方確かめてください」と続けます。[検証のひな型](templates/project-codex/.codex/verify.sh)を置いただけでは未設定です。

公開版 v0.2.0 のプラグインは 12 のスキルと 7 つのフックを追加します。Codex が配布元とプラグインの登録を書き込みます。モデル、推論の強さ、権限、認証、既存の `AGENTS.md` はそのままです。すでに `scripts/install.sh` を使っている場合は、[重複を避ける手順](docs/ja/install.md#migrate)を先に確認してください。

[一時的に試す](docs/ja/install.md#sandbox) · [解除する](docs/ja/install.md#remove) · [Homebrew と日本語の対話式設定](docs/ja/install.md#brew) · [配布ファイルと SHA-256](https://github.com/tonny-lec/codex-cli-harness/releases/tag/v0.2.0)

## 開発リポジトリには製品コードだけを置く場合

`workspace/` で Codex を起動します。親の `workspace/` と子の `workspace/project/` は別々に Git 管理できます。フォルダー名は任意です。

> $harness:project-init 開発先は ./project、資料は ./docs です。検証スクリプトと追加の検査は親に置き、開発先には何も追加せず、入れ子の legacy 構成で設定してください。

[親にツールと資料を置く手順](docs/ja/project.md#workspace)では、既存の指示や資料を残し、子の変更を親から検証します。Sol を使わない場合もこの配置で作業できます。

## Sol と一緒に使う場合

**ソース版のオプションです。** [導入と最初の調査](docs/ja/sol.md#start)に従ってローカル版を追加します。確認済みの Sol を別に用意し、対象のルートで `$harness:sol` に診断と有効化を依頼します。公開版 v0.2.0、Homebrew、配布バイナリだけではこの機能は入りません。

**登録後も通常の会話、質問、開発は親で続けられます。** Sol に任せる依頼だけ、プラグインでは `$harness:sol`、一括導入では `$sol` を付けます。

> $harness:sol 在庫 0 が販売中になる原因を調べて。まず根拠と反証だけ見せてください。

親は要件、進捗、承認を管理し、Sol が選択した入力で調査します。実装・レビュー・原本への適用は個別に判断します。最初は直列で、モデルを使う前に送信対象と上限を確認します。

複数工程の開発では、親が最初に担当と完了条件を整理します。「今どこまで進んだ？」「昨日の失敗から続けて」と依頼できます。別端末の [工程ダッシュボード](docs/ja/sol.md#work) はモデルを呼ばずに表示します。利用例と[表示量の比較](docs/ja/sol-evaluation.md#phase7)も確認できます。

[案件の進捗と再開](docs/ja/sol.md#dashboard) · [候補の受け入れ](docs/ja/sol.md#accept) · [試行枠と並列調査](docs/ja/sol.md#limits) · [集計](docs/ja/telemetry.md#sol-reflection) · [実測と限界](docs/ja/sol-evaluation.md#measure) · [解除](docs/ja/sol.md#remove)

## 何が変わるか

| 場面 | ハーネスの動き | 詳細 |
| --- | --- | --- |
| 作業を始める | 仕様の確認、実装、原因調査、レビューなど、目的に合うスキルを呼び出せます。 | [スキル別の依頼例](docs/ja/skills.md) |
| ツールを使う | 編集対象のパスと、コマンドを実行する場所のブランチを点検します。 | [7 つのフック](docs/ja/hooks.md) · [判定例](docs/ja/hooks.md#workdir) |
| 応答を終える | 既定では Git に未コミットの変更があるときに、高速検査を実行します。 | [実行条件と例外](docs/ja/stop.md) |
| 後で調べる | 成功、失敗、未実施、判定不能、対象外を手元で集計できます。 | [記録と集計](docs/ja/telemetry.md) |

たとえば検索機能を修正した後、テストを実行せずに応答を終えた場合は `not_run` と記録します。[チュートリアル](docs/ja/tutorial.md)では空白だけの検索語を使い、未設定、失敗、成功の順に確かめられます。

<a name="sample"></a>

<details>
<summary>開発者向け　ソースからビルドして 2 件の入力例を判定する</summary>

Git、Bash、Rust と Cargo を使います。初回は依存パッケージの取得にネットワークが必要です。以下は一時ディレクトリで 2 件の **入力例を判定** します。例に書かれた Git 操作は実行されず、Codex へのログインも不要です。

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
    echo '一括ステージが許可されました。設定を確認してください。' >&2
    exit 1
  else
    test "$?" -eq 2
  fi
  "$h" --codex-home "$demo" telemetry summary --days 1
  printf '記録の保存先 %s\n' "$demo"
)
```

1 件目の `git status -sb` は許可されます。2 件目は変更をまとめてステージする操作なので、`blocked` と表示されます。最後の集計で次の行を確認してください。

```text
By decision:
  allow: 1
  block: 1
PreToolUse blocks:
  GIT_ADD_ALL: 1
```

</details>

## さらに詳しく

- [日本語ガイド全 13 章](docs/ja/README.md)では、設定や判定の一つひとつから実装の該当行と試験に進めます。
- [従来の一括導入](docs/ja/install.md#full)には、5 種類の起動設定や共通指示の配置も含まれます。既存設定を変更し、クローンへのリンクを作るため、事前に退避が必要です。
- [設計・開発の理論索引](docs/ja/theories.md)は、判断に迷った場面から 300 本の記事を引けます。

## 開発とライセンス

コミュニティによる非公式のツールです。不具合の報告、文書の修正、テストの実行方法は [CONTRIBUTING.md](CONTRIBUTING.md) を参照してください。設定やログを公開する前に [情報の取り扱い](SECURITY.md) を確認してください。

[実行ファイルに利用したライブラリとライセンス](THIRD_PARTY_NOTICES.txt)を同梱しています。独自のコードと文書は [MIT License](LICENSE) です。同梱の [Open Knowledge Format 0.2](codex/skills/engineering-theories/references/okf/SPEC.md) は [配布元](https://github.com/open-knowledge-format/open-knowledge-format/tree/ad30107c31c06aec8a7d5636e0d1058118604e6f) の [Apache License 2.0](codex/skills/engineering-theories/references/okf/LICENSE.md) を維持しています。引用や外部の資料にはそれぞれの利用条件があります。
