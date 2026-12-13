# Codex CLI Harness

**Codex が何を実行しようとしたか、どの変更を検証したかを、手元で確かめるためのツールです。**

[日本語ドキュメント](docs/ja/README.md) · [導入と復元](docs/ja/install.md) · [検証を試す](docs/ja/tutorial.md) · [トラブルシューティング](docs/ja/troubleshooting.md) · [English](README.en.md)

たとえば「検索欄に空白だけ入れると落ちる」と依頼したとします。修正後のテストが通ったのか、変更が見つからず実行しなかったのか。`codex-harness` は、応答を終えてよいかという判断と、実際の検証結果を別々に記録します。

| 場面 | 何が起きるか | 詳細 |
| --- | --- | --- |
| 作業を始める | 5 種類の起動設定と 12 のスキルから、調査、実装、レビューなどの進め方を選べます。 | [設定](docs/ja/configuration.md) · [依頼文の例](docs/ja/skills.md) |
| ツールを使う | 編集対象のパスと、コマンドを実行する場所のブランチを点検します。編集後は警告を隠す記述などを調べます。 | [7 つのフック](docs/ja/hooks.md) · [判定例](docs/ja/hooks.md#workdir) |
| 応答を終える | 既定では Git に未コミットの変更があるとき、プロジェクトの検証スクリプトを実行します。 | [実行条件と例外](docs/ja/stop.md) |
| 後で調べる | 成功、失敗、未実施、判定不能、対象外を区別して集計できます。 | [記録と集計](docs/ja/telemetry.md) |

Rust 製の単独の実行ファイル、設定例、検証用のひな型をまとめたコミュニティプロジェクトです。OpenAI の公式製品ではありません。

## インストールせずに試す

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

次は [小さなプロジェクトで実際の検証を試す](docs/ja/tutorial.md) に進んでください。未設定、テスト失敗、修正後の成功を順に再現できます。

## 普段の Codex CLI で使う

1. [導入前の確認](docs/ja/install.md)でモデル、上書きされる項目、既存の設定の退避方法を確認します。
2. インストール後は `validate --strict` と `doctor` で診断し、Codex の `/hooks` で各コマンドと信頼状態を確認します。
3. [対象プロジェクト](docs/ja/project.md)に合わせて高速検証と全体検証を設定します。配布時のひな型は未設定を示す終了値 `78` を返します。

> [!IMPORTANT]
> `scripts/install.sh` は既定で `~/.codex` と `~/.local/bin/codex-harness` を変更します。設定の一部はこのリポジトリへのリンクになります。信頼できる版を選び、プロジェクトの検証スクリプトと、そのスクリプトが呼ぶ処理も確認してください。

## どこから読むか

- [日本語ガイドの目次](docs/ja/README.md)から、目的ごとの手順と 13 章の詳解をたどれます。
- [実装の入口](crates/codex-harness/src/main.rs)、[配布設定](codex/)、[プロジェクト用ひな型](templates/project-codex/)を直接確認できます。
- [設計・開発の理論索引](docs/ja/theories.md)は、判断に迷った場面から 300 本の記事を引けます。

## 開発とライセンス

不具合の報告、文書の修正、テストの実行方法は [CONTRIBUTING.md](CONTRIBUTING.md) を参照してください。設定やログを公開する前に [情報の取り扱い](SECURITY.md) を確認してください。

独自のコードと文書は [MIT License](LICENSE) です。同梱の [Open Knowledge Format 0.2](codex/skills/engineering-theories/references/okf/SPEC.md) は [配布元](https://github.com/open-knowledge-format/open-knowledge-format/tree/ad30107c31c06aec8a7d5636e0d1058118604e6f) の [Apache License 2.0](codex/skills/engineering-theories/references/okf/LICENSE.md) を維持しています。引用や外部の資料にはそれぞれの利用条件があります。
